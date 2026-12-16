"""Independent saved-evidence inventory/replay; NOT host or performance acceptance."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from lab.piano_pose_slack_trial import graph_from_protocol


def audit(result_path, out):
    out.mkdir(parents=True, exist_ok=False)
    raw = result_path.read_bytes()
    result = json.loads(raw)
    checks = 0
    def require(condition):
        nonlocal checks
        if not condition:
            raise AssertionError(f'local evidence assertion {checks+1}')
        checks += 1
    sha = lambda b: hashlib.sha256(b).hexdigest()
    require(result['performance_accepted'] is False)
    require(result['production_motion_changed'] is False)
    require(result['summary'] == {'certified': 40})
    require(result['mpmath_version'] == '1.3.0')
    for path, digest in result['source_hashes'].items():
        require(sha(Path(path).read_bytes()) == digest)
        require(sha((result_path.parent/'source_snapshot'/digest).read_bytes()) == digest)
    tally, poses, pair_sites, events = Counter(), 0, 0, []
    for saved in result['patches']:
        root = Path(saved['root'])
        patch = json.loads((root/'PATCH.json').read_text())
        proto = json.loads((root/'PROTOCOL.json').read_text())
        q, v, a, ts = [np.asarray(patch[k], float) for k in ('coordinates','velocities','accelerations','times')]
        g = graph_from_protocol(proto)
        records = {r['source_id']: r for r in proto['source_records']}
        role_pairs = tuple(map(tuple, patch['roles']))
        source_edges = sorted({float(t) for sid, _ in role_pairs for t in
            (records[sid]['start']-proto['spec']['attack_lead'], records[sid]['end']+proto['spec']['release_tail'])})
        require(not saved['native_failures'])
        require(len(saved['grades']) == 20)
        expected = set()
        for i, schedule in enumerate(saved['schedules']):
            splits = [ts[i]]+[t for t in source_edges if ts[i] < t < ts[i+1]]+[ts[i+1]]
            require([z['start'] for z in schedule['cells']]+[schedule['cells'][-1]['end']] == splits)
            require([z['time'] for z in schedule['boundaries']] == splits)
            def permitted(t):
                return [sorted({records[sid]['pitch'] for sid, digit in role_pairs if digit == f and
                    records[sid]['start']-proto['spec']['attack_lead'] <= t <= records[sid]['end']+proto['spec']['release_tail']})
                    for f in range(5)]
            for interval in schedule['cells']:
                lo, hi = interval['start'], interval['end']
                require(interval['allowed'] == permitted((lo+hi)/2))
                for t in (lo,hi):
                    require(all(set(x) <= set(y) for x,y in zip(interval['allowed'], permitted(t))))
                expected.update((i,lo,hi,f) for f in range(5))
            h = ts[i+1]-ts[i]
            # Independent power basis: fit remaining cubic/quartic/quintic terms
            # from endpoint constraints. Do not use trial coefficients/value helpers.
            p = np.zeros((6,q.shape[1]))
            p[:3] = [q[i], h*v[i], .5*h*h*a[i]]
            p[3:] = np.linalg.solve(np.array([[1.,1.,1.],[3.,4.,5.],[6.,12.,20.]]),
                np.array([q[i+1]-p[:3].sum(axis=0), h*v[i+1]-p[1]-2*p[2], h*h*a[i+1]-2*p[2]]))
            times = set(np.linspace(ts[i], ts[i+1], 513))
            for t in splits:
                times.update(float(z) for z in (np.nextafter(t,-np.inf),t,np.nextafter(t,np.inf)) if ts[i] <= z <= ts[i+1])
            for t in sorted(times):
                u = (t-ts[i])/h
                pose = p[-1].copy()
                for row in p[-2::-1]:
                    pose = pose*u+row
                # NativeMatrix's emitter, NOT the trial's native_forbidden helper.
                reasons = g.geometry_reasons(float(t), tuple(pose), role_pairs)
                require('unintended key depression' not in reasons)
                poses += 1
                pair_sites += 5*len(g.keyboard)
            events.append(dict(root=str(root), segment=i, permission_edges=splits))
        observed = set()
        for grade in saved['grades']:
            identity = (grade['segment'],grade['time_start'],grade['time_end'],grade['finger'])
            require(identity not in observed)
            observed.add(identity)
            cells = grade['cells']
            require(cells[0]['start'] == 0. and cells[-1]['end'] == 1.)
            require(all(x['end'] == y['start'] for x,y in zip(cells,cells[1:])))
            require(all(c['start'] < c['end'] and c['status'] == 'certified' for c in cells))
            require(grade['status'] == 'certified')
            require(grade['partition_fraction'] == {'certified':1.,'witnessed_violation':0,'unresolved':0})
            tally[grade['status']] += 1
        require(observed == expected)
    for control in result['negative_controls']:
        proto = json.loads((Path(control['root'])/'PROTOCOL.json').read_text())
        g = graph_from_protocol(proto)
        reasons = g.geometry_reasons(1.6, tuple(control['coordinate']), ())
        require('unintended key depression' in reasons)
        require(control['result']['status'] == 'witnessed_violation')
        require(bool(control['native_violations']))
    require(tally == result['summary'])
    report = dict(schema='piano-depression-local-evidence/v1', status='reported',
        result=str(result_path), result_sha256=sha(raw), assertions_satisfied=checks,
        independent_native_poses=poses, independent_digit_key_sites=pair_sites,
        unintended_failures=0, summary=dict(tally), events=events,
        sources_hash_checked=len(result['source_hashes']), local_inventory_only=True,
        interval_soundness_proved_by_tests=False, performance_accepted=False, host_checkpoint=False)
    (out/'AUDIT.json').write_text(json.dumps(report,indent=2)+'\n')
    (out/'audit_source.py').write_bytes(Path(__file__).read_bytes())
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    audit(args.result,args.out)
