"""Normal-only contact digit overlays: actual saved proposals, not admission.

No other digit is refitted. A source-bound base and explicit digit overlay define
one motion; samples do not replace the new all-time digit kinematic subgrade.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from blockout.rig.hand_potential import Limits
from blockout.rig.interval_key_boundary import KeyBoundaryIntervals
from blockout.rig.interval_kinematics import KinematicIntervals
from blockout.rig.normal_contact import overlay, project_jet
from lab.piano_moving_arrival_audit_v3 import bezier, casteljau
from lab.piano_pose_slack_trial import graph_from_protocol
from blockout.contact import on_key


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def put(p, obj):
    with p.open('x') as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write('\n')


def nets(c):
    q, v, a = [np.asarray(c[k], float) for k in ('coordinates', 'velocities', 'accelerations')]
    ts = np.asarray(c['times'], float)
    return [bezier(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(h))
            for i, h in enumerate(np.diff(ts))]


def evaluate(c, ns, t):
    ts = c['times']
    i = min(len(ns)-1, max(0, int(np.searchsorted(ts, t, side='right')-1)))
    u = (t-ts[i])/(ts[i+1]-ts[i])
    return [casteljau(B, u) for B in ns[i]]


def pose_at(base, bn, ov, dn, t):
    q = evaluate(base, bn, t)[0]
    if ov['times'][0] <= t <= ov['times'][-1]:
        q[ov['indices']] = evaluate(ov, dn, t)[0]
    return q


def interval_pair(ci, q, v, finger):
    pair = ci.directional([ci.s(x) for x in q], [ci.s(x) for x in v], finger)
    if pair is None:
        raise ValueError('support pole in normal derivative proposal')
    return pair


def midpoint(x):
    return (float(x.a)+float(x.b))/2


def bounds(x):
    return [float(np.nextafter(float(x.a), -np.inf)),
            float(np.nextafter(float(x.b), np.inf))]


def run(bundles, out):
    out.mkdir(parents=True, exist_ok=False)
    protocol = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g = graph_from_protocol(json.loads(protocol.read_text()))
    ci = KeyBoundaryIntervals(g.rig, g.rotation, g.keyboard)
    sources = {str(protocol): sha(protocol)}
    cases, rows = [], []
    for bundle in bundles:
        sm = json.loads((bundle/'SUMMARY.json').read_text())
        cp = bundle/'CANDIDATE.json'
        c = json.loads(cp.read_text())
        assert sha(cp) == sha(Path(sm['candidate'])) == sm['candidate_sha256']
        assert sha(protocol) == sm['protocol_sha256']
        prior = json.loads((bundle/'SOURCES.json').read_text())
        for path, h in prior.items():
            assert sha(Path(path)) == sha(bundle/'sources'/h) == h, path
        sources.update(prior)
        for p in (bundle/'SUMMARY.json', bundle/'SOURCES.json', cp, Path(sm['candidate'])):
            sources[str(p)] = sha(p)
        ts = np.asarray(c['times'], float)
        bn = nets(c)
        # Restricted subgrade is valid here only because every wrist jet is fixed.
        assert np.all(np.asarray(c['coordinates'])[:, :3] == np.asarray(c['coordinates'])[0, :3])
        assert not np.any(np.asarray(c['velocities'])[:, :3])
        assert not np.any(np.asarray(c['accelerations'])[:, :3])
        for sid, finger in c['roles']:
            ep = bundle/f'REST_{sid}.json'
            event = json.loads(ep.read_text())
            sources[str(ep)] = sha(ep)
            assert event['status'] == 'certified' and event['root_uniqueness_certified']
            assert event['boundary'] == 0 and event['direction'] == 'increasing'
            lo, hi = event['bracket']
            pitch, key = g.by_id[sid].pitch, g.keyboard[g.by_id[sid].pitch]
            s = int(np.searchsorted(ts, lo)-1)
            assert ts[s] < lo < hi < ts[s+1]
            ids = list(range(3+g.rig.sl[finger], 3+g.rig.sl[finger+1]))
            def raw_surface(t):
                return key['top']-g._geometry(evaluate(c, bn, t)[0])[2][finger][2]
            assert raw_surface(lo) < 0 < raw_surface(hi)
            for _ in range(48):
                m = (lo+hi)/2
                if m == lo or m == hi:
                    break
                if raw_surface(m) < 0:
                    lo = m
                else:
                    hi = m
            root = (lo+hi)/2
            q0, v0, a0 = evaluate(c, bn, root)
            J = []
            for j in ids:
                direction = np.zeros(len(q0)); direction[j] = 1
                J.append(midpoint(interval_pair(ci, q0, direction, finger)[1][2]))
            J = np.asarray(J)
            vv, _ = project_jet(J, v0[ids], a0[ids], 0.)
            fullv = v0.copy(); fullv[ids] = vv
            # Direction is held fixed at displaced poses, epsilon has seconds units.
            curves = []
            for eps in (8e-6, 4e-6, 2e-6):
                dp = interval_pair(ci, q0+eps*fullv, fullv, finger)[1][2]
                dm = interval_pair(ci, q0-eps*fullv, fullv, finger)[1][2]
                curves.append(dict(step_s=eps, curvature_m_per_s2=midpoint((dp-dm)/ci.s(2*eps))))
            curvature = curves[-1]['curvature_m_per_s2']
            vv, aa = project_jet(J, v0[ids], a0[ids], curvature)
            fulla = a0.copy(); fulla[ids] = aa
            pad, vel = interval_pair(ci, q0, fullv, finger)
            _, linacc = interval_pair(ci, q0, fulla, finger)
            case = f'{bundle.name}/{sid}'
            cases.append(dict(case=case, bundle=str(bundle), source=sid, finger=finger,
                pitch=pitch, indices=ids, local_segment=s, event_time_s=root,
                numerical_root_search_bracket=[lo, hi], old_certified_bracket=event['bracket'],
                gradient_m_per_rad=J.tolist(), source_digit_velocity=v0[ids].tolist(),
                projected_digit_velocity=vv.tolist(), source_digit_acceleration=a0[ids].tolist(),
                projected_digit_acceleration=aa.tolist(), projected_digit_speed_norm_rad_s=float(np.linalg.norm(vv)),
                projected_digit_acceleration_utilization=float(max(abs(aa)/np.asarray(g.limits.acceleration)[ids])),
                gradient_times_velocity_m_per_s=float(J@vv),
                estimated_normal_acceleration_m_per_s2=float(J@aa+curvature),
                interval_surface_at_proposed_knot_m=bounds(ci.s(key['top'])-pad[2]),
                interval_normal_velocity_at_proposed_knot_m_per_s=bounds(vel[2]),
                linear_normal_acceleration_m_per_s2=bounds(linacc[2]),
                curvature_estimates=curves, numerical_diagnostics_only=True,
                prior_source_bindings=len(prior), prior_root_classifier_rerun=False))
            subids = [0, 1, 2]+ids
            limits = Limits(*[tuple(np.asarray(getattr(g.limits, k))[subids])
                              for k in ('lower', 'upper', 'speed', 'acceleration')],
                            g.limits.root_speed, g.limits.root_acceleration)
            kin = KinematicIntervals(limits)
            for i in range(s+1):
                for j in range(s+1, len(ts)):
                    name = f'{bundle.name}_s{sid}_k{i}_{j}'
                    d = out/name; d.mkdir()
                    left = [np.asarray(c[k])[i, ids] for k in ('coordinates', 'velocities', 'accelerations')]
                    right = [np.asarray(c[k])[j, ids] for k in ('coordinates', 'velocities', 'accelerations')]
                    middle = [q0[ids], vv, aa]
                    ov = overlay(c, ids, float(ts[i]), root, float(ts[j]), left, middle, right)
                    ov.update(base_candidate=str(cp), base_sha256=sha(cp), source=sid, finger=finger,
                              event_time_is_numerical=True)
                    put(d/'OVERLAY.json', ov)
                    dn = nets(ov)
                    grades = []
                    for part in range(2):
                        def jet(k, t):
                            return np.r_[q0[:3] if k == 'coordinates' else np.zeros(3), ov[k][t]]
                        h = ov['times'][part+1]-ov['times'][part]
                        B = kin.bernstein(jet('coordinates', part), jet('velocities', part), jet('accelerations', part),
                                          jet('coordinates', part+1), jet('velocities', part+1), jet('accelerations', part+1), h)
                        gr = kin.classify(B, h, max_depth=18, max_cells=2047)
                        grades.append(dict(part=part, start=ov['times'][part], end=ov['times'][part+1], **gr))
                    status = ('witnessed_violation' if any(x['status'] == 'witnessed_violation' for x in grades)
                              else 'unresolved' if any(x['status'] == 'unresolved' for x in grades) else 'certified')
                    put(d/'KINEMATICS.json', grades)
                    # Real composed candidate geometry, with duty boundaries as well as grid sites.
                    grid = set(np.linspace(ts[i], ts[j], 33)) | {root}
                    grid |= {float(t) for duty in g.duties for t in (duty.start, duty.end)
                             if ts[i] <= t <= ts[j]}
                    failures = Counter(); peak_acc = 0.; minpos = float('inf')
                    for t in sorted(grid):
                        q = pose_at(c, bn, ov, dn, t)
                        active = tuple((source, f) for source, f in c['roles'] if g.by_id[source].start <= t <= g.by_id[source].end)
                        failures.update(g.geometry_reasons(t, q, active, tuple(map(tuple, c['roles']))))
                        dv = evaluate(ov, dn, t)
                        peak_acc = max(peak_acc, float(max(abs(dv[2])/np.asarray(g.limits.acceleration)[ids])))
                        minpos = min(minpos, float(min(np.minimum(dv[0]-np.asarray(g.limits.lower)[ids],
                                                                 np.asarray(g.limits.upper)[ids]-dv[0]))))
                    sides = []
                    for dt in (-1e-3, -1e-4, -1e-5, -1e-6, 0., 1e-6, 1e-5, 1e-4, 1e-3):
                        t = root+dt
                        if ts[i] <= t <= ts[j]:
                            q = pose_at(c, bn, ov, dn, t)
                            pad = g._geometry(q)[2][finger]
                            F = float(key['top']-pad[2])
                            sides.append(dict(offset_s=dt, surface_m=F, engaged=bool(on_key(pitch,pad,g.keyboard)),
                                              cubic_coefficient_estimate=None if dt == 0 else F/dt**3))
                    row = dict(name=name, case=case, left_knot=i, right_knot=j,
                        support_s=[float(ts[i]),float(ts[j])], digit_kinematic_status=status,
                        kinematic_cells=sum(x['evaluated_cells'] for x in grades),
                        kinematic_leaves=sum(len(x['cells']) for x in grades),
                        diagnostic_geometry_sites=len(grid), diagnostic_geometry_failures=dict(failures),
                        diagnostic_acceleration_utilization=peak_acc, diagnostic_position_margin_rad=minpos,
                        near_knot_sides=sides, unchanged_channels_not_refit=True,
                        contact_grade='unresolved', nontransverse_acquisition_certified=False,
                        full_safety_certified=False, performance_accepted=False)
                    put(d/'DIAGNOSTICS.json', row)
                    rows.append(row)
                    print(json.dumps({k:row[k] for k in ('name','digit_kinematic_status','diagnostic_geometry_failures','diagnostic_acceleration_utilization')}),flush=True)
    for base in ('blockout','lab'):
        for p in Path(base).rglob('*.py'):
            sources[str(p)] = sha(p)
    sources['blockout/hand_model/skeleton.json'] = sha(Path('blockout/hand_model/skeleton.json'))
    put(out/'CASES.json', cases)
    put(out/'ROWS.json', rows)
    put(out/'SOURCES.json', sources)
    (out/'sources').mkdir()
    for p,h in sources.items():
        blob = out/'sources'/h
        if not blob.exists():
            blob.write_bytes(Path(p).read_bytes())
        assert sha(blob) == sha(Path(p)) == h
    result = dict(schema='normal-only-contact-overlay-trial/v1', status='reported',
        rows=len(rows), cases=len(cases), digit_kinematic_status_counts=dict(Counter(r['digit_kinematic_status'] for r in rows)),
        diagnostic_geometry_clear=sum(not r['diagnostic_geometry_failures'] for r in rows),
        diagnostic_geometry_clear_and_digit_kinematics_certified=sum(not r['diagnostic_geometry_failures'] and r['digit_kinematic_status']=='certified' for r in rows),
        kinematic_evaluated_cells=sum(r['kinematic_cells'] for r in rows),
        source_hashes=len(sources), numerical_contact_residuals_are_certificates=False,
        curvature_finite_differences_are_enclosures=False,
        nontransverse_acquisition_certified=False, full_safety_certified=False,
        native_roundoff_certified=False, grace_calibrated=False, physical_note_on_certified=False,
        performance_accepted=False, production_motion_changed=False)
    put(out/'SUMMARY.json', result)
    print(json.dumps(result),flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--boundary-bundle', type=Path, action='append', required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    run(args.boundary_bundle, args.out)
