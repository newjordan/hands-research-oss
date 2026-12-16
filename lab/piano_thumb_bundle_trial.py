"""Measure a new fixed-wrist, genuinely thumb-moving held-contact quintic.

Restoration is a proposal, not splice repair. No source clock or role edits.
Finite native screening selects a proposal; the bundle is the all-time grade.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from blockout.rig.interval_bundle import certify_quintic
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_feasibility_trial import facts, dump


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--restoration', type=Path, required=True)
    ap.add_argument('--bank', type=Path, default=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid'))
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    result = json.loads((args.restoration/'RESULT.json').read_text())
    proto = json.loads((args.bank/'PROTOCOL.json').read_text())
    g = graph_from_protocol(proto)
    # Source15 is the longest original measured held-thumb primitive among the
    # valid restored seeds. Keep its exact segment3->4 original timestamps.
    seed = next(a for a in result['attempts'] if a['layer'] == 3 and not a['grade']['reasons'])
    start, end = proto['times'][3:5]
    assert start == seed['time']
    roles = tuple(map(tuple, seed['assignments']))
    q0 = np.array(seed['q'])
    h = end-start
    candidates = []
    pad0 = np.array(facts(g, q0, start, roles, roles)['pads'][0])
    for j in range(3+g.rig.sl[0], 3+g.rig.sl[1]):
        for size in (-.002, -.001, -.0005, -.0002, -.0001, -.00002, .00002, .0001, .0002, .0005, .001, .002):
            q1 = q0.copy()
            q1[j] += size
            if np.any(q1 < g.limits.lower) or np.any(q1 > g.limits.upper):
                continue
            failures = Counter()
            for u in np.linspace(0, 1, 33):
                q = q0+(q1-q0)*(10*u**3-15*u**4+6*u**5)
                failures.update(facts(g, q, start+h*u, roles, roles)['reasons'])
            pad1 = np.array(facts(g, q1, end, roles, roles)['pads'][0])
            candidates.append(dict(coordinate=j, displacement=size,
                thumb_pad_displacement=float(np.linalg.norm(pad1-pad0)),
                failures=dict(failures), q1=q1.tolist()))
    clear = [c for c in candidates if not c['failures']]
    if not clear:
        args.out.mkdir(parents=True, exist_ok=False)
        dump(args.out/'SCREEN_FAILED.json', candidates)
        raise RuntimeError('no finite-screen moving proposal; not a no-path proof')
    chosen = max(clear, key=lambda c: c['thumb_pad_displacement'])
    args.out.mkdir(parents=True, exist_ok=False)
    dump(args.out/'CANDIDATE.json', dict(start=start, end=end, duration=h,
        q0=q0.tolist(), q1=chosen['q1'], v0=np.zeros(len(q0)).tolist(),
        v1=np.zeros(len(q0)).tolist(), a0=np.zeros(len(q0)).tolist(),
        a1=np.zeros(len(q0)).tolist(), roles=roles, chosen=chosen,
        screen=candidates, screen_is_certificate=False,
        original_layer=seed['layer'], original_state=seed['state'],
        restored_start_changed=True, exterior_splice_certified=False))
    print('CHOSEN', chosen, flush=True)
    grade = certify_quintic(g, start, end, roles, q0, chosen['q1'])
    dump(args.out/'RESULT.json', grade)
    files = [args.bank/'PROTOCOL.json', args.bank/'candidates.json',
             args.restoration/'RESULT.json', Path(__file__),
             Path('blockout/rig/interval_bundle.py')]
    dump(args.out/'INPUTS.json', {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    print('BUNDLE', grade['status'], dict(Counter(c['status'] for c in grade['checks'])),
          grade['evaluated_cells'], flush=True)


if __name__ == '__main__':
    main()
