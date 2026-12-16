"""Fresh, hash-bound right-hand static gates for serialized axial diagnostics.

Recomputes actions, both-diagonal self/keyboard intersections and duty support.
Does not reuse safety booleans from the generator. Not continuous certification.
"""
import argparse
import hashlib
import json
import multiprocessing
from pathlib import Path

import numpy as np

from blockout.mesh_self import quad_self_intersections
from blockout.performer import UPPER_ARM, FOREARM
from blockout.rig.skin_contact import pose_vector
from blockout.rig.playing_posture import audit_playing_posture
from blockout.skin_contacts import triangle_key_support
from blockout.piano_geometry import scene_from_animation
from lab.piano_axial_skin import AxialSkin
from lab.piano_random_probe import piano
from lab.piano_phase_skin_refit import duties, evaluate
from lab.short_hand_continuous_skin_repair import surface_geometry

_STATE = None


def audit_frame(index):
    animation, skin, surface, distal, rig = _STATE
    frame = animation['frames'][index]
    hand = frame['hands']['R']
    op, faces = surface
    vertices = op@skin.from_frame(hand)
    fresh = evaluate(animation, frame, 'R', hand, skin, surface, distal)
    ss = quad_self_intersections(vertices, faces)
    held = duties(animation, animation['start']+frame['t'], 'R')
    active = {str(p) for _, p in held}
    support = []
    # The serialized scene, not a private substitute, is authoritative here.
    scene = scene_from_animation(animation, frame)
    for finger, pitch in held:
        ids, tris = distal[finger+1]
        witness = triangle_key_support(vertices[ids], tris, np.arange(len(ids)), pitch, scene)
        action = next((r for r in fresh['per_digit']
                       if r['digit'] == finger+1 and r['pitch'] == pitch), None)
        support.append(dict(digit=finger+1, pitch=pitch, witness=witness,
                            depth=action['depth'] if action else 0.,
                            held_ok=bool(witness['supported'] and action
                                         and action['supported'] and action['depth'] >= .8)))
    q = pose_vector(rig, hand)[6:]
    shoulder = np.asarray(frame['body']['shoulders']['R'])
    elbow, wrist = np.asarray(hand['elbow']), np.asarray(hand['wrist'])
    arm_error = max(abs(np.linalg.norm(elbow-shoulder)-UPPER_ARM),
                    abs(np.linalg.norm(wrist-elbow)-FOREARM))*1000
    posture = audit_playing_posture(dict(animation, frames=[frame]))
    keys = set(frame['keys']) | set(fresh['actions'])
    key_error = max([abs(frame['keys'].get(k, 0.)-fresh['actions'].get(k, 0.))
                     for k in keys] or [0.])
    wrong = {k: v for k, v in fresh['actions'].items() if k not in active and v >= .5}
    gates = dict(held_support=bool(support) and all(x['held_ok'] for x in support),
                 self_clear=ss['surface_intersection_clear'],
                 no_degenerate=ss['degenerate_triangles'] == 0,
                 saved_key_triangle_clear=fresh['saved_scene']['triangle_box_pairs'] == 0,
                 saved_key_penetration=fresh['saved_scene']['max_penetration_mm'] <= .01,
                 saved_keys_match_achieved=key_error < 1e-9,
                 no_wrong_half=not wrong,
                 joint_bounds=bool(np.all(q >= rig.lo-1e-8) and np.all(q <= rig.hi+1e-8)),
                 arm_lengths=bool(arm_error <= .01),
                 right_posture=not any(f['side'] == 'R' for f in posture['failures']))
    row = dict(index=index, score_time=animation['start']+frame['t'], gates=gates,
               support=support, arm_error_mm=float(arm_error), key_depth_error=key_error,
               fresh_contacts=fresh, fresh_self=ss, posture=posture,
               samples_sha256=animation['_audit_samples_sha256'],
               auditor_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    # Preserve finished fresh measurements even if a later worker/report fails.
    sitepath = Path(animation['_audit_directory'])/f'INDEPENDENT_SITE_{index:03d}.json'
    with sitepath.open('x') as stream:
        json.dump(row, stream, indent=2)
    print('AXIAL_INDEPENDENT_SITE', index, gates, flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--resume-sites', action='store_true')
    args = parser.parse_args()
    if args.out.exists() or not 1 <= args.workers <= 8:
        raise ValueError('Fresh output and 1..8 workers required')
    animation_raw = (args.directory/'samples.anim.json').read_bytes()
    report_raw = (args.directory/'RESULT.json').read_bytes()
    animation = json.loads(animation_raw)
    report = json.loads(report_raw)
    if hashlib.sha256(animation_raw).hexdigest() != report['samples_sha256']:
        raise ValueError('Animation changed')
    for name, expected in report['inputs'].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Input changed: {name}')
    if len(animation['frames']) != len(report['rows']) or not animation['frames']:
        raise ValueError('Nonempty matched samples required')
    for i, (frame, row) in enumerate(zip(animation['frames'], report['rows'])):
        if i != row['index'] or abs(animation['start']+frame['t']-row['score_time']) > 1e-10:
            raise ValueError('Row time or identity changed')
    skin = AxialSkin('R', scale=animation['hand_scale'])
    if skin.lab_policy != report['skin_policy']:
        raise ValueError('Skin policy changed')
    surface, distal = surface_geometry(skin)
    animation['_audit_directory'] = str(args.out.parent.resolve())
    animation['_audit_samples_sha256'] = report['samples_sha256']
    global _STATE
    _STATE = animation, skin, surface, distal, piano._rig('R')
    pending = []
    reused = {}
    for i in range(len(animation['frames'])):
        path = args.out.parent/f'INDEPENDENT_SITE_{i:03d}.json'
        if path.exists():
            if not args.resume_sites:
                raise ValueError('Existing site measurements require explicit resume')
            row = json.loads(path.read_bytes())
            if (row['index'] != i or row['score_time'] != report['rows'][i]['score_time']
                    or row['samples_sha256'] != report['samples_sha256']
                    or row['auditor_sha256'] != hashlib.sha256(Path(__file__).read_bytes()).hexdigest()):
                raise ValueError('Resume site differs')
            reused[i] = row
        else:
            pending.append(i)
    if args.workers == 1:
        new_rows = [audit_frame(i) for i in pending]
    else:
        with multiprocessing.get_context('fork').Pool(args.workers) as pool:
            new_rows = pool.map(audit_frame, pending)
    rows = sorted(list(reused.values())+new_rows, key=lambda r: r['index'])
    result = dict(status='reported', rows=rows,
                  all_selected_hand_static_gates=all(all(r['gates'].values()) for r in rows),
                  samples_sha256=hashlib.sha256(animation_raw).hexdigest(),
                  report_sha256=hashlib.sha256(report_raw).hexdigest(),
                  auditor_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  scope='Fresh saved-scene right-hand sampled static gates only',
                  continuous_time_checked=False, interhand_checked=False,
                  naturalness_accepted=False, promoted=False)
    with args.out.open('x') as stream:
        json.dump(result, stream, indent=2)
    print('AXIAL_INDEPENDENT', result['all_selected_hand_static_gates'], flush=True)


if __name__ == '__main__':
    main()
