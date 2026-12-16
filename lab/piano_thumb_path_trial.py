"""Bounded reserve/travel proposal; full interval C2 bundle is separate admission.

Only native thumb angles move. Frozen wrist, all other fingers, clocks, source
identity, limits and tolerances. Least squares and finite screening are NOT
certificates. Outputs refuse overwrite. No production modifications.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from blockout import piano
from blockout.rig_qa import key_surface
from blockout.rig.interval_path import certify_path
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_feasibility_trial import facts, dump
from lab.piano_interval_thumb_trial import native_margin


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--seed', type=Path, default=Path('artifacts/realism/piano_thumb_bundle_20261015_iteration21_final'))
    ap.add_argument('--bank', type=Path, default=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid'))
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--max-nfev', type=int, default=160)
    ap.add_argument('--refine', type=Path,
                    help='contract a saved proposal about its center, then grade afresh')
    ap.add_argument('--span', type=float, default=.5)
    args = ap.parse_args()
    if not 1 <= args.max_nfev <= 1000 or not 0 < args.span <= 1:
        ap.error('bounded optimization budget required')
    args.out.mkdir(parents=True, exist_ok=False)
    proto = json.loads((args.bank/'PROTOCOL.json').read_text())
    seed = json.loads((args.seed/'CANDIDATE.json').read_text())
    g = graph_from_protocol(proto)
    roles = tuple(map(tuple, seed['roles']))
    if roles != ((15, 0),):
        raise ValueError('this proposal is for frozen source15/thumb only')
    qseed = np.asarray(seed['q0'])
    start, end = proto['times'][3:5]
    h = end-start
    f = 0
    idx = slice(3+g.rig.sl[f], 3+g.rig.sl[f+1])
    lo, hi = np.asarray(g.limits.lower)[idx], np.asarray(g.limits.upper)[idx]
    pad0 = np.asarray(facts(g, qseed, start, roles, roles)['pads'][0])
    key = g.keyboard[69]
    attempts = []

    def solve(y_offset, depth, initial):
        target = pad0.copy()
        target[1] += y_offset
        target[2] = key_surface(key, target[1], depth)
        calls = 0
        def residual(x):
            nonlocal calls
            calls += 1
            q = qseed.copy()
            q[idx] = x
            rr, rp, pads, samples, clear = g._geometry(q)
            # Fixed requested depth is only the proposal envelope. Admission
            # always recomputes native depth from actual pad ownership.
            env = np.asarray(piano._key_env({69: depth}, [True]+[False]*4,
                rig=g.rig, pressing_keys=[69]+[None]*4)(samples, rr, rp))
            return np.r_[(pads[0]-target)/.001,
                         np.maximum(env-.00035, 0)/.0002,
                         np.maximum(-.00035-clear, 0)/.0002,
                         max(.10-native_margin(g, q), 0)*10,
                         .0001*(x-qseed[idx])]
        opt = least_squares(residual, np.clip(initial[idx], lo+1e-12, hi-1e-12),
            bounds=(lo, hi), max_nfev=args.max_nfev,
            ftol=1e-10, xtol=1e-10, gtol=1e-10)
        q = qseed.copy()
        q[idx] = opt.x
        info = facts(g, q, start, roles, roles)
        actual = np.asarray(info['pads'][0])
        travel = key['top']-key_surface(key, actual[1], 1.)
        info['actual_depth'] = float((key['top']-actual[2])/travel)
        info['held_upper_reserve'] = float(key_surface(key, actual[1], g.spec.minimum_hold_depth)-actual[2])
        record = dict(y_offset=y_offset, target_depth=depth, target=target.tolist(),
            q=q.tolist(), nfev=int(opt.nfev), calls=calls,
            solver_status=int(opt.status), cost=float(opt.cost), grade=info)
        attempts.append(record)
        dump(args.out/'ATTEMPTS.json', attempts)
        print('PROPOSAL', y_offset, depth, opt.nfev, calls, info, flush=True)
        return q, info

    pairs = []
    refinements = []
    if args.refine:
        prior = json.loads((args.refine/'CANDIDATE.json').read_text())
        if prior['times'] != [start, start+h/2, end] or prior['roles'] != [[15, 0]]:
            raise ValueError('refinement must retain original clock and role')
        oldleft, oldright = np.array(prior['coordinates'])[[0, -1]]
        middle = (oldleft+oldright)/2
        left = middle+args.span*(oldleft-middle)
        right = middle+args.span*(oldright-middle)
        left[:3] = right[:3] = qseed[:3]
        refinements.append((prior['target_depth'], prior['amplitude']*args.span, left, right))
    for depth in (() if args.refine else (.90, .95)):
        center, _ = solve(0., depth, qseed)
        for amplitude in (.001, .0005, .00025):
            left, lf = solve(-amplitude, depth, center)
            right, rf = solve(amplitude, depth, center)
            if lf['reasons'] or rf['reasons']:
                continue
            refinements.append((depth, amplitude, left, right))
    for depth, amplitude, left, right in refinements:
        lf = facts(g, left, start, roles, roles)
        rf = facts(g, right, end, roles, roles)
        # A global rest-to-rest minimum joint-jerk quintic represented by
        # two Hermite pieces with one exact shared knot jet (no forced stop).
        qmid = (left+right)/2
        qmid[:3] = left[:3]
        vmid = 1.875*(right-left)/h
        q = np.array([left, qmid, right])
        v = np.array([np.zeros(len(left)), vmid, np.zeros(len(left))])
        a = np.zeros_like(q)
        times = [start, start+h/2, end]
        failures = Counter()
        minimum_reserve = float('inf')
        for u in np.linspace(0, 1, 65):
            pose = left+(right-left)*(10*u**3-15*u**4+6*u**5)
            info = facts(g, pose, start+u*h, roles, roles)
            failures.update(info['reasons'])
            pad = np.asarray(info['pads'][0])
            minimum_reserve = min(minimum_reserve,
                key_surface(key, pad[1], g.spec.minimum_hold_depth)-pad[2])
        pad_l, pad_r = np.asarray(lf['pads'][0]), np.asarray(rf['pads'][0])
        speed = float(max(1.875*abs(right-left)/h))
        acceleration = float(max(10/np.sqrt(3)*abs(right-left)/h**2))
        pairs.append(dict(target_depth=depth, amplitude=amplitude, times=times,
            coordinates=q.tolist(), velocities=v.tolist(), accelerations=a.tolist(),
            roles=roles, failures=dict(failures), sampled_reserve=float(minimum_reserve),
            endpoint_thumb_travel=float(np.linalg.norm(pad_r-pad_l)),
            peak_speed=speed, peak_acceleration=acceleration,
            screen_is_certificate=False))
    dump(args.out/'SCREEN.json', pairs)
    feasible = [c for c in pairs if not c['failures'] and c['sampled_reserve'] > 0
                and c['peak_speed'] <= g.spec.joint_speed
                and c['peak_acceleration'] <= g.spec.joint_acceleration]
    if not feasible:
        raise RuntimeError('no bounded finite-screen survivor; not a no-path proof')
    # Larger sampled motion first. Reserve is not a relaxed acceptance threshold.
    chosen = max(feasible, key=lambda c: (c['endpoint_thumb_travel'], c['sampled_reserve']))
    dump(args.out/'CANDIDATE.json', chosen)
    print('CHOSEN', {k:v for k,v in chosen.items() if k not in ('coordinates','velocities','accelerations')}, flush=True)
    result = certify_path(g, chosen['times'], roles, chosen['coordinates'],
                          chosen['velocities'], chosen['accelerations'])
    dump(args.out/'RESULT.json', result)
    paths = [args.seed/'CANDIDATE.json', args.bank/'PROTOCOL.json',
             Path(__file__), Path('blockout/rig/interval_path.py')]
    if args.refine:
        paths.append(args.refine/'CANDIDATE.json')
        dump(args.out/'REFINEMENT.json', dict(source=str(args.refine), span=args.span,
            meaning='new independently graded path, not old certificate reuse'))
    dump(args.out/'INPUTS.json', {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    print('PATH_GRADE', result['status'], result['evaluated_cells'],
          dict(Counter(c['status'] for s in result['segments'] for c in s['checks'])), flush=True)


if __name__ == '__main__':
    main()
