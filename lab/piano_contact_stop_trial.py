"""Read-only stop-window exclusion on saved native piano hand candidates.

No interpolation fit, no motion replacement and no production promotion.
Existing root brackets are hypotheses for fixed-event repair only. Unconstrained
support rows additionally permit the contact to move anywhere within support.
"""
import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

import numpy as np

from blockout.rig.contact_stop import flat_contact_map, stop_window
from lab.piano_moving_arrival_audit_v3 import bezier, casteljau
from lab.piano_pose_slack_trial import graph_from_protocol


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def put(p, data):
    with p.open('x') as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write('\n')


def run(bundles, out):
    out.mkdir(parents=True, exist_ok=False)
    protocol = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g = graph_from_protocol(json.loads(protocol.read_text()))
    sources = {str(protocol): sha(protocol)}
    all_rows, diagnostics, cases, bindings = [], [], [], []
    for bundle in bundles:
        summary = json.loads((bundle/'SUMMARY.json').read_text())
        cpath = bundle/'CANDIDATE.json'
        candidate = Path(summary['candidate'])
        c = json.loads(cpath.read_text())
        assert sha(candidate) == sha(cpath) == summary['candidate_sha256']
        assert sha(protocol) == summary['protocol_sha256']
        smap = json.loads((bundle/'SOURCES.json').read_text())
        assert len(smap) == summary['source_hashes']
        for path, h in smap.items():
            assert sha(Path(path)) == sha(bundle/'sources'/h) == h, path
        bindings.append(dict(bundle=str(bundle), matched_prior_source_bindings=len(smap),
                             prior_root_classifier_rerun=False))
        sources.update(smap)
        for p in [bundle/'SOURCES.json', bundle/'SUMMARY.json', cpath, candidate]:
            sources[str(p)] = sha(p)
        ts = np.array(c['times'])
        q, v, a = [np.array(c[k]) for k in ('coordinates', 'velocities', 'accelerations')]
        assert len(ts) == len(q) == len(v) == len(a) and np.all(np.diff(ts) > 0)
        assert q.shape == v.shape == a.shape and q.shape[1] == len(g.limits.acceleration)
        assert np.isfinite(q).all() and np.isfinite(v).all() and np.isfinite(a).all()
        nets = [bezier(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(h))[0]
                for i, h in enumerate(np.diff(ts))]
        for sid, finger in c['roles']:
            epath = bundle/f'REST_{sid}.json'
            sources[str(epath)] = sha(epath)
            event = json.loads(epath.read_text())
            assert event['source'] == sid and event['finger'] == finger
            assert event['status'] == 'certified' and event['root_uniqueness_certified']
            assert event['boundary'] == 0 and event['direction'] == 'increasing'
            lo, hi = event['bracket']
            s = int(np.searchsorted(ts, lo)-1)
            assert ts[s] < lo < hi < ts[s+1]
            case_name = f'{bundle.name}/{sid}'
            ids_by_mode = dict(whole_hand=list(range(q.shape[1])),
                               contact_finger=list(range(3+g.rig.sl[finger], 3+g.rig.sl[finger+1])))
            case_rows = []
            for mode, ids in ids_by_mode.items():
                for i in range(s+1):
                    for j in range(s+1, len(ts)):
                        for policy, bracket in [('fixed_event', [lo, hi]),
                                                ('event_anywhere_in_support', [ts[i], ts[j]])]:
                            result = stop_window(float(ts[i]), float(ts[j]),
                                [float(v[i, k]) for k in ids], [float(v[j, k]) for k in ids],
                                [float(g.limits.acceleration[k]) for k in ids],
                                list(map(float, bracket)), coordinates=list(map(int, ids)))
                            row = dict(case=case_name, source=sid, finger=finger, mode=mode,
                                       policy=policy, left_knot=i, right_knot=j,
                                       duration_s=float(ts[j]-ts[i]), result=result)
                            case_rows.append(row)
            all_rows.extend(case_rows)
            local = [r for r in case_rows if r['left_knot'] == s and r['right_knot'] == s+1]
            assert len(local) == 4
            assert all(r['result']['status'] == 'certified_infeasible' for r in local
                       if r['mode'] == 'whole_hand')
            # Diagnostic only: the exact-root family has an unknown root parameter.
            # Use the midpoint below solely to measure chain-rule acceleration.
            root = (lo+hi)/2
            radius = min(lo-ts[s], ts[s+1]-hi)
            hseg = ts[s+1]-ts[s]
            B = nets[s]
            V = 5*np.diff(B, axis=0)/hseg
            A = 4*np.diff(V, axis=0)/hseg
            witnesses = []
            for x in (-0.5, 0.5):
                y, d1, d2, d3 = flat_contact_map(x)
                old_t = root+radius*y
                u = (old_t-ts[s])/hseg
                old_v, old_a = casteljau(V, u), casteljau(A, u)
                new_a = old_a*d1*d1+old_v*d2/radius
                util = abs(new_a)/np.array(g.limits.acceleration)
                k = int(np.argmax(util))
                witnesses.append(dict(normalized_time=x, sampled_root_midpoint_s=root,
                    physical_time_s=root+radius*x, old_time_s=float(old_t),
                    coordinate=k, coordinate_acceleration=float(new_a[k]),
                    acceleration_limit=float(g.limits.acceleration[k]),
                    acceleration_utilization=float(util[k]), is_certificate=False))
            # A floating estimate of minimum time to stop+restart within the
            # enclosing segment, even allowing the stop event to move.
            vals = (abs(v[s])+abs(v[s+1]))/np.array(g.limits.acceleration)
            peak = int(np.argmax(vals))
            diagnostics.append(dict(case=case_name, root_bracket=event['bracket'],
                symmetric_radius_s=float(radius), midpoint_warp_witnesses=witnesses,
                whole_hand_minimum_stop_restart_time_s=float(vals[peak]), limiter=peak,
                segment_duration_s=float(hseg), diagnostic_replay_is_certificate=False,
                exact_root_implemented=False, warp_exported=False))
            cases.append(dict(case=case_name, local_segment=s,
                local=[dict(mode=r['mode'], policy=r['policy'], status=r['result']['status'],
                            left_limiter=r['result']['left_limiter'], right_limiter=r['result']['right_limiter'],
                            slack_s=r['result']['necessary_slack_s']) for r in local],
                groups=[dict(mode=mode, policy=policy,
                    examined=sum(r['mode'] == mode and r['policy'] == policy for r in case_rows),
                    excluded=sum(r['mode'] == mode and r['policy'] == policy and
                                 r['result']['status'] == 'certified_infeasible' for r in case_rows),
                    unresolved_supports=[[r['left_knot'], r['right_knot']] for r in case_rows
                        if r['mode'] == mode and r['policy'] == policy and r['result']['status'] == 'unresolved'])
                    for mode in ids_by_mode for policy in ('fixed_event', 'event_anywhere_in_support')]))
    # Capture the whole imported project implementation along with the tested
    # new machinery. Exact hashes do not make old root proofs a new repair proof.
    for base in ('blockout', 'lab'):
        for p in Path(base).rglob('*.py'):
            sources[str(p)] = sha(p)
    for p in (Path('tests/test_contact_stop.py'), Path('tests/test_interval_contact_duty_coverage.py')):
        sources[str(p)] = sha(p)
    put(out/'ROWS.json', all_rows)
    put(out/'DIAGNOSTICS.json', diagnostics)
    put(out/'SOURCES.json', sources)
    (out/'sources').mkdir()
    for path, h in sources.items():
        p = out/'sources'/h
        if not p.exists():
            p.write_bytes(Path(path).read_bytes())
        assert sha(p) == h == sha(Path(path))
    result = dict(schema='native-contact-stop-exclusion-trial/v1', status='reported',
        cases=cases, rows=len(all_rows), excluded=sum(r['result']['status'] == 'certified_infeasible' for r in all_rows),
        unresolved=sum(r['result']['status'] == 'unresolved' for r in all_rows),
        source_hashes=len(sources), prior_bindings=bindings,
        diagnostics_are_certificates=False, new_motion_synthesized=False,
        root_bracket_preservation_required_only_for_fixed_event_rows=True,
        excludes_all_zero_normal_velocity_repairs=False, physical_note_on_certified=False,
        native_roundoff_certified=False, full_safety_certified=False, grace_calibrated=False,
        performance_accepted=False)
    put(out/'SUMMARY.json', result)
    print(json.dumps(result, allow_nan=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--boundary-bundle', type=Path, action='append', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    run(args.boundary_bundle, args.out)
