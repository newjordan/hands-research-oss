"""Independent geometry/action audit for the declared all-joint experiment.

Uses existing full-skin/solid, diagonal-robust self-contact, original ownership
and skin-derived-key machinery. Small angle changes are never accepted as a
contact certificate. Empty duties are counted as ineligible, not failed holds.
"""
import argparse
import json
import os
from pathlib import Path
import sys

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_complete_frame
from blockout.rig.pose_io import require_current_hand_model
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.mesh_self import quad_self_intersections
from blockout.skin_action import skin_key_action
from blockout.skin_contacts import triangle_key_support
from lab.skin_audit import hand_audit, quad_triangles
from lab.skin_action_trial import original_duties, original_releases
from lab.native_joint_path_trial import publish, sha


def evaluate_vertices(source, frame, side, vertices, skin, surface):
    require_current_hand_model(source)
    operator, faces = surface
    weights = np.asarray(operator@skin.weights)
    diagonals = [np.concatenate([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]]),
                 np.concatenate([faces[:, [0, 1, 3]], faces[:, [1, 2, 3]]])]
    scene = scene_from_animation(source, frame, music_desk=True)
    instrument = hand_audit(vertices, quad_triangles(faces), scene)
    self_contact = quad_self_intersections(vertices, faces)
    obligations = []
    for role, duties in (('held', original_duties(source, frame, side)),
                          ('release', original_releases(source, frame, side))):
        for duty in duties:
            digit, pitch = duty['digit'], duty['pitch']
            if digit is None:
                obligations.append(dict(role=role, **duty, fulfilled=False,
                                        reason='Missing/ambiguous original owner; fail closed'))
                continue
            ids = (np.arange(len(vertices)) if role == 'release' else
                   np.flatnonzero(weights[:, skin.bone_index[f'finger{digit}-3']] > .2))
            mapping = np.full(len(vertices), -1, dtype=int)
            mapping[ids] = np.arange(len(ids))
            triangles = mapping[np.concatenate([t[np.isin(t, ids).all(1)] for t in diagonals])]
            action = skin_key_action(vertices[ids], lambda depth, p=pitch: scene_from_animation(
                source, dict(frame, keys={**frame['keys'], str(p): depth}), music_desk=True),
                pitch, triangles=triangles)
            support = [triangle_key_support(vertices, t, ids, pitch, scene)['supported'] for t in diagonals]
            command = float(frame['keys'].get(str(pitch), 0.))
            agrees = abs(command-action.depth) <= .001
            valid = (duty['assigned'] and action.supported and all(support) and action.depth >= .9
                if role == 'held' else command <= .1 and action.depth <= .1 and action.reason in
                ('outside finite exposed top', 'released', 'rest contact', 'skin-derived contact'))
            obligations.append(dict(role=role, **duty, command_depth=command,
                independent_skin_depth=action.depth, action_reason=action.reason,
                supported_both=bool(all(support)), command_matches_skin=bool(agrees),
                fulfilled=bool(valid and agrees)))
    geometry_clear = bool(instrument['instrument_clear'] and self_contact['surface_intersection_clear'])
    return dict(instrument=instrument,
        self_intersections=self_contact['unexpected_surface_intersections'],
        degenerate_triangles=self_contact['degenerate_triangles'],
        geometry_clear=geometry_clear, obligations=obligations,
        eligible=bool(obligations), sampled_action_clear=bool(obligations and geometry_clear and
                                                          all(d['fulfilled'] for d in obligations)))


def summarize(rows):
    duties = [d for r in rows for d in r['obligations']]
    return dict(samples=len(rows), geometry_clear=sum(r['geometry_clear'] for r in rows),
        eligible_samples=sum(r['eligible'] for r in rows),
        combined_eligible_clear=sum(r['sampled_action_clear'] for r in rows),
        hold_pass=sum(d['role'] == 'held' and d['fulfilled'] for d in duties),
        hold_count=sum(d['role'] == 'held' for d in duties),
        release_pass=sum(d['role'] == 'release' and d['fulfilled'] for d in duties),
        release_count=sum(d['role'] == 'release' for d in duties),
        maximum_instrument_penetration_mm=max((r['instrument']['maximum_penetration_mm'] for r in rows), default=0.),
        maximum_self_intersections=max((r['self_intersections'] for r in rows), default=0),
        total_self_intersections=sum(r['self_intersections'] for r in rows))


def audit(directory, treatment):
    protocol = json.loads((directory/'PROTOCOL.json').read_text())
    source_path = ROOT/protocol['source']
    if sha(source_path) != protocol['source_sha256']:
        raise ValueError('Original source changed')
    path = source_path if treatment == 'source' else directory/f'{treatment}.anim.json'
    source, animation = (json.loads(p.read_text()) for p in (source_path, path))
    rigs = {s: HandRig(s) for s in ('L', 'R')}
    skins = {s: Skin(s, scale=.7284) for s in rigs}
    surfaces = {s: catmull_clark(len(k.vertices), k.faces, 2, limit=True) for s, k in skins.items()}
    sites = [(i, 0.) for i in protocol['static_native_sites']]+[tuple(v) for v in protocol['transition_sites']]
    rows = []
    for index, fraction in sites:
        frame = (animation['frames'][index] if fraction == 0. else
                 interpolate_complete_frame(*animation['frames'][index:index+2], fraction, rigs))
        for side, skin in skins.items():
            vertices = surfaces[side][0]@skin.from_frame(frame['hands'][side])
            row = dict(frame=index, fraction=fraction, side=side, physical_time=frame['t'],
                       **evaluate_vertices(source, frame, side, vertices, skin, surfaces[side]))
            rows.append(row)
            print(json.dumps(dict(treatment=treatment, frame=index, fraction=fraction, side=side,
                clear=row['geometry_clear'], self_intersections=row['self_intersections'],
                penetration_mm=row['instrument']['maximum_penetration_mm'],
                hold_pass=sum(d['role'] == 'held' and d['fulfilled'] for d in row['obligations']))), flush=True)
    result = dict(schema='native-angle-sampled-geometry-action/v1', status='reported', treatment=treatment,
        source_sha256=sha(source_path), animation_sha256=sha(path),
        code_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in [Path(__file__),
            ROOT/'blockout/mesh_self.py', ROOT/'blockout/skin_action.py',
            ROOT/'lab/skin_audit.py', ROOT/'lab/skin_action_trial.py', ROOT/'blockout/rig/motion.py']},
        scope='12 declared native/off-native sites x both hands, not a full-path or interhand/body acceptance',
        summary=summarize(rows), by_side={s: summarize([r for r in rows if r['side'] == s]) for s in rigs},
        records=rows, continuous_time_certified=False, interhand_body_audited=False,
        comfort_validated=False, performance_accepted=False, rig_promoted=False)
    publish(directory/f'{treatment}.audit.json', result)
    print(json.dumps(result['summary']), flush=True)
    print('SAMPLED_GEOMETRY_ACTION_PASS' if all(r['sampled_action_clear'] for r in rows) else
          'SAMPLED_GEOMETRY_ACTION_FAIL; PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--treatment', choices=['source', 'active_locked', 'all_joint'], required=True)
    args = parser.parse_args()
    result = audit(args.directory.resolve(), args.treatment)
    raise SystemExit(0 if all(r['sampled_action_clear'] for r in result['records']) else 2)
