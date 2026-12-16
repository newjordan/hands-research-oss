"""Experimental whole-hand contact-first/nullspace solve; NOT a rig default.

Source-time holds, not activation/approach membership, identify primary digits.
All original targets and original collision functions remain in the secondary
objective. Primary contact/collision recovery uses unchanged native motion/joint
bounds. Secondary motion is projected into the local contact nullspace and is
accepted only after nonlinear contact and collision checks. This is a sampled
native proxy, NOT a rendered-skin, continuous-clearance or naturalness proof.
"""
import hashlib
from pathlib import Path

import numpy as np

from lab import piano_random_probe as probe
from blockout.rig.hand import HandRig


def duty_mask(hand, j, time):
    """Current source duties only; never treat a high approach gain as a hold."""
    return np.array([a is not None and any(e[2] == a[0] and e[0] <= time < e[1]
                    for e in hand['ev'][f])
                    for f, a in enumerate(hand['act'][j])], dtype=bool)


def pose_bounds(rig, prev, ref_pos, W, fix_root=False):
    x = (np.r_[ref_pos, np.zeros(3), rig.q_rest] if prev is None
         else np.array(prev, float))
    if prev is not None and not fix_root:
        x[:3] = .5 * x[:3] + .5 * ref_pos
        x[3:6] *= .5
    qlo, qhi = rig._motion_bounds(x, W)
    lo, hi = np.r_[np.full(6, -np.inf), qlo], np.r_[np.full(6, np.inf), qhi]
    if W.get('root_bounds') is not None:
        lo[:3], hi[:3] = W['root_bounds']
    if W.get('root_rotation_bounds') is not None:
        lo[3:6], hi[3:6] = W['root_rotation_bounds']
    ml, mh = rig._translation_bounds(W)
    lo[:3], hi[:3] = np.maximum(lo[:3], ml), np.minimum(hi[:3], mh)
    if np.any(lo > hi):
        raise ValueError('Inconsistent original hierarchy bounds')
    return lo, hi


def nullspace(matrix, columns):
    if not len(matrix):
        return np.eye(columns)
    _, singular, vh = np.linalg.svd(matrix, full_matrices=True)
    rank = int(np.sum(singular > max(1e-10, singular[0] * 1e-8))) if len(singular) else 0
    return vh[rank:].T


def secondary_refine(rig, initial, args, held, lo, hi, iterations=2):
    """Retain primary pad quality nonlinearly, not merely in a linearized model."""
    ref_rot, _ref_pos, targets, weights, env, _forearm, W, _last = args
    free = np.flatnonzero(lo < hi)
    x = np.clip(initial, lo, hi)
    target = np.asarray([targets[f] for f in np.flatnonzero(held)])

    def observe(value):
        residual, pose = rig.residuals(value, *args)
        rr, rp, pts, pads = pose
        points = np.asarray(pads)[held]
        environment = np.zeros(0) if env is None else np.asarray(env(
            [ch.samples(p, R) for ch, p, R in zip(rig.chains, pts, rig._rots)], rr, rp)).ravel()
        separation = rig._skin_clearances(rig._skin_geometry(pts, rig._rots))
        # Componentwise native collision proxy constraints; no changed tolerance.
        violations = np.r_[np.maximum(environment, 0.),
            np.maximum(W.get('self_gap', .0005) - W.get('self_compliance', .001) - separation, 0.)]
        return residual, points, violations

    r, pads, collision = observe(x)
    primary_error = np.linalg.norm(pads - target, axis=1)
    protected_collision = collision.copy()
    accepted = 0
    for _ in range(iterations):
        J = np.empty((len(r), len(free)))
        C = np.empty((pads.size, len(free)))
        for k, i in enumerate(free):
            h = min(1e-5, hi[i] - x[i])
            if h < 1e-8:
                h = -min(1e-5, x[i] - lo[i])
            if abs(h) < 1e-12:
                J[:, k] = 0.
                C[:, k] = 0.
                continue
            trial = x.copy()
            trial[i] += h
            tr, tp, _ = observe(trial)
            J[:, k] = (tr-r)/h
            C[:, k] = ((tp-pads)/h).ravel()
        Z = nullspace(C, len(free))
        if Z.shape[1] == 0:
            break
        JZ = J @ Z
        delta = np.linalg.solve(JZ.T @ JZ + 1e-5*np.eye(Z.shape[1]), -JZ.T @ r)
        step = np.zeros_like(x)
        step[free] = Z @ delta
        success = False
        for scale in (1., .5, .25, .125, .0625, .03125):
            trial = np.clip(x + scale*step, lo, hi)
            tr, tp, tc = observe(trial)
            # 1 micrometre nonlinear evaluation allowance, never an acceptance
            # threshold for note hits or collisions. Baseline gates remain fixed.
            if (tr @ tr < r @ r and
                    np.all(np.linalg.norm(tp-target, axis=1) <= primary_error + 1e-6) and
                    np.all(tc <= protected_collision + 1e-6)):
                x, r, pads, collision = trial, tr, tp, tc
                accepted += 1
                success = True
                break
        if not success:
            break
    return x, dict(secondary_steps=accepted,
        primary_error_mm=(primary_error*1000).tolist(),
        final_error_mm=(np.linalg.norm(pads-target, axis=1)*1000).tolist(),
        max_collision_increase_mm=float(1000*np.max(collision-protected_collision, initial=0.)))


class ContactHierarchy:
    def __init__(self):
        self.original_prepare = probe.piano.prepare_plan
        self.original_frame = probe.piano._solve_frame
        self.original_solve = HandRig.solve
        self.context = {}
        self.records = []

    def prepare(self, *args, **kwargs):
        plan = self.original_prepare(*args, **kwargs)
        for hand in plan.hands.values():
            hand['_hierarchy_times'] = plan.times
        return plan

    def frame(self, hands, j, *args, **kwargs):
        old = self.context
        self.context = {name: duty_mask(hand, j, float(hand['_hierarchy_times'][j]))
                        for name, hand in hands.items()}
        try:
            return self.original_frame(hands, j, *args, **kwargs)
        finally:
            self.context = old

    def solve(self, rig, ref_rot, ref_pos, targets, weights, prev=None,
              env=None, forearm=None, iters=12, W=None, last=None, fix_root=False):
        held = self.context.get(rig.side, np.zeros(5, bool))
        if fix_root or not np.any(held):
            return self.original_solve(rig, ref_rot, ref_pos, targets, weights,
                prev=prev, env=env, forearm=forearm, iters=iters, W=W,
                last=last, fix_root=fix_root)
        w = dict(comfort=4e-5, couple=5e-5, root_pos=.5, root_rot=2e-4,
                 wrist=1e-3, env=1.)
        w.update(W or {})
        w = rig._contact_weights(w, weights)
        # Leave anatomical coupling, thumb pad-down, environment and separation
        # penalties intact. Only soft preferences and non-current targets move
        # to the second level; no altered source events, contacts or anatomy.
        primary_w = {**w, 'comfort': 0., 'root_pos': 0., 'root_rot': 0.,
                     'wrist': 0., 'smooth': 0.}
        primary_weights = [weight if held[f] else np.zeros_like(weight)
                           for f, weight in enumerate(weights)]
        primary, _, _ = self.original_solve(rig, ref_rot, ref_pos, targets,
            primary_weights, prev=prev, env=env, forearm=forearm, iters=iters,
            W=primary_w, last=last, fix_root=fix_root)
        lo, hi = pose_bounds(rig, prev, np.asarray(ref_pos), w)
        args = (ref_rot, ref_pos, targets, weights, env, forearm, w, last)
        x, record = secondary_refine(rig, primary, args, held, lo, hi)
        self.records.append(dict(hand=rig.side, held=held.tolist(), **record))
        _, pose = rig.residuals(x, *args)
        misses = [None if target is None else float(np.linalg.norm(pose[3][f]-target))
                  for f, target in enumerate(targets)]
        return x, pose, misses

    def __enter__(self):
        probe.piano.prepare_plan = self.prepare
        probe.piano._solve_frame = self.frame
        owner = self
        def solve(rig, *args, **kwargs):
            return owner.solve(rig, *args, **kwargs)
        HandRig.solve = solve
        return self

    def __exit__(self, *args):
        probe.piano.prepare_plan = self.original_prepare
        probe.piano._solve_frame = self.original_frame
        HandRig.solve = self.original_solve


def main(argv=None):
    with ContactHierarchy() as hierarchy:
        probe.main(argv, experiment=dict(intervention='source-duty-nullspace-hierarchy/v1',
            experiment_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            performance_accepted=False, rig_promoted=False))
    print('HIERARCHY_DIAGNOSTIC', len(hierarchy.records),
          'secondary_steps', sum(r['secondary_steps'] for r in hierarchy.records), flush=True)


if __name__ == '__main__':
    main()
