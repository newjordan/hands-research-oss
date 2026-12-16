"""Reconcile one restored pose with independent skin-derived hinge travel.

This exports no trajectory. The proposal is not a key command: hinge depths are
computed from fixed distal skin, with unchanged source note ownership. Complete
geometry and original duties must pass again in the achieved scene.
"""
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.piano_geometry import scene_from_animation
from blockout.rig.pose_io import require_current_hand_model
from blockout.skin import Skin
from blockout.skin_action import skin_key_action
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import evaluate_vertices
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.skin_action_trial import original_duties


def reconcile(directory, out):
    source_path = directory/'duty_source.anim.json'
    display_path = directory/'display.anim.json'
    source, display = (json.loads(p.read_text()) for p in (source_path, display_path))
    require_current_hand_model(source)
    require_current_hand_model(display)
    if len(display['frames']) != 1:
        raise ValueError('Only one static boundary is supported')
    result = json.loads((directory/'RESULT.json').read_text())
    if not result['report']['accepted']:
        raise ValueError('Reconciliation requires a geometrically accepted pose')
    side = result['protocol']['side']
    frame = copy.deepcopy(display['frames'][0])
    old_depths = copy.deepcopy(frame['keys'])
    skin = Skin(side, scale=.7284)
    surface, _ = surface_geometry(skin)
    operator, faces = surface
    vertices = operator@skin.from_frame(frame['hands'][side])
    weights = np.asarray(operator@skin.weights)
    diagonals = [np.concatenate([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]]),
                 np.concatenate([faces[:, [0, 1, 3]], faces[:, [1, 2, 3]]])]
    owners = original_duties(source, frame, side)
    if not owners or any(d['digit'] is None or not d['assigned'] for d in owners):
        raise ValueError('Original owned held duties required')
    inputs = {p.relative_to(ROOT).as_posix(): sha(p) for p in
              [source_path, display_path, directory/'RESULT.json', Path(__file__),
               ROOT/'blockout/skin_action.py', ROOT/'lab/native_joint_path_audit.py',
               ROOT/'blockout/hand_model/skin_bind.npz']}
    # Use the same >.2 fixed distal ownership and full both-diagonal surfaces
    # as the independent audit; do not let fitted geometry choose the owner.
    regions = {}
    for duty in owners:
        digit, pitch = duty['digit'], duty['pitch']
        ids = np.flatnonzero(weights[:, skin.bone_index[f'finger{digit}-3']] > .2)
        mapping = np.full(len(vertices), -1, dtype=int)
        mapping[ids] = np.arange(len(ids))
        triangles = mapping[np.concatenate([t[np.isin(t, ids).all(1)] for t in diagonals])]
        regions[pitch] = (ids, triangles)
    stable = False
    actions = []
    for _ in range(4):
        previous = dict(frame['keys'])
        actions = []
        for duty in owners:
            digit, pitch = duty['digit'], duty['pitch']
            ids, triangles = regions[pitch]
            action = skin_key_action(vertices[ids], lambda depth, p=pitch:
                scene_from_animation(source, dict(frame, keys={**frame['keys'], str(p): depth}),
                                     music_desk=True), pitch, triangles=triangles)
            if not action.supported or action.reason == 'overtravel below key stop':
                raise ValueError('No admissible independent actuation')
            frame['keys'][str(pitch)] = action.depth
            actions.append(dict(source_id=duty['source_id'], digit=digit, pitch=pitch,
                                depth=action.depth, reason=action.reason))
        if max(abs(frame['keys'][p]-previous[p]) for p in frame['keys']) < 1e-8:
            stable = True
            break
    audit = evaluate_vertices(source, frame, side, vertices, skin, surface)
    if not stable:
        audit['sampled_action_clear'] = False
    display.update(frames=[frame], diagnostic_only=True, performance_accepted=False,
        diagnostic_scope='One independently actuated static boundary; not a chronological performance')
    out.mkdir(parents=True, exist_ok=False)
    publish(out/'display.anim.json', display)
    publish(out/'duty_source.anim.json', source)
    manifest = dict(side=side, input_sha256=inputs, sampled_action_clear=audit['sampled_action_clear'],
                    original_owners=owners, stable=stable)
    publish(out/'MANIFEST.json', manifest)
    report = dict(schema='short-hand-boundary-skin-actuation/v1', status='reported',
                  input_sha256=inputs, side=side, frame=0, fixed_point_stable=stable,
                  previous_command_depths=old_depths, achieved_command_depths=frame['keys'],
                  actions=actions, audit=audit, pose_unchanged=True,
                  performance_accepted=False, rig_promoted=False,
                  continuous_time_certified=False, naturalness_validated=False)
    publish(out/'RESULT.json', report)
    print(json.dumps(report), flush=True)
    print('BOUNDARY_CPU_PASS; PERFORMANCE_NOT_ACCEPTED' if audit['sampled_action_clear']
          else 'BOUNDARY_CPU_FAIL; PERFORMANCE_NOT_ACCEPTED', flush=True)
    return audit['sampled_action_clear']


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(0 if reconcile(args.directory.resolve(), args.out.resolve()) else 2)
