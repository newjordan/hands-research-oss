"""Independent exact receipt replay, no import/call of stop classifier or trial."""
import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

from lab.piano_pose_slack_trial import graph_from_protocol


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(saved, expected):
    assert F(saved['exact']) == expected
    assert F(saved['outward'][0]) <= expected <= F(saved['outward'][1])


def audit(bundle):
    sources = json.loads((bundle/'SOURCES.json').read_text())
    for path, h in sources.items():
        assert sha(Path(path)) == sha(bundle/'sources'/h) == h, path
    s = json.loads((bundle/'SUMMARY.json').read_text())
    rows = json.loads((bundle/'ROWS.json').read_text())
    assert len(rows) == s['rows'] and len(sources) == s['source_hashes']
    protocol = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g = graph_from_protocol(json.loads(protocol.read_text()))
    count, expected_keys, actual_keys = 0, set(), set()
    for case in s['cases']:
        root_bundle, sid = case['case'].rsplit('/', 1)
        sid = int(sid)
        p = Path('artifacts/realism')/root_bundle
        c = json.loads((p/'CANDIDATE.json').read_text())
        e = json.loads((p/f'REST_{sid}.json').read_text())
        finger = e['finger']
        ts = list(map(F, c['times']))
        v = [list(map(F, row)) for row in c['velocities']]
        event = list(map(F, e['bracket']))
        local = next(i for i in range(len(ts)-1) if ts[i] < event[0] < event[1] < ts[i+1])
        assert local == case['local_segment']
        modes = dict(whole_hand=list(range(len(v[0]))),
                     contact_finger=list(range(3+g.rig.sl[finger], 3+g.rig.sl[finger+1])))
        subset = [r for r in rows if r['case'] == case['case']]
        for mode, ids in modes.items():
            for policy in ('fixed_event', 'event_anywhere_in_support'):
                for left in range(local+1):
                    for right in range(local+1, len(ts)):
                        expected_keys.add((case['case'], mode, policy, left, right))
        for row in subset:
            key = (case['case'], row['mode'], row['policy'], row['left_knot'], row['right_knot'])
            assert key not in actual_keys
            actual_keys.add(key)
            ids, i, j = modes[row['mode']], row['left_knot'], row['right_knot']
            result = row['result']
            assert result['coordinates'] == ids
            bounds = event if row['policy'] == 'fixed_event' else [ts[i], ts[j]]
            lower, upper = [], []
            assert len(result['endpoint_constraints']) == len(ids)
            for k, detail in zip(ids, result['endpoint_constraints']):
                A = F(g.limits.acceleration[k])
                l, u = ts[i]+abs(v[i][k])/A, ts[j]-abs(v[j][k])/A
                lower.append(l); upper.append(u)
                assert detail['coordinate'] == k
                for field, value in [('left_velocity', v[i][k]), ('right_velocity', v[j][k]),
                    ('acceleration', A), ('earliest', l), ('latest', u)]:
                    check(detail[field], value)
            earliest, latest = max(lower), min(upper)
            l, u = max(earliest, bounds[0]), min(latest, bounds[1])
            for field, value in [('earliest_stop', earliest), ('latest_stop', latest),
                ('constrained_lower', l), ('constrained_upper', u), ('necessary_slack_s', u-l)]:
                check(result[field], value)
            for saved, value in zip(result['support'], (ts[i], ts[j])):
                check(saved, value)
            for saved, value in zip(result['event_bracket'], bounds):
                check(saved, value)
            excluded = l > u
            assert result['status'] == ('certified_infeasible' if excluded else 'unresolved')
            assert result['all_declared_stops_excluded'] == excluded
            assert result['left_limiter'] == ids[lower.index(earliest)]
            assert result['right_limiter'] == ids[upper.index(latest)]
            assert not any(result[field] for field in ('feasible_motion_certified', 'geometry_certified',
                'duty_certified', 'native_roundoff_certified', 'performance_accepted'))
            count += excluded
        for group in case['groups']:
            selected = [r for r in subset if r['mode'] == group['mode'] and r['policy'] == group['policy']]
            assert group['examined'] == len(selected)
            assert group['excluded'] == sum(r['result']['status'] == 'certified_infeasible' for r in selected)
            assert group['unresolved_supports'] == [[r['left_knot'], r['right_knot']] for r in selected if r['result']['status'] == 'unresolved']
        local_rows = [r for r in subset if r['left_knot'] == local and r['right_knot'] == local+1]
        for summary, row in zip(case['local'], local_rows):
            assert (summary['mode'], summary['policy'], summary['status']) == (row['mode'], row['policy'], row['result']['status'])
            assert summary['slack_s'] == row['result']['necessary_slack_s']
    assert actual_keys == expected_keys and len(actual_keys) == len(rows)
    assert count == s['excluded'] and len(rows)-count == s['unresolved']
    assert not s['new_motion_synthesized'] and not s['performance_accepted']
    result = dict(schema='contact-stop-independent-exact-audit/v1', status='reported',
        source_bindings_checked=len(sources), rows_checked=len(rows), excluded=count,
        unresolved=len(rows)-count, missing_or_duplicate_rows=0, exact_arithmetic_mismatches=0,
        original_root_proofs_rerun=False, physical_note_on_certified=False,
        native_roundoff_certified=False, performance_accepted=False)
    with (bundle/'AUDIT.json').open('x') as f:
        json.dump(result, f, indent=2, allow_nan=False); f.write('\n')
    print(json.dumps(result))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--bundle', type=Path, required=True)
    audit(p.parse_args().bundle)
