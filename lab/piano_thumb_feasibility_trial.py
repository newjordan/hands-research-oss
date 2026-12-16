"""Opt-in feasibility restoration for saved thumb-held native candidates.

Never edits source times, assignments, limits, model files or production defaults.
The residual is a proposal mechanism; admission uses unweighted native gates.
Run from rig_realism with the blockout requirements and mpmath installed.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from scipy.optimize import least_squares

from blockout import piano
from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_interval_thumb_trial import native_margin


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False)+'\n')


def facts(g, q, t, assignments, roles):
    rr, rp, pads, samples, clearance = g._geometry(q)
    allowed = {}
    for sid, f in roles:
        d = g.by_id[sid]
        if d.start-g.spec.attack_lead <= t <= d.end+g.spec.release_tail:
            allowed.setdefault(f, set()).add(d.pitch)
    depths, keys = {}, [None]*5
    for f, pad in enumerate(pads):
        owned = [p for p in allowed.get(f, ()) if pad_on_key(pad, g.keyboard[p], g.keyboard)]
        if owned:
            p = min(owned, key=lambda p: abs(pad[0]-g.keyboard[p]['x']))
            k = g.keyboard[p]
            travel = k['top']-key_surface(k, pad[1], 1.)
            depths[p] = max(depths.get(p, 0.), float(np.clip((k['top']-pad[2])/max(travel, 1e-9), 0, 1)))
            keys[f] = p
    env = np.asarray(piano._key_env(depths, [p is not None for p in keys],
                                   rig=g.rig, pressing_keys=keys)(samples, rr, rp))
    reasons = list(g.geometry_reasons(t, q, assignments, roles))
    face = native_margin(g, q)
    if face < 0:
        reasons.append('thumb facing')
    lower, upper = np.asarray(g.limits.lower), np.asarray(g.limits.upper)
    if np.any(q < lower) or np.any(q > upper):
        reasons.append('joint or wrist position')
    return dict(reasons=reasons, maximum_environment_residual=float(max(env)),
                minimum_self_clearance=float(min(clearance)), thumb_margin=face,
                pads=pads.tolist())


def restore(g, q0, t, assignments, roles, max_nfev):
    # Explicit native source roles; do not permit the optimizer to choose fingers.
    near_black = any(piano.is_black(g.by_id[sid].pitch) for sid, _ in assignments)
    targets = []
    for sid, f in assignments:
        d = g.by_id[sid]
        key = g.keyboard[d.pitch]
        lo, hi = piano.hitpad(d.pitch, f, near_black)
        y = (lo+hi)/2
        targets.append((f, np.array([key['x'], y, key_surface(key, y, .9)])))
    calls = 0
    def residual(q):
        nonlocal calls
        calls += 1
        rr, rp, pads, samples, clearances = g._geometry(q)
        # A fixed requested-depth envelope is a proposal heuristic, not a
        # conservative enclosure. Final geometry recomputes actual key depth.
        depths = {g.by_id[sid].pitch: .9 for sid, _ in assignments}
        keys = [None]*5
        for sid, f in assignments:
            keys[f] = g.by_id[sid].pitch
        env = np.asarray(piano._key_env(depths, [p is not None for p in keys],
                                       rig=g.rig, pressing_keys=keys)(samples, rr, rp))
        return np.r_[np.concatenate([(pads[f]-p)/.001 for f, p in targets]),
                     np.maximum(env-.00035, 0)/.0005,
                     np.maximum(-.00035-clearances, 0)/.0005,
                     max(.08-native_margin(g, q), 0)*10,
                     .001*(q-q0)]
    lo, hi = np.array(g.limits.lower), np.array(g.limits.upper)
    start = np.clip(q0, lo+1e-12, hi-1e-12)
    result = least_squares(residual, start, bounds=(lo, hi), max_nfev=max_nfev,
                           ftol=1e-10, xtol=1e-10, gtol=1e-10)
    return result.x, dict(nfev=result.nfev, residual_calls=calls,
                          solver_status=int(result.status), cost=float(result.cost))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bank', type=Path, default=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid'))
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--seeds', type=int, default=4)
    p.add_argument('--max-nfev', type=int, default=250)
    args = p.parse_args()
    if not 1 <= args.seeds <= 32 or not 1 <= args.max_nfev <= 2000:
        p.error('finite seed and least-squares budgets required')
    args.out.mkdir(parents=True, exist_ok=False)
    proto = json.loads((args.bank/'PROTOCOL.json').read_text())
    bank = {'layers': json.loads((args.bank/'candidates.json').read_text())}
    g = graph_from_protocol(proto)
    inventory, candidates = [], []
    for i, layer in enumerate(bank['layers']):
        for j, state in enumerate(layer['states']):
            assignments = tuple(map(tuple, state['assignments']))
            if not any(f == 0 and g.by_id[sid].start <= layer['time'] < g.by_id[sid].end
                       for sid, f in assignments):
                continue
            roles = assignments
            info = facts(g, np.array(state['q']), layer['time'], assignments, roles)
            inventory.append(dict(layer=i, state=j, **info))
            if not info['thumb_margin'] < 0:
                candidates.append((info['maximum_environment_residual'], i, j))
    # Unique pose seeds, retaining each seed's exact original timestamp/roles.
    seen, attempts = set(), []
    for _, i, j in sorted(candidates):
        layer, state = bank['layers'][i], bank['layers'][i]['states'][j]
        key = tuple(state['q'])
        if key in seen:
            continue
        seen.add(key)
        roles = tuple(map(tuple, state['assignments']))
        q, solve = restore(g, np.array(state['q']), layer['time'], roles, roles, args.max_nfev)
        attempt = dict(layer=i, state=j, time=layer['time'], assignments=roles,
                       source_q=state['q'], q=q.tolist(), solver=solve,
                       grade=facts(g, q, layer['time'], roles, roles))
        attempts.append(attempt)
        dump(args.out/'ATTEMPTS.json', attempts)
        print('ATTEMPT', i, j, solve, attempt['grade'], flush=True)
        if len(attempts) >= args.seeds:
            break
    inputs = [args.bank/'PROTOCOL.json', args.bank/'candidates.json', Path(__file__)]
    dump(args.out/'RESULT.json', dict(schema='thumb-feasibility-restoration/v1',
        inventory=inventory, attempts=attempts,
        summary=dict(saved_thumb_states=len(inventory),
            saved_native_valid=sum(not a['reasons'] for a in inventory),
            restored_native_valid=sum(not a['grade']['reasons'] for a in attempts),
            saved_reason_counts=dict(Counter(r for a in inventory for r in a['reasons']))),
        input_hashes={str(a): hashlib.sha256(a.read_bytes()).hexdigest() for a in inputs},
        continuous_geometry_certified=False, performance_accepted=False))
    print('RESULT', args.out/'RESULT.json', flush=True)


if __name__ == '__main__':
    main()
