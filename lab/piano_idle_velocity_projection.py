"""Project an idle repair into a temporal velocity polytope, then audit real skin.

A separately versioned offline experiment, not a default controller. Input motion
and a proposed idle-only repair are immutable. Protected digits/root/source/key
motion stay exact. No promotion or continuous-clearance claim is made.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.linalg import null_space

from lab.piano_idle_clearance import native_pose, mutable_frames, protected_identity
from lab.piano_random_probe import ROOT, piano, load_piece
from lab.piano_probe_audit import incoming_holds
from lab.piano_collision_metric_audit import inspect_animation
from blockout.rig_qa import analyze, _capsules, capsule_gap
from blockout.skin import Skin
from blockout.piano_geometry import scene_from_animation
from lab.short_hand_continuous_skin_repair import surface_geometry
from blockout.rig.pose_io import require_current_hand_model, animation_hand_scale


def project_track(reference, proposal, mask, lo, hi):
    """Convex QP: redistribute correction rather than clip individual frames.

    The pointwise envelope is the ORIGINAL absolute angle increment. This is
    stronger than percentile/peak constraints: every edge and joint must be no
    faster, so all sorted speed statistics are non-regressing by construction.
    The nonlinear guard checks floating-point feasibility and physical geometry.
    """
    reference, proposal = np.asarray(reference, float), np.asarray(proposal, float)
    mask = np.asarray(mask, bool)
    if reference.shape != proposal.shape or reference.ndim != 2 or len(mask) != len(reference):
        raise ValueError('Incompatible trajectory shapes')
    if not np.isfinite(reference).all() or not np.isfinite(proposal).all():
        raise ValueError('Nonfinite joint trajectory')
    n, width = reference.shape
    ids = np.flatnonzero(mask)
    if not len(ids):
        return reference.copy(), dict(success=True, variables=0, iterations=0)
    # q = reference + E z. No optimization variables exist for protected sites.
    E = np.eye(n)[:, ids]
    D1, D2 = np.diff(np.eye(n), axis=0), np.diff(np.eye(n), n=2, axis=0)
    A1, A2 = np.kron(D1 @ E, np.eye(width)), np.kron(D2 @ E, np.eye(width))
    target = (proposal-reference)[ids].ravel()
    H = np.eye(len(target)) + 2. * A2.T @ A2
    g = -target
    speed0 = np.abs(np.diff(reference, axis=0))
    envelope = speed0
    base = np.diff(reference, axis=0).ravel()

    lower = np.broadcast_to(lo, reference.shape)[ids]-reference[ids]
    upper = np.broadcast_to(hi, reference.shape)[ids]-reference[ids]
    if np.any(lower > 1e-9) or np.any(upper < -1e-9):
        raise ValueError('Inherited input joint-limit violation; do not silently clip')
    # Zero-speed edges are exact equalities, often redundant and more numerous
    # than the variables. Passing those directly to SLSQP can crash its native
    # workspace. Eliminate them BEFORE solving; zero correction is feasible.
    stationary = envelope.ravel() <= 1e-12
    N = null_space(A1[stationary]) if stationary.any() else np.eye(len(target))
    if N.shape[1] == 0:
        return reference.copy(), dict(success=True, variables=0, iterations=0,
            reason='stationary edges pin all corrections')
    M = np.vstack([N, A1[~stationary] @ N])
    lb = np.r_[lower.ravel(), (-envelope.ravel()-base)[~stationary]]
    ub = np.r_[upper.ravel(), (envelope.ravel()-base)[~stationary]]
    reduced_H, reduced_g = N.T @ H @ N, N.T @ g
    jacobian = np.vstack([M, -M])
    constraint = dict(type='ineq', fun=lambda u: np.r_[M@u-lb, ub-M@u],
                      jac=lambda u: jacobian)
    result = minimize(lambda u: .5*u@reduced_H@u+reduced_g@u, np.zeros(N.shape[1]),
        jac=lambda u: reduced_H@u+reduced_g, method='SLSQP',
        constraints=[constraint], options=dict(maxiter=250, ftol=1e-12))
    output = reference.copy()
    output[ids] += (N @ result.x).reshape(len(ids), width)
    violation = float(np.max(np.abs(np.diff(output, axis=0))-envelope))
    if not result.success or violation > 1e-8:
        output = reference.copy()
    return output, dict(success=bool(result.success), message=result.message,
        variables=len(target), reduced_variables=N.shape[1], iterations=int(result.nit), envelope_violation_rad=violation,
        max_projection_correction_deg=float(np.rad2deg(np.max(np.abs(output-reference)))))


def joint_statistics(q):
    speed = np.abs(np.diff(q, axis=0))
    changes = np.diff(q, axis=0)
    reversals = int(((changes[1:]*changes[:-1] < 0) &
        (np.abs(changes[1:]) > np.deg2rad(2)) & (np.abs(changes[:-1]) > np.deg2rad(2))).sum())
    # Every order statistic is checked, not just a potentially hiding percentile.
    return np.sort(speed.ravel()), reversals


def write_digit(rig, hand, finger, q):
    x, rotation = native_pose(rig, hand)
    a, b = rig.sl[finger:finger+2]
    x[6+a:6+b] = q
    _, _, points = rig.points(x, rotation)
    pads = rig.effectors(points, rig._rots)
    trial = copy.deepcopy(hand)
    trial['fingers'][finger] = np.asarray(points[finger]).tolist()
    trial['pads'][finger] = np.asarray(pads[finger]).tolist()
    trial['angles'].update(rig.chains[finger].angles(q))
    return trial


class DigitGuard:
    """Discrete no-regression checks against the ORIGINAL, not a moving goalpost."""
    def __init__(self, original, current, side, finger):
        self.original, self.current, self.side, self.finger = original, current, side, finger
        self.rig = piano._rig(side)
        self.skin = Skin(side, scale=animation_hand_scale(original))
        self.operator, quads = surface_geometry(self.skin)[0]
        self.triangles = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]],
            quads[:, [0, 1, 3]], quads[:, [1, 2, 3]]])
        self.scenes = [scene_from_animation(original, f, music_desk=True) for f in original['frames']]
        self.baseline = [self.site(f['hands'][side], i) for i, f in enumerate(original['frames'])]
        self.pads0 = np.array([f['hands'][side]['pads'][finger] for f in original['frames']])
        self.jerk0 = np.linalg.norm(np.diff(self.pads0, n=3, axis=0), axis=1)
        a, b = self.rig.sl[finger:finger+2]
        self.q0 = np.array([native_pose(self.rig, f['hands'][side])[0][6+a:6+b] for f in original['frames']])
        self.speed0, self.reversals0 = joint_statistics(self.q0)

    def site(self, hand, i):
        scene = self.scenes[i]
        vertices = self.operator @ self.skin.from_frame(hand)
        distance, _ = scene.closest(vertices)
        counts = {scene.specs[b].name: len(ids) for b, ids in
            scene.triangle_contacts(vertices, self.triangles, tolerance=1e-5)}
        caps = _capsules(hand, piano.FINGER_R)
        gaps = np.array([capsule_gap(a, b) for a in caps for b in caps
            if a[3] == self.finger and b[3] != self.finger and not (a[4] == b[4] == 0)])
        q, rotation = native_pose(self.rig, hand)
        rr, rp, points = self.rig.points(q, rotation)
        samples = [ch.samples(p, r) for ch, p, r in
                   zip(self.rig.chains, points, self.rig._rots)]
        depth = {int(k): float(v) for k, v in self.original['frames'][i]['keys'].items()}
        assigned = hand['assigned_keys']
        pressing = [p is not None for p in assigned]
        native = piano._key_env(depth, pressing, rig=self.rig,
            pressing_keys=assigned)(samples, rr, rp)[:sum(map(len, samples))]
        native_max, offset = [], 0
        for chain in samples:
            native_max.append(float(np.max(native[offset:offset+len(chain)])))
            offset += len(chain)
        capsule = [piano._penetration(points[f], piano.FINGER_R[f], depth,
            skip_tip=pressing[f]) for f in range(5)]
        return dict(depth=max(0., -float(distance.min())), count=int((distance < -.001).sum()),
            triangles=counts, gaps=gaps, native=np.asarray(native_max), capsule=np.asarray(capsule))

    def check(self, q, ids):
        speed, reversals = joint_statistics(q)
        if np.any(speed > self.speed0 + 1e-10):
            return False, 'sorted_joint_speed'
        if reversals > self.reversals0:
            return False, 'reversals'
        hands = [f['hands'][self.side] for f in self.current['frames']]
        hands = [write_digit(self.rig, h, self.finger, q[i]) if i in ids else h for i,h in enumerate(hands)]
        pads = np.array([h['pads'][self.finger] for h in hands])
        jerk = np.linalg.norm(np.diff(pads, n=3, axis=0), axis=1)
        if (np.percentile(jerk,95) > np.percentile(self.jerk0,95)+1e-10 or jerk.max() > self.jerk0.max()+1e-10):
            return False, 'pad_jerk'
        for i in ids:
            before, after = self.baseline[i], self.site(hands[i], i)
            for proxy in ('native', 'capsule'):
                if np.any(after[proxy] > np.maximum(before[proxy], .001) + 1e-10):
                    return False, f'{proxy}_proxy:{i}'
            if np.any(after['gaps'] < np.minimum(before['gaps'], 0.)-1e-9):
                return False, f'self_capsule:{i}'
            if after['depth'] > before['depth']+1e-9 or after['count'] > before['count']:
                return False, f'skin_vertex:{i}'
            if any(count > before['triangles'].get(name, 0) for name,count in after['triangles'].items()):
                return False, f'triangle_box_count:{i}'
        for i in ids:
            self.current['frames'][i]['hands'][self.side] = hands[i]
        return True, 'discrete_guard_pass'


def repair(original, proposal):
    require_current_hand_model(original)
    require_current_hand_model(proposal)
    if abs(animation_hand_scale(original)-.7284) > 1e-8:
        raise ValueError('Requires .7284 short-fingers-v1')
    if len(original['frames']) < 4 or not np.isfinite(original['fps']) or original['fps'] <= 0:
        raise ValueError('Need at least four frames and positive finite fps')
    protected_identity(original, proposal)
    candidate = copy.deepcopy(original)
    records = []
    for side in original['frames'][0]['hands']:
        rig = piano._rig(side)
        for finger in range(5):
            a, b = rig.sl[finger:finger+2]
            q0 = np.array([native_pose(rig, f['hands'][side])[0][6+a:6+b] for f in original['frames']])
            qp = np.array([native_pose(rig, f['hands'][side])[0][6+a:6+b] for f in proposal['frames']])
            mask = mutable_frames(original, side, finger)
            fitted, record = project_track(q0, qp, mask, rig.lo[a:b], rig.hi[a:b])
            record.update(side=side, finger=finger, accepted_alpha=0., rejected=[])
            if np.max(np.abs(fitted-q0)) > 1e-10:
                guard = DigitGuard(original, candidate, side, finger)
                for alpha in (1., .75, .5, .25, .125, .0625, .03125, .015625):
                    passed, reason = guard.check(q0+alpha*(fitted-q0), set(np.flatnonzero(mask)))
                    if passed:
                        record['accepted_alpha'] = alpha
                        break
                    record['rejected'].append(dict(alpha=alpha, reason=reason))
            records.append(record)
            print('VELOCITY_PROJECT_DIGIT', json.dumps(record), flush=True)
    identity = protected_identity(original, candidate)
    candidate['qa'] = dict(status='velocity_projection_requires_independent_audit', producer_qa_inherited=False)
    return candidate, records, identity


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--proposal', type=Path, required=True)
    p.add_argument('--piece', required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    original = json.loads(args.baseline.read_text())
    proposal = json.loads(args.proposal.read_text())
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out/'source.py').write_bytes(Path(__file__).read_bytes())
    candidate, records, identity = repair(original, proposal)
    out = args.out/'candidate.anim.json'
    out.write_text(json.dumps(candidate)+'\n')
    notes, _ = load_piece(ROOT/'examples/piano'/args.piece)
    values = {}
    for name, animation, path in [('baseline',original,args.baseline), ('candidate',candidate,out)]:
        audit = analyze(animation, notes, start=animation['start'], duration=len(animation['frames'])/animation['fps'])
        audit['overlapping_score_holds'] = incoming_holds(animation, notes)
        collision = inspect_animation(path)
        (args.out/f'{name}.audit.json').write_text(json.dumps(audit,indent=1)+'\n')
        (args.out/f'{name}.collision.json').write_text(json.dumps(collision,indent=1)+'\n')
        values[name] = dict(onsets=[audit['notes']['onset_physical_contact'],audit['notes']['count']],
            holds=audit['overlapping_score_holds'], motion=audit['motion'], bounds=audit['bounds'],
            separation=audit['separation'], collision={k:v for k,v in collision.items() if k not in ('records','worst_native')})
    report = dict(status='reported', method='idle-correction-velocity-polytope/v4-dual-proxy-guard', identity=identity,
        records=records, values=values, performance_accepted=False, rig_promoted=False,
        input_sha256={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in (args.baseline,args.proposal)},
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.out/'RESULT.json').write_text(json.dumps(report,indent=2)+'\n')
    print('VELOCITY_PROJECTION_MEASURED_NOT_ACCEPTANCE',json.dumps(values),flush=True)


if __name__ == '__main__':
    main()
