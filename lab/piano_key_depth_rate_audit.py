"""Read-only structural/source/native audit of a saved actual-depth-rate bundle.

Does not replace the interval theorem by replay. Reconstructs each saved dyadic
leaf's physical time using Fraction, checks closed piece/leaf coverage and status,
then checks three independent native finite-difference sites per certified leaf.
No importing the new classifier or invoking its grade routine.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path

import numpy as np

from blockout.contact import key_depth, on_key
from lab.piano_key_threshold_trial import put
from lab.piano_moving_arrival_audit_v3 import bezier, casteljau
from lab.piano_pose_slack_trial import graph_from_protocol


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(bundle):
    s = json.loads((bundle/'SUMMARY.json').read_text())
    assert s['status'] == 'reported'
    source_map = json.loads((bundle/'SOURCES.json').read_text())
    assert len(source_map) == s['source_hashes']
    for path, h in source_map.items():
        assert digest(bundle/'sources'/h) == h, path
        assert digest(Path(path)) == h, path
    parent = Path(s['parent_bundle'])
    assert digest(parent/'SUMMARY.json') == s['parent_summary_sha256']
    candidate = Path(s['candidate'])
    assert digest(candidate) == s['candidate_sha256']
    c = json.loads(candidate.read_text())
    assert c == json.loads((bundle/'CANDIDATE.json').read_text())
    protocol = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    assert digest(protocol) == s['protocol_sha256']
    g = graph_from_protocol(json.loads(protocol.read_text()))
    ts = np.asarray(c['times'], float)
    q, v, a = [np.asarray(c[k], float) for k in ('coordinates', 'velocities', 'accelerations')]
    nets = [bezier(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(h))[0]
            for i, h in enumerate(np.diff(ts))]
    rows, total_sites = [], 0
    for row in s['strokes']:
        r = json.loads((bundle/f"DEPTH_STROKE_{row['source']}.json").read_text())
        assert r['status'] == row['status'] == 'certified'
        assert r['strict_depth_monotonicity_certified']
        source, finger, pitch = r['source'], r['finger'], r['pitch']
        assert [source, finger] in c['roles'] and g.by_id[source].pitch == pitch
        lo, hi = r['window']
        expected = [(i, max(float(ts[i]), lo), min(float(ts[i+1]), hi))
                    for i in range(len(ts)-1) if max(float(ts[i]), lo) < min(float(ts[i+1]), hi)]
        assert [(p['segment'], p['start'], p['end']) for p in r['parts']] == expected
        assert expected and expected[0][1] == lo and expected[-1][2] == hi
        assert all(left[2] == right[1] for left, right in zip(expected, expected[1:]))
        sites, failures, leaves = [], [], 0
        for part in r['parts']:
            assert part['status'] == 'certified' and part['cells']
            edge = Fraction(0)
            i = part['segment']
            for leaf in part['cells']:
                left, right = Fraction(leaf['start']), Fraction(leaf['end'])
                assert left == edge and edge < right <= 1
                edge = right
                assert leaf['status'] == 'certified'
                assert 0 < leaf['normalized_depth'][0] <= leaf['normalized_depth'][1] < 1
                assert 0 < leaf['depth_rate_per_s'][0] <= leaf['depth_rate_per_s'][1]
                leaves += 1
                for f in (Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)):
                    u = left+(right-left)*f
                    t = float(Fraction(part['start'])+(Fraction(part['end'])-Fraction(part['start']))*u)
                    dt = min(1e-7, (part['end']-part['start'])*float(right-left)/16)
                    assert ts[i] < t-dt < t+dt < ts[i+1]
                    def native(tt):
                        pad = g._geometry(casteljau(nets[i], (tt-ts[i])/(ts[i+1]-ts[i])))[2][finger]
                        k = g.keyboard[pitch]
                        ell = (k['y0']+k['l']-pad[1])/k['l']
                        return key_depth(pitch, pad, g.keyboard, .010), on_key(pitch, pad, g.keyboard), pad[2], ell
                    b, m, e = native(t-dt), native(t), native(t+dt)
                    values = dict(normalized_depth=m[0], depth_rate_per_s=(e[0]-b[0])/(2*dt),
                        vertical_only_rate_per_s=-(e[2]-b[2])/(2*dt*.010*m[3]),
                        lever_correction_per_s=-m[0]*(e[3]-b[3])/(2*dt*m[3]))
                    contained = bool(all(z[1] for z in (b, m, e)) and
                        all(leaf[k][0] <= value <= leaf[k][1] for k, value in values.items()))
                    site = dict(segment=i, leaf_start=float(left), leaf_end=float(right),
                        fraction=float(u), time=t, difference_step_s=dt,
                        contained=contained, values={k: float(v) for k, v in values.items()})
                    sites.append(site)
                    if not contained:
                        failures.append(site)
            assert edge == 1
        assert leaves == r['leaves'] == row['leaves']
        assert len(sites) == 3*leaves and not failures, failures[:2]
        total_sites += len(sites)
        rows.append(dict(source=source, pieces=len(expected), leaves=leaves,
                         native_diagnostic_sites=len(sites), diagnostic_failures=failures, sites=sites))
    # Inspect controls' real receipts, not only their summary's status flags.
    controls = {}
    for name, status in [('REVERSE_DIRECTION', 'witnessed_violation'), ('BUDGET', 'unresolved')]:
        r = json.loads((bundle/f'{name}.json').read_text())
        assert r['status'] == status and r['cells']
        edge = Fraction(0)
        for leaf in r['cells']:
            assert Fraction(leaf['start']) == edge < Fraction(leaf['end']) <= 1
            edge = Fraction(leaf['end'])
        assert edge == 1
        if name == 'REVERSE_DIRECTION':
            assert any(l['status'] == 'witnessed_violation' and
                       l['witness_depth_rate_per_s'][0] > 0 for l in r['cells'])
        else:
            assert any(l['status'] == 'unresolved' for l in r['cells'])
        controls[name] = status
    return dict(schema='native-interior-key-depth-rate-independent-audit/v1', status='reported',
        bundle=str(bundle), summary_sha256=digest(bundle/'SUMMARY.json'), source_map_entries=len(source_map),
        source_blob_failures=0, current_source_mismatches=0, coverage_failures=0,
        rows=rows, native_diagnostic_sites=total_sites, diagnostic_failures=0, controls=controls,
        replay_is_certificate=False, performance_accepted=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    assert not a.out.exists(), 'never overwrite prior audit'
    result = audit(a.bundle)
    result['audit_source_sha256'] = digest(Path(__file__))
    result['source_snapshot'] = Path(__file__).read_text()
    put(a.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('rows', 'source_snapshot')}, indent=2))


if __name__ == '__main__':
    main()
