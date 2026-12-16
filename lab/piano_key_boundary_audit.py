"""Read-only source/closed-coverage/native audit of clipping boundary receipts.

Does NOT import the boundary classifier, call a grade routine, or replace an
interval proof with replay. Native FK and old Bezier evaluator are shared.
"""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from blockout.contact import key_depth, on_key
from lab.piano_key_threshold_trial import put
from lab.piano_moving_arrival_audit_v3 import bezier, casteljau
from lab.piano_pose_slack_trial import graph_from_protocol


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tiling(cells):
    assert cells
    edge = Fraction(0)
    for leaf in cells:
        left, right = Fraction(leaf['start']), Fraction(leaf['end'])
        assert left == edge < right <= 1
        edge = right
    assert edge == 1


def interval(x):
    assert len(x) == 2 and all(math.isfinite(z) for z in x) and x[0] <= x[1]


def audit(bundle):
    s = json.loads((bundle/'SUMMARY.json').read_text())
    assert s['status'] == 'reported'
    smap = json.loads((bundle/'SOURCES.json').read_text())
    assert len(smap) == s['source_hashes']
    for path, h in smap.items():
        assert sha(bundle/'sources'/h) == h and sha(Path(path)) == h, path
    candidate = Path(s['candidate'])
    assert sha(candidate) == s['candidate_sha256'] == smap[str(candidate)]
    c = json.loads(candidate.read_text())
    assert c == json.loads((bundle/'CANDIDATE.json').read_text())
    protocol = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    assert sha(protocol) == s['protocol_sha256'] == smap[str(protocol)]
    g = graph_from_protocol(json.loads(protocol.read_text()))
    ts = np.asarray(c['times'], float)
    q, v, a = [np.asarray(c[k], float) for k in ('coordinates', 'velocities', 'accelerations')]
    nets = [bezier(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(h))[0]
            for i, h in enumerate(np.diff(ts))]
    rows, total_sites, total_leaves = [], 0, 0
    assert len(s['rows']) == len(c['roles']) == 2
    assert [r['source'] for r in s['rows']] == [r[0] for r in c['roles']]
    for row in s['rows']:
        source, finger, pitch = row['source'], row['finger'], row['pitch']
        assert [source, finger] in c['roles'] and g.by_id[source].pitch == pitch
        k = g.keyboard[pitch]
        lo, hi = row['bracket']
        assert ts[0] < lo < hi < ts[-1]
        assert row['rest_status'] == row['saturation_exclusion_status'] == 'certified'
        assert row['unique_rest_crossing'] and row['clipped_depth_not_C1']
        ev = json.loads((bundle/f'REST_{source}.json').read_text())
        sat = json.loads((bundle/f'UNSATURATED_{source}.json').read_text())
        assert ev['boundary'] == 0 and sat['boundary'] == 1
        assert ev['status'] == sat['status'] == 'certified'
        assert ev['root_uniqueness_certified'] and ev['all_crossings_confined_to_bracket']
        assert ev['at_least_one_crossing'] and ev['clipped_depth_continuous_at_unique_root']
        assert ev['clipped_depth_not_C1_at_unique_root']
        assert ev['direction'] == 'increasing' and ev['bracket'] == row['bracket']
        assert ev['horizon'] == sat['window'] == [float(ts[0]), float(ts[-1])]
        rate_parts = [p for p in ev['parts'] if p['relation'] == 'increasing']
        assert len(rate_parts) == 1
        root_segment = rate_parts[0]['segment']
        assert ts[root_segment] < lo < hi < ts[root_segment+1]

        def native(i, t):
            pad = g._geometry(casteljau(nets[i], (t-ts[i])/(ts[i+1]-ts[i])))[2][finger]
            lever = (k['y0']+k['l']-pad[1])/k['l']
            raw = (k['top']-pad[2])/(.010*lever)
            return pad, float(lever), float(raw), key_depth(pitch, pad, g.keyboard, .010), on_key(pitch, pad, g.keyboard)

        sites, rates, unique_leaves = [], [], 0
        for name, grade, ranges in [
            ('REST', ev, [(float(ts[0]), lo, 'below'), (lo, hi, 'increasing'), (hi, float(ts[-1]), 'above')]),
            ('UNSATURATED', sat, [(float(ts[0]), float(ts[-1]), 'below')])]:
            assert [grade[z] for z in ('source', 'finger', 'pitch')] == [source, finger, pitch]
            expected = [(i, max(float(ts[i]), l), min(float(ts[i+1]), r), relation)
                        for i in range(len(ts)-1) for l, r, relation in ranges
                        if max(float(ts[i]), l) < min(float(ts[i+1]), r)]
            assert [(p['segment'], p['start'], p['end'], p['relation']) for p in grade['parts']] == expected
            assert expected[0][1] == ts[0] and expected[-1][2] == ts[-1]
            assert all(x[2] == y[1] for x, y in zip(expected, expected[1:]))
            nleaves = 0
            for part in grade['parts']:
                assert part['status'] == 'certified'
                assert part['boundary'] == grade['boundary']
                tiling(part['cells'])
                sign = 1 if part['relation'] in ('above', 'increasing') else -1
                is_rate = part['relation'] == 'increasing'
                i = part['segment']
                for leaf in part['cells']:
                    assert leaf['status'] == 'certified'
                    field = 'surface_rate_m_per_s' if is_rate else 'surface_m'
                    bound = leaf[field]
                    interval(bound)
                    assert (bound[0] > 0 if sign == 1 else bound[1] < 0)
                    if is_rate:
                        interval(leaf['raw_depth_rate_at_roots_per_s'])
                        assert leaf['raw_depth_rate_at_roots_per_s'][0] > 0
                        rates.append(leaf['raw_depth_rate_at_roots_per_s'])
                    nleaves += 1
                    left, right = Fraction(leaf['start']), Fraction(leaf['end'])
                    for f in (Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)):
                        u = left+(right-left)*f
                        t = float(Fraction(part['start'])+(Fraction(part['end'])-Fraction(part['start']))*u)
                        m = native(i, t)
                        assert m[4] and m[1] > 0
                        if is_rate:
                            dt = min(1e-8, (part['end']-part['start'])*float(right-left)/16)
                            assert ts[i] < t-dt < t+dt < ts[i+1]
                            b, e = native(i, t-dt), native(i, t+dt)
                            assert b[4] and e[4]
                            value = float(-(e[0][2]-b[0][2])/(2*dt))
                        else:
                            value = float(k['top']-m[0][2]-grade['boundary']*.010*m[1])
                        contained = bool(bound[0] <= value <= bound[1])
                        predicate_ok = bool(m[4] and (value > 0 if sign == 1 else value < 0))
                        sites.append(dict(kind=name, segment=i, time=t, contained=contained,
                            predicate_ok=predicate_ok, value=value, diagnostic_field=field,
                            distance_outside_interval=max(bound[0]-value, value-bound[1], 0.)))
            assert nleaves == grade['leaves'] == row['rest_leaves' if name == 'REST' else 'saturation_leaves']
            assert grade['evaluated_cells'] == sum(p['evaluated_cells'] for p in grade['parts'])
            unique_leaves += nleaves
        root_bound = [min(x[0] for x in rates), max(x[1] for x in rates)]
        assert root_bound == ev['raw_depth_rate_at_unique_root_per_s'] == row['one_sided_velocity_jump_per_s']
        assert len(sites) == 3*unique_leaves
        # Diagnostic raw secant, NOT a derivative of the clipped function at root.
        b, e = native(root_segment, lo), native(root_segment, hi)
        raw_secant = (e[2]-b[2])/(hi-lo)
        assert b[2] < 0 < e[2] and b[3] == 0 < e[3] and b[4] and e[4]
        assert root_bound[0] <= raw_secant <= root_bound[1]
        rows.append(dict(source=source, leaves=unique_leaves, original_root_segment=root_segment,
            velocity_jump_per_s=root_bound, native_raw_secant_per_s=raw_secant,
            native_diagnostic_sites=len(sites),
            containment_mismatches=sum(not z['contained'] for z in sites),
            predicate_failures=sum(not z['predicate_ok'] for z in sites),
            maximum_native_surface_distance_outside_interval_m=max((z['distance_outside_interval'] for z in sites if z['diagnostic_field'] == 'surface_m'), default=0.),
            maximum_native_surface_rate_distance_outside_interval_m_per_s=max((z['distance_outside_interval'] for z in sites if z['diagnostic_field'] == 'surface_rate_m_per_s'), default=0.),
            sites=sites))
        total_sites += len(sites)
        total_leaves += unique_leaves
    controls = {}
    for name, status, direction, boundary in [('REVERSE', 'witnessed_violation', 'decreasing', 0),
                  ('BUDGET', 'unresolved', 'increasing', 0),
                  ('WRONG_SATURATION', 'witnessed_violation', 'above', 1)]:
        r = json.loads((bundle/f'{name}.json').read_text())
        assert r['status'] == status and r['relation'] == direction and r['boundary'] == boundary
        tiling(r['cells'])
        assert any(l['status'] == status for l in r['cells'])
        if name != 'BUDGET':
            witnesses = [l['witness_value'] for l in r['cells'] if l['status'] == status]
            assert witnesses and all((v[0] > 0 if name == 'REVERSE' else v[1] < 0) for v in witnesses)
        controls[name] = status
    assert s['invalid_inputs_rejected'] == ['empty_window', 'zero_duration', 'interior_boundary', 'endpoint_bracket']
    return dict(schema='native-key-clipping-boundary-independent-audit/v1', status='reported',
        bundle=str(bundle), summary_sha256=sha(bundle/'SUMMARY.json'), source_map_entries=len(smap),
        source_blob_failures=0, current_source_mismatches=0, coverage_failures=0,
        total_leaves=total_leaves, native_diagnostic_sites=total_sites,
        containment_mismatches=sum(r['containment_mismatches'] for r in rows),
        predicate_failures=sum(r['predicate_failures'] for r in rows),
        maximum_native_surface_distance_outside_interval_m=max(r['maximum_native_surface_distance_outside_interval_m'] for r in rows),
        maximum_native_surface_rate_distance_outside_interval_m_per_s=max(r['maximum_native_surface_rate_distance_outside_interval_m_per_s'] for r in rows),
        rows=rows, controls=controls, replay_is_certificate=False, performance_accepted=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    assert not a.out.exists(), 'never overwrite prior audit'
    result = audit(a.bundle)
    result['audit_source_sha256'] = sha(Path(__file__))
    result['audit_source_snapshot'] = Path(__file__).read_text()
    put(a.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('rows', 'audit_source_snapshot')}, indent=2))


if __name__ == '__main__':
    main()
