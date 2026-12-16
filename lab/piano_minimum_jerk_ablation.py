"""Exact fixed-pose minimum-integrated-jerk ablation; no geometry admission.

Internal derivatives only are fitted by linear least squares. Three-point Gauss
quadrature integrates squared quadratic jerk exactly (up to roundoff). No joint
limit/contact/collision relaxation is called a pass: the saved path needs replay.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from blockout.rig.hand_c2_preparation import quintic_controls
from lab.piano_velocity_preparation_trial import load_frozen


def fit_derivatives(q, times):
    q, times = np.asarray(q), np.asarray(times)
    m, n = q.shape
    T = times[-1]-times[0]
    tau = (times-times[0])/T
    nodes, weights = np.polynomial.legendre.leggauss(3)
    u, w = (nodes+1)/2, weights/2
    basis = np.array([(1-u)**2, 2*u*(1-u), u*u]).T
    def residual(x):
        v, a = np.zeros_like(q), np.zeros_like(q)
        v[1:-1], a[1:-1] = x[:m-2], x[m-2:]
        j = quintic_controls(q, v, a, tau)[3]
        sampled = np.einsum('ik,skn->sin', basis, j)
        return (sampled*np.sqrt(np.diff(tau)[:, None, None]*w[None, :, None])).reshape(-1, n)
    zero = np.zeros((2*(m-2), n))
    offset = residual(zero)
    # All coordinates have the same temporal design; recover one common map.
    columns = []
    for k in range(len(zero)):
        unit = zero.copy(); unit[k] = 1.
        columns.append((residual(unit)-offset)[:, 0])
    matrix = np.array(columns).T
    internal, _, rank, singular = np.linalg.lstsq(matrix, -offset, rcond=None)
    assert rank == len(zero)
    v, a = np.zeros_like(q), np.zeros_like(q)
    v[1:-1], a[1:-1] = internal[:m-2]/T, internal[m-2:]/T**2
    costs = np.sum((matrix@internal+offset)**2, axis=0)
    normal = matrix.T@(matrix@internal+offset)
    return v, a, dict(rank=int(rank), singular_values=singular.tolist(),
        normal_equation_relative_residual=float(np.max(abs(normal))/max(1., float(np.max(abs(matrix.T@offset))))),
        dimensionless_integrated_squared_jerk_per_coordinate=costs.tolist())


def run(seed, out):
    if out.exists():
        raise ValueError('Fresh immutable output required')
    proto = json.loads((seed/'PROTOCOL.json').read_text())
    assert os.environ.get('HAND_SCALE') == proto['hand_scale']
    for p, h in proto['input_hashes'].items():
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest() == h
    patch = json.loads((seed/'PATCH.json').read_text())
    q, ts = np.array(patch['coordinates']), np.array(patch['times'])
    v, a, fit = fit_derivatives(q, ts)
    graph, _ = load_frozen(Path(proto['frozen']))
    lo, hi = np.array(graph.limits.lower), np.array(graph.limits.upper)
    speed, acc = np.array(graph.limits.speed), np.array(graph.limits.acceleration)
    b, d, dd, j = quintic_controls(q, v, a, ts)
    result = dict(schema='fixed-pose-minimum-jerk-ablation/v1', optimizer='linear-least-squares-no-physical-inequalities',
        **fit, locked_coordinates=[], coordinates_bit_exact_fixed=True,
        control_speed_utilization=float(np.max(abs(d)/speed)),
        control_acceleration_utilization=float(np.max(abs(dd)/acc)),
        dimensionless_integrated_squared_jerk=float(sum(np.array(fit['dimensionless_integrated_squared_jerk_per_coordinate'])/(hi-lo)**2)),
        all_time_geometry_certified=False, grace_validated=False, performance_accepted=False)
    patch.update(velocities=v.tolist(), accelerations=a.tolist())
    proto.update(schema='fixed-pose-jerk-protocol/v1', times=ts.tolist(),
        seed_root=str(seed), boundary_contract='fixed positions, zero outer v/a, only internal v/a changed')
    files = [seed/n for n in ('PROTOCOL.json', 'PATCH.json', 'RESULT.json')]+[
        Path(__file__), Path('lab/piano_context_preparation_audit.py')]
    proto['input_hashes'] = dict(proto['input_hashes'], **{str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    out.mkdir(parents=True, exist_ok=False)
    for name, data in (('PROTOCOL.json', proto), ('PATCH.json', patch), ('RESULT.json', result)):
        (out/name).write_text(json.dumps(data, indent=2)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed', type=Path, default=Path('artifacts/realism/piano_clearance_preparation_20261015_all_digits'))
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    run(args.seed, args.out)
