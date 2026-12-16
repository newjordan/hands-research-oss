"""Connect independently clear level-palm poses in original physical time.

This is a discriminating path experiment, not a production repair. Native knots
65/66/69/70 are independently accepted STATIC poses. A simultaneous bounded
minimum-jerk fit moves wrist translation and all joints together; its descriptor,
not a linear replay of rendered poses, is the authoritative evaluator. Source
rotation, original duties and RH are retained. Contact and source joins are NOT
implied by smooth interpolation. Independent full-skin/action audits decide.
"""
import copy
import json
import os
import sys
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.rig.c2_path import BoundedMinimumJerk
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_complete_frame
from blockout.rig.skin_contact import continuous_elbow, pose_vector
from blockout.rig.pose_io import require_current_hand_model
from blockout.skin_action import skin_key_action
from blockout.piano_geometry import scene_from_animation
from lab.skin_action_trial import original_duties
from lab.native_joint_path_trial import publish, sha
from lab.palm_level_translation_trial import BASE, LEVEL, OUT as TRANSLATION

OUT = ROOT / 'artifacts/realism/palm_level_connected_path_20261014_v1'
KNOTS = {65: TRANSLATION/'site65.frame.json',
         66: LEVEL/'level_bass_seeds_v1/site66.frame.json',
         69: LEVEL/'level_bass_seeds_v1/site69.frame.json',
         70: TRANSLATION/'site70.frame.json'}


def context(animation, site, rigs):
    if abs(site-round(site)) < 1e-10:
        return copy.deepcopy(animation['frames'][round(site)])
    i = int(np.floor(site))
    return interpolate_complete_frame(animation['frames'][i], animation['frames'][i+1],
                                      float(site-i), rigs)


def emit(animation, site, path, rigs):
    frame = context(animation, site, rigs)
    rig = rigs['L']
    hand = frame['hands']['L']
    q = path.at(frame['t'])
    # Translation is in metres; all joint coordinates are native radians.
    x = np.r_[q[:3], np.zeros(3), q[3:]]
    rotation, root, points = rig.points(x, np.asarray(hand['root']['rot']))
    elbow = continuous_elbow(frame['body']['shoulders']['L'], root, hand['elbow'])
    hand.update(wrist=root.tolist(), angles=rig.angles(x), fingers=np.asarray(points).tolist(),
                pads=np.asarray(rig.effectors(points, rig._rots)).tolist(), elbow=elbow.tolist())
    hand['root'].update(pos=root.tolist(), rot=rotation.tolist())
    frame['body']['elbows']['L'] = elbow.tolist()
    return frame


def actuate(source, frame, vertices, skin, surface):
    """Only the source-owned little-finger bass may acquire skin-derived depth."""
    duties = original_duties(source, frame, 'L')
    if len(duties) != 1 or (duties[0]['digit'], duties[0]['pitch']) != (5, 44):
        raise ValueError('Unchanged original little-finger bass44 duty required')
    weights = np.asarray(surface[0]@skin.weights)
    ids = np.flatnonzero(weights[:, skin.bone_index['finger5-3']] > .2)
    faces = surface[1]
    diagonals = [np.concatenate([faces[:, [0,1,2]], faces[:, [0,2,3]]]),
                 np.concatenate([faces[:, [0,1,3]], faces[:, [1,2,3]]])]
    mapping = np.full(len(vertices), -1, dtype=int)
    mapping[ids] = np.arange(len(ids))
    triangles = mapping[np.concatenate([t[np.isin(t, ids).all(1)] for t in diagonals])]
    action = skin_key_action(vertices[ids], lambda d: scene_from_animation(
        source, dict(frame, keys={**frame['keys'], '44': d}), music_desk=True),
        44, triangles=triangles)
    result = copy.deepcopy(frame)
    result['keys']['44'] = float(action.depth)
    return result


def main():
    source = json.loads(BASE.read_text())
    animation_path = LEVEL/'candidate.anim.json'
    animation = json.loads(animation_path.read_text())
    require_current_hand_model(source)
    require_current_hand_model(animation)
    OUT.mkdir(exist_ok=False)
    rigs = {s: HandRig(s) for s in ('L', 'R')}
    frames = [json.loads(p.read_text()) for p in KNOTS.values()]
    times = [f['t'] for f in frames]
    values = np.array([np.r_[f['hands']['L']['root']['pos'],
                              pose_vector(rigs['L'], f['hands']['L'])[6:]] for f in frames])
    inputs = [BASE, animation_path, *KNOTS.values(), Path(__file__),
              ROOT/'blockout/rig/c2_path.py', ROOT/'lab/native_joint_path_audit.py']
    pins = {str(p.relative_to(ROOT)): sha(p) for p in inputs}
    publish(OUT/'PROTOCOL.json', dict(status='reported', input_sha256=pins,
        knot_sites=list(KNOTS), knots={str(i): str(p.relative_to(ROOT)) for i,p in KNOTS.items()},
        hand_scale=.7284, source_rotation_retained=True, original_duties_retained=True,
        rest_boundary_diagnostic=True, source_join_certified=False,
        scope='Exact-knot bounded minimum-jerk translation/joint path. Source rotation/context not C2 certified.',
        performance_accepted=False, rig_promoted=False))
    path = BoundedMinimumJerk(times, values, 1/animation['fps'])
    if (np.any(path.controls[:,:,3:] < rigs['L'].lo-1e-9)
            or np.any(path.controls[:,:,3:] > rigs['L'].hi+1e-9)
            or any(e > tol for e,tol in zip(path.join_residuals().values(), (1e-9,1e-7,1e-5)))):
        raise ValueError('Continuous anatomy/C2 coordinate guard failed')
    descriptor = dict(schema='level-palm-power-path/v1', times_seconds=times,
        coefficients=path.coefficients.tolist(), controls=path.controls.tolist(),
        coordinate_order=['root_x_m', 'root_y_m', 'root_z_m', 'native_joint_radians'],
        source_rotation='unchanged source evaluator', joins=path.join_residuals(),
        solves=path.solves, endpoint_jets='zero; NOT matched to source', performance_accepted=False)
    publish(OUT/'PATH.json', descriptor)
    # Saved descriptor round-trip is checked before any measurements.
    loaded = json.loads((OUT/'PATH.json').read_text())
    if not np.array_equal(np.asarray(loaded['coefficients']), path.coefficients):
        raise AssertionError('Descriptor round trip changed path')
    from blockout.skin import Skin
    from blockout.subdivision import catmull_clark
    from blockout.rig.playing_posture import audit_playing_posture
    from lab.native_joint_path_audit import evaluate_vertices, summarize
    skin = Skin('L', scale=.7284)
    surface = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    rows = []
    display = copy.deepcopy(animation)
    display['frames'] = []
    display.pop('qa', None)
    for site in np.arange(65., 70.000001, .25):
        frame = emit(animation, float(site), path, rigs)
        ref = context(animation, float(site), rigs)
        if (frame['hands']['R'] != ref['hands']['R'] or frame['keys'] != ref['keys']
                or frame['hands']['L']['root']['rot'] != ref['hands']['L']['root']['rot']
                or frame['hands']['L']['assigned_keys'] != ref['hands']['L']['assigned_keys']):
            raise AssertionError('Source context/ownership/rotation changed')
        inverted = actuate(source, frame, surface[0]@skin.from_frame(frame['hands']['L']), skin, surface)
        for treatment, f in [('source', ref), ('connected_source_commands', frame),
                             ('connected_skin_commands', inverted)]:
            v = surface[0]@skin.from_frame(f['hands']['L'])
            record = evaluate_vertices(source, f, 'L', v, skin, surface)
            posture = audit_playing_posture(dict(animation, frames=[f]))
            row = dict(site=float(site), treatment=treatment, time=f['t'], posture=posture, **record)
            publish(OUT/'sites'/f'{treatment}_{site:g}.json', row)
            rows.append(row)
            print(treatment, float(site), record['sampled_action_clear'],
                  record['self_intersections'], record['instrument']['maximum_penetration_mm'], flush=True)
        if site in (65, 66, 67, 68, 69, 70):
            display['frames'].append(inverted)
    publish(OUT/'display.anim.json', display)
    grid = np.linspace(times[0], times[-1], 641)
    motion = {}
    for order, label in ((1, 'speed'), (2, 'acceleration'), (3, 'jerk')):
        d = np.array([path.at(float(t), order) for t in grid])
        motion[label] = dict(max_root=float(abs(d[:,:3]).max()),
                            max_joint=float(abs(d[:,3:]).max()),
                            rms_joint=float(np.sqrt(np.mean(d[:,3:]**2))))
    if any(sha(ROOT/p) != h for p,h in pins.items()):
        raise ValueError('Pinned input changed')
    summary = {k: summarize([r for r in rows if r['treatment'] == k])
               for k in ('source', 'connected_source_commands', 'connected_skin_commands')}
    publish(OUT/'RESULT.json', dict(status='reported', summary=summary,
        joint_translation_join_residuals=path.join_residuals(), motion=motion,
        command_experiment='Paired immutable source commands versus independent finite-skin bass44 inversion; no changed notes or ownership.',
        posture_pass=all(r['posture']['passed'] for r in rows),
        geometry_action_all_samples=all(r['sampled_action_clear'] for r in rows if r['treatment']=='connected_skin_commands'),
        continuous_clearance_certified=False, actual_blender_audited=False,
        source_join_certified=False, performance_accepted=False, rig_promoted=False))
    print('CONNECTED_PATH_REPORTED; NOT_PLAYING_ACCEPTANCE', json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
