"""Refine only saved unresolved pairs; deterministic native negative control.

No saved coordinates, policy or earlier evidence is changed. Negative-control
coordinates are diagnostic copies, never exported as performance patches.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.interval_self import SelfIntervals
from lab.piano_context_preparation_audit import value
from lab.piano_interval_contact_trial import coefficients, digest
from lab.piano_interval_self_trial import native_clearances, partition


def run(evidence, out, max_depth, max_cells):
    original = json.loads((evidence/'RESULT.json').read_text())
    assert all(digest(p) == h for p, h in original['input_hashes'].items())
    out.mkdir(parents=True, exist_ok=False)
    sources = dict(original['input_hashes'])
    sources[__file__] = digest(__file__)
    refinements, controls_found = [], []
    started = time.perf_counter()
    for patch_result in original['patches']:
        root = Path(patch_result['root'])
        proto, patch = (json.loads((root/n).read_text()) for n in ('PROTOCOL.json', 'PATCH.json'))
        assert os.environ.get('HAND_SCALE') == proto['hand_scale']
        rig = HandRig(proto['side'])
        frame = piano.hand_frame_from_plan(1 if proto['side'] == 'R' else -1, 0., 0., 0.)
        rotation, _ = rig.root_from_hand_frame(frame, np.zeros(3))
        ci = SelfIntervals(rig, rotation, {})
        q, v, a, ts = [np.asarray(patch[k], float) for k in ('coordinates', 'velocities', 'accelerations', 'times')]
        minimum = proto['spec']['minimum_self_clearance']
        for seg in patch_result['segments']:
            i = seg['segment']
            h = ts[i+1]-ts[i]
            coeff = coefficients(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            controls = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            for old in seg['grades']:
                if old['status'] != 'unresolved':
                    continue
                j = old['pair_index']
                t0 = time.perf_counter()
                new = ci.classify(controls, j, minimum, max_depth=max_depth, max_cells=max_cells)
                partition(new)
                witnesses = []
                for cell in new['cells']:
                    if cell['status'] == 'witnessed_violation':
                        u = cell['witness_fraction']
                        native = float(native_clearances(rig, rotation, value(coeff, u))[j])
                        assert native < minimum
                        witnesses.append(dict(fraction=u, native_clearance=native))
                new.update(root=str(root), segment=i, pair_index=j, bones=old['bones'],
                           previous_status=old['status'], independently_replayed_witnesses=witnesses,
                           elapsed=time.perf_counter()-t0)
                refinements.append(new)
                (out/f'refinement_{len(refinements)}.json').write_text(json.dumps(new, indent=2)+'\n')
                print(root.name, i, j, new['status'], new['evaluated_cells'], new['partition_fraction'], flush=True)

        # Deterministic bounded diagnostic: inspect only the midpoint of the last
        # segment; change exactly one joint coordinate on a COPY within rig limits.
        i = len(ts)-2
        h = ts[i+1]-ts[i]
        base = value(coefficients(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h), .5)
        tested, selected = 0, None
        for joint in range(len(rig.lo)):
            for offset in (-.1, -.05, .05, .1):
                coord = base.copy()
                coord[3+joint] += offset
                if not rig.lo[joint] <= coord[3+joint] <= rig.hi[joint]:
                    continue
                tested += 1
                clearances = native_clearances(rig, rotation, coord)
                j = int(np.argmin(clearances))
                if clearances[j] < minimum-1e-5:
                    selected = coord, joint, offset, j, float(clearances[j])
                    break
            if selected is not None:
                break
        assert selected is not None, 'bounded negative-control scan found no native failure'
        coord, joint, offset, j, native = selected
        constant = [[ci.s(z)]*6 for z in coord]
        grade = ci.classify(constant, j, minimum, max_depth=0, max_cells=1)
        partition(grade)
        assert grade['status'] == 'witnessed_violation', 'native failure was not interval confirmed'
        enclosed = ci.pair_clearance([ci.s(z) for z in coord], rig._skin_pairs[j])
        # Binary64 native vs exact-real interval differences are disclosed, not
        # asserted to be contained in an arbitrarily exact point interval.
        row = dict(root=str(root), case='single-joint diagnostic copy, constant over [0,1]',
                   base_site=dict(segment=i, fraction=.5, time=float(ts[i]+.5*h)),
                   base_coordinates=base.tolist(), diagnostic_coordinates=coord.tolist(),
                   joint_index=joint, offset_radians=offset, tested_candidates=tested,
                   pair_index=j, bones=patch_result['pair_ids'][j],
                   native_clearance=native, minimum_clearance=minimum,
                   exact_real_point_clearance=[float(enclosed.a), float(enclosed.b)],
                   grade=grade, saved_motion_changed=False)
        controls_found.append(row)
        print('negative', root.name, joint, offset, j, native, grade['status'], flush=True)
    assert all(digest(p) == h for p, h in sources.items())
    snapshots = out/'sources'
    snapshots.mkdir()
    for p, h in sources.items():
        dst = snapshots/h
        if not dst.exists():
            dst.write_bytes(Path(p).read_bytes())
        assert digest(dst) == h
    counts = []
    for p in original['patches']:
        statuses = {(s['segment'], g['pair_index']): g['status'] for s in p['segments'] for g in s['grades']}
        for row in refinements:
            if row['root'] == p['root']:
                statuses[row['segment'], row['pair_index']] = row['status']
        counts.append(dict(root=p['root'], total_pair_segments=len(statuses), status_counts=dict(Counter(statuses.values()))))
    result = dict(schema='piano-interval-self-followup/v1', status='reported',
        original_evidence=str(evidence/'RESULT.json'), original_sha256=digest(evidence/'RESULT.json'),
        max_depth=max_depth, max_cells=max_cells, refinements=refinements,
        negative_controls=controls_found, combined_counts=counts,
        input_hashes=sources, input_hashes_unchanged=True,
        production_motion_changed=False, performance_accepted=False,
        elapsed=time.perf_counter()-started)
    (out/'RESULT.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(counts, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--max-depth', type=int, default=32)
    parser.add_argument('--max-cells', type=int, default=16383)
    args = parser.parse_args()
    run(args.evidence, args.out, args.max_depth, args.max_cells)
