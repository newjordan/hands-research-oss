"""Package one saved thumb trial for independent CPU and actual Blender checks.

No fitting or pose changes. Export original versus lab-axial base skin for the
exact static frame; this does not turn it into an admitted trajectory.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np

from blockout.skin import Skin, ASSET
from lab.piano_axial_skin import AxialSkin
from lab.piano_axial_level_curve import sha
from lab import piano_phase_skin_refit as refit
from lab.short_hand_continuous_skin_repair import surface_geometry
from blockout.mesh_self import quad_self_intersections


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('trial', type=Path)
    p.add_argument('--label', default='nonextended', choices=('mild', 'medium', 'nonextended'))
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    report_path = a.trial/'RESULT.json'
    report_raw = report_path.read_bytes()
    report = json.loads(report_raw)
    for name, expected in report['inputs'].items():
        if sha(name) != expected:
            raise ValueError('Trial dependency changed: '+name)
    rows = [r for r in report['rows'] if r['label'] == a.label]
    if len(rows) != 1 or rows[0]['all_static_gates'] is not True:
        raise ValueError('Need one surviving saved thumb trial')
    candidate_path = a.trial/(a.label+'.anim.json')
    candidate_raw = candidate_path.read_bytes()
    animation = json.loads(candidate_raw)
    if len(animation['frames']) != 1:
        raise ValueError('Exactly one static frame required')
    frame = animation['frames'][0]
    score_time = animation['start']+frame['t']
    if not np.isfinite(score_time):
        raise ValueError('Finite numeric score time required')
    a.out.mkdir(parents=True, exist_ok=False)
    samples = a.out/'samples.anim.json'
    samples.write_bytes(candidate_raw)
    skins = {s: Skin(s, scale=animation['hand_scale']) for s in 'LR'}
    axial = AxialSkin('R', scale=animation['hand_scale'])
    ids = np.concatenate([skin.vertex_ids for skin in skins.values()])
    with np.load(ASSET, allow_pickle=False) as asset:
        expected_count = len(asset['vertices'])
    if not np.array_equal(np.sort(ids), np.arange(expected_count)):
        raise ValueError('Complete global skin ID partition required')
    if not np.array_equal(axial.vertex_ids, skins['R'].vertex_ids):
        raise ValueError('Axial vertex order differs')
    original = np.empty((ids.size, 3))
    corrected = original.copy()
    for side, skin in skins.items():
        original[skin.vertex_ids] = skin.from_frame(frame['hands'][side])
        corrected[skin.vertex_ids] = (axial if side == 'R' else skin).from_frame(frame['hands'][side])
    if not np.isfinite(original).all() or not np.isfinite(corrected).all():
        raise ValueError('Nonfinite export geometry')
    # Trial output files were not hash-bound by the producer. Never transfer its
    # gate verdict: freshly measure the exact bytes being packaged instead.
    surface, distal = surface_geometry(axial)
    action = refit.evaluate(animation, frame, 'R', frame['hands']['R'], axial, surface, distal)
    duties = refit.duties(animation, score_time, 'R')
    if (not duties or any(not any(r['digit'] == f+1 and r['pitch'] == pitch
            and r['supported'] and r['depth'] >= .8 for r in action['per_digit'])
            for f, pitch in duties)):
        raise ValueError('Repackaged candidate lacks literal held support')
    active = {str(p) for _, p in duties}
    ss = quad_self_intersections(surface[0]@axial.from_frame(frame['hands']['R']), surface[1])
    if (any(v >= .5 for k,v in action['actions'].items() if k not in active)
            or not ss['surface_intersection_clear'] or ss['degenerate_triangles']
            or action['saved_scene']['triangle_box_pairs']
            or action['saved_scene']['max_penetration_mm'] > .01
            or frame['keys'] != action['actions']):
        raise ValueError('Fresh exact-candidate static geometry/contact check failed')
    np.savez_compressed(a.out/'BASE_f0.npz', original=original, corrected=corrected)
    checks = dict(status='reported', source_sha256=sha(samples),
                  rows=[dict(frame=0, achieved_actions=frame['keys'])])
    (a.out/'RENDER_CHECKS.json').write_text(json.dumps(checks))
    files = [report_path, candidate_path, Path(__file__), ASSET,
             Path(__file__).with_name('piano_axial_skin.py')]
    result = dict(status='reported', samples_sha256=sha(samples),
        inputs={str(p.resolve()): sha(p) for p in files}, skin_policy=axial.lab_policy,
        rows=[dict(index=0, score_time=animation['start']+frame['t'])],
        scope='Exact static saved thumb trial package; no continuous motion or naturalness acceptance',
        promoted=False, source_joins_validated=False, naturalness_accepted=False)
    result['inputs'][str(report_path.resolve())] = hashlib.sha256(report_raw).hexdigest()
    result['inputs'][str(candidate_path.resolve())] = hashlib.sha256(candidate_raw).hexdigest()
    result['fresh_exact_candidate_check'] = dict(contacts=action, self=ss,
        prior_trial_gates_transferred=False, other_static_gates_require_independent_audit=True)
    with (a.out/'RESULT.json').open('x') as stream:
        json.dump(result, stream, indent=2)
    print('THUMB_STATIC_PACKAGED', a.label, flush=True)


if __name__ == '__main__':
    main()
