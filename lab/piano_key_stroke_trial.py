"""Classify signed half-depth surface rates on unchanged 20%-to-80% strokes.

Full-stroke rates exercise interval subdivision and physical duration scaling.
Independent native finite differences are diagnostics; they do not certify rates.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from blockout.rig.interval_key_transversality import KeyTransversalityIntervals
from lab.piano_key_threshold_trial import put
from lab.piano_key_transversality_trial import partition, sha
from lab.piano_moving_arrival_audit_v3 import bezier, casteljau
from lab.piano_pose_slack_trial import graph_from_protocol


def measure(bundle, out):
    summary = json.loads((bundle/'SUMMARY.json').read_text())
    path = Path(summary['candidate'])
    assert sha(path) == summary['candidate_sha256']
    c = json.loads(path.read_text())
    proto = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    assert sha(proto) == summary['protocol_sha256']
    g = graph_from_protocol(json.loads(proto.read_text()))
    ci = KeyTransversalityIntervals(g.rig, g.rotation, g.keyboard)
    ts = np.asarray(c['times'], float)
    q, v, a = [np.asarray(c[k], float) for k in ('coordinates', 'velocities', 'accelerations')]
    nets = [bezier(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(h))[0]
            for i, h in enumerate(np.diff(ts))]
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for source, finger in c['roles']:
        events = [e for e in summary['events'] if e['source'] == source]
        assert len(events) == 3 and all(e['root_uniqueness_certified'] for e in events)
        lo = next(e for e in events if e['threshold'] == .2)['bracket'][0]
        hi = next(e for e in events if e['threshold'] == .8)['bracket'][1]
        pitch = g.by_id[source].pitch
        parts, diagnostic_sites = [], []
        failures, max_roundoff = [], 0.
        for i in range(len(ts)-1):
            l, r = max(float(ts[i]), lo), min(float(ts[i+1]), hi)
            if l >= r:
                continue
            B = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(ts[i+1]-ts[i]))
            net = ci.restrict_time(B, float(ts[i]), float(ts[i+1]), l, r)
            # theta=.5 grades the physical signed depth surface rate. F' is
            # NOT equal to depth' away from the .5 root: also record actual pad
            # vertical rate below, and never call this whole-stroke depth speed.
            rate = ci.classify_rate(net, finger, pitch, .5, ci.s(r)-ci.s(l))
            partition(rate)
            parts.append(dict(segment=i, start=l, end=r, **rate))
            for leaf in rate['cells']:
                if leaf['status'] != 'certified':
                    continue
                fraction = (leaf['start']+leaf['end'])/2
                t = l+(r-l)*fraction
                u = (t-ts[i])/(ts[i+1]-ts[i])
                # Represented/native central finite difference in physical time.
                dt = min(1e-7, (r-l)*(leaf['end']-leaf['start'])/8)
                if not t-dt > ts[i] or not t+dt < ts[i+1]:
                    failures.append('bad diagnostic site')
                    continue
                def surface(tt):
                    pad = g._geometry(casteljau(nets[i], (tt-ts[i])/(ts[i+1]-ts[i])))[2][finger]
                    key = g.keyboard[pitch]
                    lever = (key['y0']+key['l']-pad[1])/key['l']
                    return key['top']-pad[2]-.5*.010*lever
                native_rate = (surface(t+dt)-surface(t-dt))/(2*dt)
                lower, upper = leaf['signed_surface_rate_m_per_s']
                inside = bool(lower <= native_rate <= upper)
                if not inside:
                    failures.append(dict(segment=i, fraction=fraction, native_rate=native_rate,
                                         interval=[lower, upper]))
                diagnostic_sites.append(dict(segment=i, fraction=fraction,
                    native_surface_rate_m_per_s=native_rate,
                    interval_surface_rate_m_per_s=[lower, upper], contained=inside))
        assert parts
        from blockout.rig.interval_path import _status
        status = _status(parts)
        result = dict(source=source, finger=finger, pitch=pitch, threshold_surface=.5,
            stroke_interval=[lo, hi], status=status, parts=parts,
            evaluated_cells=sum(p['evaluated_cells'] for p in parts),
            leaves=sum(len(p['cells']) for p in parts),
            diagnostic_sites=diagnostic_sites, diagnostic_failures=failures,
            rate_is_depth_rate_only_at_half_depth=True, performance_accepted=False)
        put(out/f'STROKE_{source}.json', result)
        # A replay mismatch stops this experiment; never converts an interval
        # witness into a pass or silently inflates a tolerance.
        assert not failures, failures[:3]
        rows.append({k: value for k, value in result.items() if k not in ('parts', 'diagnostic_sites')})
        print('TRANSVERSE_STROKE', json.dumps(rows[-1]), flush=True)
    result = dict(schema='native-signed-surface-stroke-trial/v1', status='reported',
        candidate=str(path), candidate_sha256=sha(path), input_summary_sha256=sha(bundle/'SUMMARY.json'),
        source=str(Path(__file__)), source_sha256=sha(Path(__file__)), strokes=rows,
        diagnostic_replay_is_certificate=False, physical_note_on_certified=False,
        full_safety_certified=False, performance_accepted=False)
    put(out/'SUMMARY.json', result)
    put(out/'SOURCE.json', dict(source=Path(__file__).read_text(), sha256=sha(Path(__file__))))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    measure(a.bundle, a.out)


if __name__ == '__main__':
    main()
