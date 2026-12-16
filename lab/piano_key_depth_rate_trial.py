"""Measure actual interior key-depth speed on unchanged saved attack strokes.

Interval receipts certify; native finite differences diagnose. An outer .2--.8
window comes from the separately retained iteration-31 event certificates.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from blockout.contact import key_depth, on_key
from blockout.rig.interval_key_depth_rate import KeyDepthRateIntervals, depth_rate_stroke
from lab.piano_key_threshold_trial import put
from lab.piano_key_transversality_trial import partition, sha
from lab.piano_moving_arrival_audit_v3 import bezier, casteljau
from lab.piano_pose_slack_trial import graph_from_protocol


def measure(bundle, out):
    summary = json.loads((bundle/'SUMMARY.json').read_text())
    candidate = Path(summary['candidate'])
    assert sha(candidate) == summary['candidate_sha256']
    c = json.loads(candidate.read_text())
    protocol = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    assert sha(protocol) == summary['protocol_sha256']
    g = graph_from_protocol(json.loads(protocol.read_text()))
    ci = KeyDepthRateIntervals(g.rig, g.rotation, g.keyboard)
    ts = np.asarray(c['times'], float)
    q, v, a = [np.asarray(c[k], float) for k in ('coordinates', 'velocities', 'accelerations')]
    nets = [bezier(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(h))[0]
            for i, h in enumerate(np.diff(ts))]
    out.mkdir(parents=True, exist_ok=False)
    # Content-addressed current implementation and explicit parent receipts. Never
    # modify earlier bundles. The parent sources describe the previous theorem;
    # current sources describe this one and are separately archived.
    source_paths = [p for root in ('blockout', 'lab') for p in Path(root).rglob('*.py')]
    source_paths += [protocol, candidate, Path('blockout/hand_model/skeleton.json'),
                     bundle/'SUMMARY.json', bundle/'SOURCES.json']
    source_paths += sorted(bundle.glob('EVENT_*.json'))
    sources = {str(p): sha(p) for p in source_paths}
    put(out/'SOURCES.json', sources)
    (out/'sources').mkdir()
    for path, digest in sources.items():
        blob = out/'sources'/digest
        if not blob.exists():
            blob.write_bytes(Path(path).read_bytes())
    put(out/'CANDIDATE.json', c)
    rows, control_seed = [], None
    for source, finger in c['roles']:
        events = [e for e in summary['events'] if e['source'] == source]
        assert len(events) == 3
        for e in events:
            prior = json.loads((bundle/f"EVENT_{source}_{e['threshold']}.json").read_text())
            assert prior['status'] == 'certified' and prior['root_uniqueness_certified']
            assert prior['source'] == source and prior['finger'] == finger
            assert prior['threshold'] == e['threshold'] and prior['bracket'] == e['bracket']
            for part in prior['confinement']['parts']+prior['rate_parts']:
                partition(part)
        lo = next(e for e in events if e['threshold'] == .2)['bracket'][0]
        hi = next(e for e in events if e['threshold'] == .8)['bracket'][1]
        result = depth_rate_stroke(g, c, source, finger, [lo, hi])
        expected = [(i, max(float(ts[i]), lo), min(float(ts[i+1]), hi))
                    for i in range(len(ts)-1) if max(float(ts[i]), lo) < min(float(ts[i+1]), hi)]
        assert [(p['segment'], p['start'], p['end']) for p in result['parts']] == expected
        assert expected and expected[0][1] == lo and expected[-1][2] == hi
        assert all(p[2] == r[1] for p, r in zip(expected, expected[1:]))
        sites, failures = [], []
        for part in result['parts']:
            partition(part)
            i, left, right = part['segment'], part['start'], part['end']
            if control_seed is None:
                control_seed = source, finger, result['pitch'], i, left, right
            for leaf in part['cells']:
                if leaf['status'] != 'certified':
                    continue
                fraction = (leaf['start']+leaf['end'])/2
                t = left+(right-left)*fraction
                dt = min(1e-7, (right-left)*(leaf['end']-leaf['start'])/8)
                assert ts[i] < t-dt < t+dt < ts[i+1]
                def native(tt):
                    pad = g._geometry(casteljau(nets[i], (tt-ts[i])/(ts[i+1]-ts[i])))[2][finger]
                    key = g.keyboard[result['pitch']]
                    lever = (key['y0']+key['l']-pad[1])/key['l']
                    return (key_depth(result['pitch'], pad, g.keyboard, .010),
                            on_key(result['pitch'], pad, g.keyboard), float(pad[2]), float(lever))
                before, after, middle = native(t-dt), native(t+dt), native(t)
                native_rate = (after[0]-before[0])/(2*dt)
                native_vertical = -(after[2]-before[2])/(2*dt*.010*middle[3])
                native_correction = -middle[0]*(after[3]-before[3])/(2*dt*middle[3])
                checks = dict(depth=leaf['normalized_depth'][0] <= middle[0] <= leaf['normalized_depth'][1],
                    rate=leaf['depth_rate_per_s'][0] <= native_rate <= leaf['depth_rate_per_s'][1],
                    vertical=leaf['vertical_only_rate_per_s'][0] <= native_vertical <= leaf['vertical_only_rate_per_s'][1],
                    correction=leaf['lever_correction_per_s'][0] <= native_correction <= leaf['lever_correction_per_s'][1],
                    engagement=all(row[1] for row in (before, middle, after)))
                ok = bool(all(checks.values()))
                site = dict(segment=i, fraction=fraction, time=t, difference_step_s=dt,
                    native_depth=middle[0], native_rate_per_s=native_rate,
                    native_vertical_per_s=native_vertical, native_lever_correction_per_s=native_correction,
                    checks={k: bool(v) for k, v in checks.items()}, contained=ok)
                sites.append(site)
                if not ok:
                    failures.append(site)
        result['diagnostic_sites'] = sites
        result['diagnostic_failures'] = failures
        leaves = [leaf for p in result['parts'] for leaf in p['cells'] if leaf['status'] == 'certified']
        result['lever_correction_per_s'] = ([min(l['lever_correction_per_s'][0] for l in leaves),
                                            max(l['lever_correction_per_s'][1] for l in leaves)]
                                           if result['status'] == 'certified' else None)
        put(out/f'DEPTH_STROKE_{source}.json', result)
        assert not failures, failures[:2]
        row = {k: value for k, value in result.items() if k not in ('parts', 'diagnostic_sites')}
        row['diagnostic_sites'] = len(sites)
        rows.append(row)
        print('DEPTH_STROKE', json.dumps(row), flush=True)
    assert control_seed is not None
    source, finger, pitch, i, lo, hi = control_seed
    B = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(ts[i+1]-ts[i]))
    net = ci.restrict_time(B, float(ts[i]), float(ts[i+1]), lo, hi)
    reverse = ci.classify_depth_rate(net, finger, pitch, ci.s(hi)-ci.s(lo), direction='decreasing')
    budget = ci.classify_depth_rate(B, finger, pitch, ci.s(ts[i+1])-ci.s(ts[i]), max_depth=0, max_cells=1)
    for name, grade in [('REVERSE_DIRECTION', reverse), ('BUDGET', budget)]:
        partition(grade)
        put(out/f'{name}.json', grade)
    assert reverse['status'] == 'witnessed_violation'
    assert budget['status'] == 'unresolved'
    rejected = []
    for name, call in [('empty_window', lambda: depth_rate_stroke(g, c, source, finger, [lo, lo])),
                       ('zero_duration', lambda: ci.classify_depth_rate(net, finger, pitch, 0.))]:
        try:
            call()
        except ValueError:
            rejected.append(name)
        else:
            raise AssertionError(name+' was not rejected')
    result = dict(schema='native-interior-key-depth-rate-trial/v1', status='reported',
        candidate=str(candidate), candidate_sha256=sha(candidate), protocol_sha256=sha(protocol),
        parent_bundle=str(bundle), parent_summary_sha256=sha(bundle/'SUMMARY.json'),
        source_hashes=len(sources), strokes=rows, reverse_status=reverse['status'],
        budget_status=budget['status'], invalid_inputs_rejected=rejected,
        leaf_and_piece_coverage_checked=True, diagnostic_replay_is_certificate=False,
        physical_note_on_certified=False, native_roundoff_certified=False,
        full_safety_certified=False, grace_calibrated=False, performance_accepted=False)
    put(out/'SUMMARY.json', result)
    print('DEPTH_RATE_TRIAL', json.dumps(result), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    measure(a.bundle, a.out)


if __name__ == '__main__':
    main()
