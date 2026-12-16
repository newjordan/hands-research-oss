"""Opt-in envelope-constrained continuation of enclosed thumb search.

Same timing, thumb/wrist limits and four spans. Adds all twelve thumb sections
at each site, plus explicit no-permission entry check. No continuous admission.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from blockout.rig.thumb_compensation import thumb_pad_jets
from blockout.rig.thumb_envelope import thumb_instrument_margins, thumb_sections
from lab.piano_enclosed_entry_trial import EnclosedFamily
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL
from lab.piano_tangent_landing_trial import PRIOR, save


class EnvelopeFamily(EnclosedFamily):
    def slack(self, x):
        base = super().slack(x)
        Q, V, A, W, _, _, _, _ = self.path(x)
        pad = thumb_pad_jets(self.g.rig, self.g.rotation, Q, V, A)[0]+W
        bed, upper = thumb_instrument_margins(self.g, Q, W, pad)
        _, entry = thumb_instrument_margins(self.g, Q[:1], W[:1], pad[:1], permitted=False)
        # Native bed residual is weighted by 20, exactly as geometry_reasons.
        return np.r_[base, ((bed-2e-6)/.020).ravel(),
                     ((upper-2e-6)/.001).ravel(), ((entry-1e-6)/.001).ravel()]


def parity(g, f, x):
    Q, V, A, W, _, _, _, _ = f.path(x)
    pad = thumb_pad_jets(g.rig, g.rotation, Q, V, A)[0]+W
    C, low, width, labels = thumb_sections(g.rig, g.rotation, Q, W)
    b, u = thumb_instrument_margins(g, Q, W, pad)
    maximum = 0.; checks = 0; ch = g.rig.chains[0]; p = g.piano
    for i in range(len(Q)):
        R, H = g.rig.bases(g.rotation, W[i])[0]
        points, rots = ch.fk(R, H, Q[i]); sections = ch.samples(points, rots)
        reference = np.array([list(s[2])+[s[3], s[4]] for s in sections])
        candidate = np.column_stack([C[i], low[i], width])
        maximum = max(maximum, float(abs(reference-candidate).max())); checks += candidate.size
        for permitted in (True, False):
            depth = max(0., min(1., (f.key['top']-pad[i, 2])/(.010*(f.key['y0']+f.key['l']-pad[i, 1])/f.key['l']))) if permitted else 0.
            native = p._key_env({69: depth} if permitted else {}, [permitted, False, False, False, False],
                                rig=g.rig, pressing_keys=[69 if permitted else None, None, None, None, None])([sections, [], [], [], []], g.rotation, W[i])
            bb, uu = thumb_instrument_margins(g, Q[i:i+1], W[i:i+1], pad[i:i+1], permitted=permitted)
            residual = np.r_[np.maximum(g.spec.environment_tolerance-uu[0], 0.),
                             np.maximum(g.spec.environment_tolerance-bb[0], 0.)]
            maximum = max(maximum, float(abs(native-residual).max())); checks += len(native)
    if maximum > 2e-12:
        raise ValueError('native vector section/environment mismatch: '+str(maximum))
    return dict(scalar_bindings=checks, max_difference_m=maximum)


def run(out, maxiter=350, warm=None):
    if maxiter < 1: raise ValueError('positive budget required')
    g = graph_from_protocol(json.loads(PROTOCOL.read_text()))
    qref = np.array(json.loads(PRIOR.read_text())['coordinates'])
    f = EnvelopeFamily(g, qref, .013, 25, .002, .020); ch = g.rig.chains[0]
    warm = warm or Path('artifacts/realism/piano_enclosed_entry_20261016_iteration41_v1/PROPOSAL_0.json')
    x = np.array(json.loads(warm.read_text())['parameters'])
    original_parity = parity(g, f, x)
    out.mkdir(parents=True, exist_ok=False)
    bounds = list(zip(ch.lo+1e-5, ch.hi-1e-5))*5+[(-2, 2)]*32+[(0, .2), (.1, .8), (.80001, .9999)]+[(0, 3)]*3+[(-3, 3)]*3+[(.501, 1.199), (.1, 3), (.4, 1.4)]+[(-10, .01)]
    z = np.r_[x, min(f.slack(x))]; calls = 0
    def callback(z):
        nonlocal calls
        calls += 1
        if calls % 25 == 0: print('iteration', calls, 'slack', z[-1], flush=True)
    r = minimize(lambda z: -z[-1]+1e-8*np.dot(z[:-1], z[:-1]), z, method='SLSQP', bounds=bounds,
                 constraints=[dict(type='ineq', fun=lambda z:f.slack(z[:-1])-z[-1])],
                 callback=callback, options=dict(maxiter=maxiter, ftol=3e-9))
    x = r.x[:-1]; Q, V, A, W, WV, WA, D, DV = f.path(x)
    pad = thumb_pad_jets(g.rig, g.rotation, Q, V, A)[0]+W
    b, u = thumb_instrument_margins(g, Q, W, pad)
    diagnostic = dict(position_margin=float(np.minimum(Q-ch.lo, ch.hi-Q).min()), speed_max=float(abs(V).max()),
        acceleration_max=float(abs(A).max()), wrist_speed_max=float(np.linalg.norm(WV, axis=1).max()),
        wrist_acceleration_max=float(np.linalg.norm(WA, axis=1).max()),
        min_bed_residual_margin_m=float(b.min()), min_upper_margin_m=float(u.min()),
        depth_min_hold=float(D[f.onset_index:].min()/f.travel), depth_max=float(D.max()/f.travel),
        pad_x_range_m=[float(pad[:, 0].min()), float(pad[:, 0].max())],
        pad_y_range_m=[float(pad[:, 1].min()), float(pad[:, 1].max())])
    fail = Counter(); witnesses = []
    for i, t in enumerate(f.times):
        pose = qref.copy(); pose[:3] = W[i]; pose[3:7] = Q[i]
        absolute = g.by_id[15].start-f.T+t
        reasons = g.geometry_reasons(absolute, pose, [(15, 0)] if t >= f.T else [], [(15, 0)])
        if i == 0: reasons += g.geometry_reasons(np.nextafter(absolute, -np.inf), pose, [])
        fail.update(reasons)
        if reasons: witnesses.append(dict(time=float(absolute), reasons=list(reasons), coordinates=pose.tolist()))
    ac, dc = f.unpack(x)
    save(out/'INPUT.json', dict(reference=qref.tolist(), knots=f.knots.tolist(), T=f.T, B=f.B, H=f.H,
        travel=f.travel, stroke=f.stroke, pad_xy=f.xy.tolist(),
        depth_model='dimensionless_depth_times_actual_y_lever', wrist_xy_model='constant_xy_from_entry_pad_offset',
        entry_free=True, brake_endpoint_coordinate_rest=True, performance_accepted=False))
    row = dict(seed=0, solver_success=bool(r.success), solver_message=str(r.message), iterations=int(r.nit),
        parameters=x.tolist(), minimum_normalized_slack=float(min(f.slack(x))), diagnostic=diagnostic,
        angular_coefficients=[c.tolist() for c in ac], depth_coefficients=[c.tolist() for c in dc],
        geometry_sites=len(f.times), geometry_failures=dict(fail), geometry_witnesses=witnesses,
        original_native_parity=original_parity, final_native_parity=parity(g, f, x),
        continuous_kinematics_certified=False, continuous_geometry_certified=False, performance_accepted=False)
    save(out/'PROPOSAL_0.json', row)
    prior = Path('artifacts/realism/piano_enclosed_entry_20261016_iteration41_v1/SOURCES.json')
    paths = set(json.loads(prior.read_text())) | {str(Path(__file__).relative_to(Path.cwd())),
        'blockout/rig/thumb_envelope.py', str(warm)}
    (out/'sources').mkdir(); sources = {}
    for path in sorted(map(Path, paths)):
        data = path.read_bytes(); h = hashlib.sha256(data).hexdigest(); sources[str(path)] = h
        if not (out/'sources'/h).exists(): (out/'sources'/h).write_bytes(data)
    save(out/'SOURCES.json', sources)
    save(out/'RESULT.json', dict(schema='bed-constrained-entry-proposal/v1', rows=[{k:v for k,v in row.items() if k != 'geometry_witnesses'}], source_bindings=len(sources), performance_accepted=False))
    print(json.dumps({k:v for k,v in row.items() if k not in ('parameters', 'angular_coefficients', 'depth_coefficients', 'geometry_witnesses')}, indent=2), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', type=Path, required=True)
    p.add_argument('--maxiter', type=int, default=350); p.add_argument('--warm', type=Path)
    a = p.parse_args(); run(a.out, a.maxiter, a.warm)
