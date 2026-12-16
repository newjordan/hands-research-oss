"""Fixed-source-clock axial-skin trial: level wrist and restore ring clearance.

No posture tolerance is changed. Only the ring DOFs can move after an explicit
rigid hand rotation about an existing thumb-support witness. Static experiment.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
from blockout.mesh_self import quad_self_intersections
from blockout.piano_geometry import scene_from_animation
from blockout.rig.playing_posture import audit_playing_posture
from blockout.rig.skin_contact import pose_vector
from blockout.skin_contacts import triangle_key_support
from lab import piano_phase_skin_refit as refit
from lab.piano_axial_skin import AxialSkin
from lab.piano_random_probe import piano
from lab.short_hand_continuous_skin_repair import surface_geometry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('curve', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--nfev', type=int, default=100)
    parser.add_argument('--ring-pip-max-deg', type=float, default=30.)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=False)
    source = json.loads(args.source.read_bytes())
    samples = json.loads((args.curve/'samples.anim.json').read_bytes())
    frame = copy.deepcopy(samples['frames'][-1])
    hand = frame['hands']['R']
    skin = AxialSkin('R', scale=source['hand_scale'])
    surface, distal = surface_geometry(skin)
    rig = piano._rig('R')
    rot = np.array(hand['root']['rot'])
    world = rot @ np.linalg.inv(skin.sk.R0['wrist'])
    across, forward, up = [world @ axis for axis in skin.sk.rest_frame]
    roll = np.arctan2(across[2], up[2])
    delta = Rotation.from_rotvec((roll+np.deg2rad(.05))*forward/np.linalg.norm(forward)).as_matrix()
    vertices = surface[0] @ skin.from_frame(hand)
    ids, tris = distal[1]
    witness = triangle_key_support(vertices[ids], tris, np.arange(len(ids)), 69,
                                   scene_from_animation(samples, frame))
    if not witness['supported']:
        raise ValueError('No supported thumb pivot')
    anchor = np.array(witness['point'])
    q = pose_vector(rig, hand)
    q[:3] = anchor+delta @ (q[:3]-anchor)
    leveled = refit.export_hand(rig, hand, q, delta @ rot, frame['body']['shoulders']['R'])
    frame['hands']['R'] = leveled
    before = refit.evaluate(samples, frame, 'R', leveled, skin, surface, distal)
    refit.Skin = AxialSkin
    native_least_squares = refit.least_squares
    def ring_bounds(fun, x0, *, bounds, **kwargs):
        if len(x0) != 4:
            raise ValueError('Only explicit ring-only trial supported')
        lo, hi = (np.asarray(v).copy() for v in bounds)
        hi[2] = min(hi[2], np.deg2rad(args.ring_pip_max_deg))
        hi[3] = min(hi[3], np.deg2rad(17.))
        x0 = np.clip(x0, lo+1e-9, hi-1e-9)
        return native_least_squares(fun, x0, bounds=(lo, hi), **kwargs)
    refit.least_squares = ring_bounds
    info, candidate = refit.solve_site(source, 18, 'R', max_nfev=args.nfev,
        initial_hand=leveled, free_digits=[3], free_root=False, self_rounds=3,
        rest_preparations=[(3, 76)], contact_depth_ranges={0:(.085,.130), 3:(.015,.040)},
        guard_triangle_pitches=[70,73,75], white_pad_front=True)
    frame['hands']['R'] = candidate
    frame['body']['elbows']['R'] = candidate['elbow']
    contacts = refit.evaluate(samples, frame, 'R', candidate, skin, surface, distal)
    frame['keys'] = contacts['actions']
    self_check = quad_self_intersections(surface[0] @ skin.from_frame(candidate), surface[1])
    posture = audit_playing_posture(dict(samples, frames=[frame]))
    report = dict(status='reported', source_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),
        curve_sha256=hashlib.sha256((args.curve/'samples.anim.json').read_bytes()).hexdigest(),
        pivot=witness, original_roll_deg=float(np.rad2deg(roll)), before=before,
        contacts=contacts, self=self_check, posture=posture, optimizer=info,
        ring_angles_deg=np.rad2deg(pose_vector(rig,candidate)[18:22]).tolist(),
        ring_pip_max_deg=args.ring_pip_max_deg,
        static_only=True, continuous_clearance_proven=False, promoted=False)
    out = copy.deepcopy(source)
    out['frames'][18] = frame
    out.pop('qa',None)
    (args.out/'candidate.anim.json').write_text(json.dumps(out))
    (args.out/'RESULT.json').write_text(json.dumps(report,indent=2))
    print('LEVEL_RING',json.dumps({k:v for k,v in report.items() if k not in ('optimizer','self','before')}),flush=True)


if __name__ == '__main__':
    main()
