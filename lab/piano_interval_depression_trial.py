"""Measured opt-in all-digit unintended-depression classifier; NOT acceptance.

Run at repository root with HAND_SCALE=.7284 PYTHONPATH=. and mpmath 1.3.0.
Native replay independently evaluates power-basis trajectories and QA predicates.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import mpmath
import numpy as np

from blockout.rig.interval_depression import DepressionIntervals, permission_schedule
from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_context_preparation_audit import value
from lab.piano_interval_contact_trial import coefficients, digest
from lab.piano_pose_slack_trial import graph_from_protocol


def native_forbidden(g, pose, allowed):
    _, _, pads, _, _ = g._geometry(pose)
    return [(f, p) for f, pad in enumerate(pads) for p, key in g.keyboard.items()
            if p not in allowed[f] and pad_on_key(pad, key, g.keyboard)
            and pad[2] < key_surface(key, pad[1], .5)]


def native_permissions(proto, patch, t):
    records = {r['source_id']: r for r in proto['source_records']}
    lead, tail = (proto['spec'][name] for name in ('attack_lead', 'release_tail'))
    return [{records[sid]['pitch'] for sid, digit in patch['roles'] if digit == f and
             records[sid]['start']-lead <= t <= records[sid]['end']+tail} for f in range(5)]


def partition_check(result):
    cells = result['cells']
    assert cells and cells[0]['start'] == 0. and cells[-1]['end'] == 1.
    assert all(a['end'] == b['start'] for a, b in zip(cells, cells[1:]))
    assert all(c['start'] < c['end'] for c in cells)
    assert sum(result['partition_fraction'].values()) == 1.
    if result['status'] == 'certified':
        assert all(c['status'] == 'certified' for c in cells)


def run(roots, out, max_depth, max_cells):
    out.mkdir(parents=True, exist_ok=False)
    sources = {str(Path(m.__file__).resolve().relative_to(Path.cwd()))
               for name, m in list(sys.modules.items())
               if name.startswith(('blockout', 'lab.piano')) and getattr(m, '__file__', None)
               and Path(m.__file__).resolve().is_relative_to(Path.cwd())}
    sources.add(str(Path(__file__).resolve().relative_to(Path.cwd())))
    sources.update(str(root/name) for root in roots for name in ('PATCH.json', 'PROTOCOL.json'))
    sources.update(str(p) for pattern in ('blockout/rig/*.json', 'blockout/hand_model/*.json', 'blockout/human_ref.json')
                   for p in Path('.').glob(pattern))
    sources.add('requirements-interval-contact.txt')
    captured = {p: Path(p).read_bytes() for p in sorted(sources)}
    hashes = {p: hashlib.sha256(data).hexdigest() for p, data in captured.items()}
    (out/'source_snapshot').mkdir()
    for p, data in captured.items():
        (out/'source_snapshot'/hashes[p]).write_bytes(data)
    patches, controls, summaries = [], [], Counter()
    started = time.perf_counter()
    for root in roots:
        proto, patch = [json.loads((root/n).read_text()) for n in ('PROTOCOL.json', 'PATCH.json')]
        g = graph_from_protocol(proto)
        cl = DepressionIntervals(g.rig, g.rotation, g.keyboard)
        q, v, a, ts = [np.asarray(patch[k], float) for k in ('coordinates', 'velocities', 'accelerations', 'times')]
        assert q.shape == v.shape == a.shape == (len(ts), 3+len(g.rig.lo))
        assert len(ts) >= 2 and np.isfinite(ts).all() and np.all(np.diff(ts) > 0)
        assert all(np.isfinite(x).all() for x in (q, v, a))
        rows, replay_sites, replay_failures, witnesses = [], 0, [], []
        schedules = [permission_schedule(proto, patch, float(ts[i]), float(ts[i+1])) for i in range(len(ts)-1)]
        for i, h in enumerate(np.diff(ts)):
            bc = cl.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(h))
            c = coefficients(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            schedule = schedules[i]
            replay_u = set(np.linspace(0., 1., 257))
            for interval in schedule['cells']:
                lo, hi = interval['start'], interval['end']
                sub = cl.restrict_time(bc, float(ts[i]), float(ts[i+1]), lo, hi)
                for f in range(5):
                    result = cl.classify(sub, f, interval['allowed'][f], max_depth=max_depth, max_cells=max_cells)
                    partition_check(result)
                    probe = cl.classify(sub, f, interval['allowed'][f], max_depth=0, max_cells=1)
                    result.update(segment=i, time_start=lo, time_end=hi, depth_zero_status=probe['status'])
                    summaries[result['status']] += 1
                    for cell in result['cells']:
                        if cell['status'] == 'witnessed_violation':
                            t = lo+(hi-lo)*cell['witness_fraction']
                            u = (t-ts[i])/h
                            actual = native_forbidden(g, value(c, u), native_permissions(proto, patch, t))
                            assert any((f, p) in actual for p in cell['pitches']), 'native witness mismatch'
                            witnesses.append(dict(segment=i, time=t, finger=f, pitches=cell['pitches'], native=actual))
                            replay_u.add(float(u))
                    rows.append(result)
                    print(root.name, i, f, lo, hi, result['status'], result['evaluated_cells'], flush=True)
            # Check true event permissions and power-basis native replay, including
            # event times and their representable neighbors (not a continuum proof).
            for boundary in schedule['boundaries']:
                for t in (np.nextafter(boundary['time'], -np.inf), boundary['time'], np.nextafter(boundary['time'], np.inf)):
                    if ts[i] <= t <= ts[i+1]:
                        replay_u.add(float((t-ts[i])/h))
            for u in sorted(replay_u):
                t = ts[i] if u == 0 else ts[i+1] if u == 1 else ts[i]+u*h
                bad = native_forbidden(g, value(c, u), native_permissions(proto, patch, t))
                replay_sites += 1
                if bad:
                    replay_failures.append(dict(segment=i, fraction=u, time=t, violations=bad))
            # Permission-removal control: same real motion, forbid held duty key.
            # This is a POLICY diagnostic only, not a changed performance patch.
            if i == 0:
                mid = (ts[i]+ts[i+1])/2
                allowed = native_permissions(proto, patch, mid)
                f = next(f for f in range(5) if allowed[f])
                pose = value(c, .5)
                constant = cl.bernstein(pose, np.zeros_like(pose), np.zeros_like(pose),
                                        pose, np.zeros_like(pose), np.zeros_like(pose), 1.)
                result = cl.classify(constant, f, (), max_depth=2, max_cells=7)
                assert result['status'] == 'witnessed_violation'
                native = native_forbidden(g, pose, [set() for _ in range(5)])
                assert any((f, p) in native for cell in result['cells'] for p in cell.get('pitches', []))
                controls.append(dict(root=str(root), kind='remove_permission_constant_diagnostic',
                    coordinate=pose.tolist(), finger=f, result=result, native_violations=native))
        if all(r['status'] == 'certified' for r in rows):
            assert not replay_failures
        patches.append(dict(root=str(root), schedules=schedules, grades=rows,
            native_replay_poses=replay_sites, native_digit_key_sites=replay_sites*5*len(g.keyboard),
            native_failures=replay_failures, independently_reproduced_witnesses=witnesses))
    assert all(digest(p) == h for p, h in hashes.items())
    report = dict(schema='piano-interval-depression-research/v1', status='reported',
        scope='native QA pad unintended half-key depression; not production actuation, full skin, force, audio or musical acceptance',
        arithmetic='30-digit outward mpmath; exact-real model of frozen binary64 constants/endpoints/durations',
        time_model='exact-real affine saved times; native window bounds are frozen binary64 start-lead/end+tail',
        summary=dict(summaries), patches=patches, negative_controls=controls,
        source_hashes=hashes, input_hashes_unchanged=True,
        environment={k: os.environ.get(k) for k in ('HAND_SCALE','RIG_CAL_PARTS','RIG_NO_FURELISE','RIG_COMFORT','HAND_MODEL')},
        mpmath_version=mpmath.__version__, max_depth=max_depth, max_cells=max_cells,
        production_motion_changed=False, performance_accepted=False, elapsed=time.perf_counter()-started)
    (out/'RESULT.json').write_text(json.dumps(report, indent=2)+'\n')
    print('RESULT', json.dumps({k:report[k] for k in ('summary','elapsed','performance_accepted')}), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--roots', nargs='+', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--max-depth', type=int, default=18)
    p.add_argument('--max-cells', type=int, default=8191)
    args = p.parse_args()
    run(args.roots, args.out, args.max_depth, args.max_cells)
