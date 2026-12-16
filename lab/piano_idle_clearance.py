"""Opt-in offline temporal idle-digit repair. Never installed in the default rig.

Eliminate all assigned-digit coordinates (including preparation/release) and pin
first/last two frames. Wrists, arms, original source duties and physical key depths
are immutable. Optimize native joint coordinates of unassigned digits, with the
same ellipse/keybed and capsule proxies. This cannot certify rendered skin.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix

from lab.piano_random_probe import ROOT, piano, load_piece
from lab.piano_probe_audit import incoming_holds
from lab.piano_collision_metric_audit import inspect_animation
from blockout.rig_qa import analyze, _capsules, capsule_gap
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.rig.pose_io import require_current_hand_model, animation_hand_scale


def native_pose(rig, hand):
    q = np.array([hand['angles'][b][d] for ch in rig.chains for b, d, *_ in ch.dofs])
    return np.r_[hand['root']['pos'], np.zeros(3), q], np.array(hand['root']['rot'])


def mutable_frames(animation, side, finger):
    mask = np.array([f['hands'][side]['assigned_keys'][finger] is None
                     for f in animation['frames']], bool)
    mask[:2] = False
    mask[-2:] = False
    return mask


def fit_digit(animation, side, finger, max_nfev=45):
    """Sparse nonlinear temporal least squares; hard post-fit checks are separate.

    Candidate objective contains absolute joint third differences, correction
    second differences, both instrument proxies, inherited self-clearance floors,
    and the native 12rad/s speed bound. Soft objectives alone are NOT a pass.
    """
    rig = piano._rig(side)
    frames = animation['frames']
    n, dt = len(frames), 1. / animation['fps']
    a, b = rig.sl[finger:finger+2]
    width = b-a
    poses = [native_pose(rig, f['hands'][side]) for f in frames]
    q0 = np.array([x[6+a:6+b] for x, _ in poses])
    mask = mutable_frames(animation, side, finger)
    ids = np.flatnonzero(mask)
    if not len(ids):
        return dict(side=side, finger=finger, variables=0, applied=False)
    envs, geometry, floors, capsule_floors = [], [], [], []
    for frame, (x, rotation) in zip(frames, poses):
        depth = {int(k): float(v) for k, v in frame['keys'].items()}
        hand = frame['hands'][side]
        assigned = hand['assigned_keys']
        envs.append(piano._key_env(depth, [p is not None for p in assigned],
                                   rig=rig, pressing_keys=assigned))
        _, _, points = rig.points(x, rotation)
        geom = rig._skin_geometry(points, rig._rots)
        geometry.append(geom)
        floors.append(np.minimum(rig._skin_clearances(geom, finger), -.0005))
        caps = _capsules(hand, piano.FINGER_R)
        pairs = [(aa, bb) for aa in caps for bb in caps
                 if aa[3] == finger and bb[3] != finger and not (aa[4] == bb[4] == 0)]
        capsule_floors.append(np.minimum([capsule_gap(aa, bb) for aa, bb in pairs], 0.))

    def site(i, q):
        x, rotation = poses[i]
        trial = x.copy()
        trial[6+a:6+b] = q
        _, _, points = rig.points(trial, rotation)
        samples = [[] for _ in range(5)]
        samples[finger] = rig.chains[finger].samples(points[finger], rig._rots[finger])
        native = envs[i](samples, rotation, x[:3])
        depth = {int(k): float(v) for k, v in frames[i]['keys'].items()}
        capsule = piano._penetration(points[finger], piano.FINGER_R[finger], depth, skip_tip=False)
        clearance = rig._skin_clearances(rig._skin_geometry(points, rig._rots), finger)
        return np.r_[native, capsule, 10.*np.maximum(floors[i]-clearance, 0.)]

    def unpack(z):
        q = q0.copy()
        q[ids] = np.reshape(z, (len(ids), width))
        return q

    site_width = len(site(int(ids[0]), q0[ids[0]]))
    # Local geometric rows, then local prior, correction D2, absolute D3, speed.
    rows = (len(ids)*site_width + n*width + (n-2)*width + (n-3)*width + (n-1)*width
            + (n-3)*3 + (n-2)*3)
    sparsity = lil_matrix((rows, len(ids)*width), dtype=int)
    columns = {int(i): np.arange(k*width, (k+1)*width) for k, i in enumerate(ids)}
    cursor = 0
    for i in ids:
        sparsity[cursor:cursor+site_width, columns[int(i)]] = 1
        cursor += site_width
    for order in (0, 2, 3, 1):
        for i in range(n-order):
            for j in range(i, i+order+1):
                if j in columns:
                    sparsity[cursor:cursor+width, columns[j]] = 1
            cursor += width
    for order in (3, 2):
        for i in range(n-order):
            for j in range(i, i+order+1):
                if j in columns:
                    sparsity[cursor:cursor+3, columns[j]] = 1
            cursor += 3
    assert cursor == rows

    bases = [rig.bases(rotation, x[:3])[finger] for x, rotation in poses]

    def pad_path(q):
        return np.array([rig.chains[finger].effector(*rig.chains[finger].fk(*base, qi))
                         for base, qi in zip(bases, q)])

    def reversals(q):
        dq = np.rad2deg(np.diff(q, axis=0))
        return int(((dq[1:]*dq[:-1] < 0) & (np.abs(dq[1:]) > 2) & (np.abs(dq[:-1]) > 2)).sum())

    baseline_pads = pad_path(q0)
    baseline_jerk = np.linalg.norm(np.diff(baseline_pads, n=3, axis=0), axis=1)
    baseline_reversals = reversals(q0)
    # The section/capsule models are not the driven hand surface. Require an
    # independent full-surface vertex-depth guard at EVERY visible frame too.
    # This is still discrete-time clearance, not a triangle/interframe proof.
    skin = Skin(side, scale=.7284)
    surface, _ = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    scenes = [scene_from_animation(animation, frame, music_desk=True) for frame in frames]

    def skin_depth(hand, i):
        vertices = surface @ skin.from_frame(hand)
        distance, _ = scenes[i].closest(vertices)
        return max(0., -float(distance.min())), int((distance < -.001).sum())

    skin_floors = [skin_depth(frame['hands'][side], i) for i, frame in enumerate(frames)]

    def hard_guard(q):
        if np.max(np.abs(np.diff(q, axis=0)))/dt > piano.JOINT_SPEED_MAX+1e-8:
            return False
        if reversals(q) > baseline_reversals:
            return False
        jerk = np.linalg.norm(np.diff(pad_path(q), n=3, axis=0), axis=1)
        if np.percentile(jerk, 95) > np.percentile(baseline_jerk, 95)+1e-10 or jerk.max() > baseline_jerk.max()+1e-10:
            return False
        for i in ids:
            x, rotation = poses[i]
            trial = x.copy(); trial[6+a:6+b] = q[i]
            _, _, points = rig.points(trial, rotation)
            hand = dict(frames[i]['hands'][side], fingers=np.asarray(points))
            caps = _capsules(hand, piano.FINGER_R)
            pairs = [(aa, bb) for aa in caps for bb in caps
                     if aa[3] == finger and bb[3] != finger and not (aa[4] == bb[4] == 0)]
            gaps = np.array([capsule_gap(aa, bb) for aa, bb in pairs])
            if np.any(gaps < capsule_floors[i]-1e-9):
                return False
            for bone, angles in rig.chains[finger].angles(q[i]).items():
                hand['angles'] = dict(hand['angles'])
                hand['angles'][bone] = angles
            maximum, count = skin_depth(hand, i)
            if maximum > skin_floors[i][0]+.00001 or count > skin_floors[i][1]:
                return False
        return True

    def residual(z):
        q = unpack(z)
        correction = q-q0
        pads = pad_path(q)
        return np.r_[np.concatenate([site(int(i), q[i]) for i in ids]),
            (.0003*correction).ravel(),
            (.004*np.diff(correction, n=2, axis=0)).ravel(),
            (.003*np.diff(q, n=3, axis=0)).ravel(),
            (.1*np.maximum(np.abs(np.diff(q, axis=0))-piano.JOINT_SPEED_MAX*dt, 0.)).ravel(),
            (.5*np.diff(pads, n=3, axis=0)).ravel(),
            (.05*np.diff(pads, n=2, axis=0)).ravel()]

    lower = np.maximum(rig.lo[a:b], q0[ids]-.7)
    upper = np.minimum(rig.hi[a:b], q0[ids]+.7)
    result = least_squares(residual, q0[ids].ravel(), bounds=(lower.ravel(), upper.ravel()),
        jac_sparsity=sparsity.tocsr(), max_nfev=max_nfev, ftol=1e-7, xtol=1e-7, gtol=1e-9,
        diff_step=1e-5, tr_solver='lsmr')
    fitted = unpack(result.x)
    # Exact speed feasibility is not inferred from a least-squares penalty.
    # Backtrack the correction (never the protected reference coordinates).
    alpha = 1.
    final = fitted
    guarded = False
    for _ in range(12):
        final = q0 + alpha*(fitted-q0)
        if hard_guard(final):
            guarded = True
            break
        alpha *= .5
    if not guarded:
        alpha = 0.
        final = q0.copy()
    qstep = float(np.max(np.abs(np.diff(final, axis=0))))/dt
    # Never export a chronological speed or anatomy violation. Inherited input
    # violations are not silently clipped or repaired in protected coordinates.
    admissible = (guarded and np.all(final >= rig.lo[a:b]-1e-10) and np.all(final <= rig.hi[a:b]+1e-10)
                  and qstep <= piano.JOINT_SPEED_MAX+1e-8)
    if admissible:
        for i in ids:
            x, rotation = poses[i]
            x = x.copy()
            x[6+a:6+b] = final[i]
            hand = frames[i]['hands'][side]
            _, _, points = rig.points(x, rotation)
            pads = rig.effectors(points, rig._rots)
            hand['fingers'][finger] = np.asarray(points[finger]).tolist()
            hand['pads'][finger] = np.asarray(pads[finger]).tolist()
            for bone, angles in rig.chains[finger].angles(final[i]).items():
                hand['angles'][bone] = angles
    return dict(side=side, finger=finger, variables=int(len(ids)*width), applied=bool(admissible),
        solver_success=bool(result.success), solver_status=int(result.status), nfev=int(result.nfev),
        initial_cost=float(.5*np.sum(residual(q0[ids].ravel())**2)), fitted_cost=float(result.cost),
        final_cost=float(.5*np.sum(residual(final[ids].ravel())**2)), backtrack_alpha=alpha,
        max_joint_speed_rad_s=qstep, max_joint_correction_deg=float(np.rad2deg(np.max(np.abs(final-q0)))))


def protected_identity(original, candidate):
    """Exact structural preservation, not a floating-point penalty tolerance."""
    if len(original['frames']) != len(candidate['frames']):
        raise ValueError('Frame count changed')
    identity = dict(metadata=all(original[k] == candidate[k] for k in original if k not in ('frames', 'qa')),
                    clocks=True, keys=True, bodies=True, roots=True, protected_digits=True, boundary_frames=True)
    for i, (before, after) in enumerate(zip(original['frames'], candidate['frames'])):
        identity['clocks'] &= before['t'] == after['t']
        identity['keys'] &= before['keys'] == after['keys']
        identity['bodies'] &= all(before.get(k) == after.get(k) for k in ('body', 'press', 'energy'))
        if i < 2 or i >= len(original['frames'])-2:
            identity['boundary_frames'] &= before == after
        for side, hand in before['hands'].items():
            other = after['hands'][side]
            identity['roots'] &= all(hand[k] == other[k] for k in ('root', 'wrist', 'elbow', 'assigned_keys', 'activation'))
            rig = piano._rig(side)
            for f, assignment in enumerate(hand['assigned_keys']):
                if assignment is not None:
                    identity['protected_digits'] &= hand['pads'][f] == other['pads'][f] and hand['fingers'][f] == other['fingers'][f]
                    identity['protected_digits'] &= all(hand['angles'][b] == other['angles'][b] for b in rig.chains[f].bones)
    if not all(identity.values()):
        raise ValueError(f'Protected pose changed: {identity}')
    return identity


def repair(animation, max_nfev=45):
    require_current_hand_model(animation)
    if abs(animation_hand_scale(animation)-.7284) > 1e-8:
        raise ValueError('This bounded experiment requires the .7284 short-finger model')
    if len(animation['frames']) < 4 or not np.isfinite(animation['fps']) or animation['fps'] <= 0:
        raise ValueError('Temporal repair requires at least four frames and a finite positive fps')
    if max_nfev < 1:
        raise ValueError('max_nfev must be positive')
    candidate = copy.deepcopy(animation)
    records = []
    for side in animation['frames'][0]['hands']:
        for finger in range(5):
            record = fit_digit(candidate, side, finger, max_nfev=max_nfev)
            records.append(record)
            print('IDLE_DIGIT', json.dumps(record), flush=True)
    identity = protected_identity(animation, candidate)
    # Native producer QA describes the immutable input, not this new artifact.
    candidate['qa'] = dict(status='offline_repair_requires_independent_audit', producer_qa_inherited=False)
    return candidate, records, identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--animation', required=True, type=Path)
    parser.add_argument('--piece', required=True)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--max-nfev', default=45, type=int)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    original = json.loads(args.animation.read_text())
    candidate, records, identity = repair(original, args.max_nfev)
    out = args.out/'candidate.anim.json'
    out.write_text(json.dumps(candidate)+'\n')
    notes, _ = load_piece(ROOT/'examples/piano'/args.piece)
    values = {}
    for name, animation, path in [('baseline', original, args.animation), ('candidate', candidate, out)]:
        audit = analyze(animation, notes, start=animation['start'], duration=len(animation['frames'])/animation['fps'])
        audit['overlapping_score_holds'] = incoming_holds(animation, notes)
        (args.out/f'{name}.audit.json').write_text(json.dumps(audit, indent=1)+'\n')
        collision = inspect_animation(path)
        (args.out/f'{name}.collision.json').write_text(json.dumps(collision, indent=1)+'\n')
        values[name] = dict(onsets=[audit['notes']['onset_physical_contact'],audit['notes']['count']],
            holds=audit['overlapping_score_holds'], motion=audit['motion'], bounds=audit['bounds'],
            separation=audit['separation'], collision={k:v for k,v in collision.items() if k not in ('records','worst_native')})
    report = dict(status='reported', performance_accepted=False, rig_promoted=False,
        method='native-temporal-idle-coordinate-elimination/v4-surface-guards', identity=identity, records=records, values=values,
        input=str(args.animation), input_sha256=hashlib.sha256(args.animation.read_bytes()).hexdigest(),
        sources_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in
          ('lab/piano_idle_clearance.py','blockout/piano.py','blockout/rig/hand.py')})
    (args.out/'RESULT.json').write_text(json.dumps(report,indent=2)+'\n')
    print('IDLE_REPAIR_MEASURED', json.dumps(values), flush=True)


if __name__ == '__main__':
    main()
