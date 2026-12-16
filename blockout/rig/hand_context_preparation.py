"""Opt-in context-coupled native-clearance proposals; never performance admission.

Arbitrary event knots share q/v/a. Optional C3 equalities and a dimensionless
integrated squared jerk objective are experimental controls, NOT grace limits.
No frozen graph, physical limit, note time or source identity is changed.
"""
from math import comb

import numpy as np

from .hand_c2_preparation import quintic_controls
from .hand_clearance_preparation import site_margins


def context_patch(graph, seed_q, seed_v, seed_a, *, roles, times, targets,
                  max_iterations=160, collocation_samples=7, static_iterations=80,
                  c3=False, jerk_weight=0., epigraph_cap=None, on_iteration=None):
    from scipy.optimize import least_squares, minimize

    q0, v0, a0, ts = (np.array(x, dtype=float, copy=True)
                       for x in (seed_q, seed_v, seed_a, times))
    if ts.ndim != 1 or not 2 <= ts.size <= 20 or not np.isfinite(ts).all():
        raise ValueError('Times must be a finite 1-D vector of 2..20 knots')
    with np.errstate(over='ignore', invalid='ignore'):
        dt, duration = np.diff(ts), ts[-1]-ts[0]
    if not np.isfinite(dt).all() or np.any(dt <= 0) or not np.isfinite(duration):
        raise ValueError('Finite positive time intervals required')
    n, m = len(graph.limits.speed), len(ts)
    roles = tuple(map(tuple, roles))
    if (not 2 <= m <= 20 or q0.shape != (m, n) or v0.shape != q0.shape or a0.shape != q0.shape
            or not all(np.isfinite(x).all() for x in (q0, v0, a0, ts)) or np.any(np.diff(ts) <= 0)
            or len(targets) != m or len(dict(roles)) != len(roles)
            or any(sid not in graph.by_id or type(f) is not int or not 0 <= f < 5 for sid, f in roles)
            or type(max_iterations) is not int or not 1 <= max_iterations <= 500
            or type(collocation_samples) is not int or not 5 <= collocation_samples <= 33
            or type(static_iterations) is not int or not 0 <= static_iterations <= 200
            or type(c3) is not bool or not np.isfinite(jerk_weight) or jerk_weight < 0
            or (epigraph_cap is not None and (not np.isfinite(epigraph_cap) or epigraph_cap <= 0))):
        raise ValueError('Finite bounded context, unique source roles, and explicit knot targets required')
    if np.any(v0[[0, -1]] != 0) or np.any(a0[[0, -1]] != 0):
        raise ValueError('Rest-boundary policy requires exact zero outer v/a')
    if on_iteration is not None and not callable(on_iteration):
        raise ValueError('on_iteration must be callable')
    covered = {d.source_id for d in graph.duties if d.start <= ts[-1] and d.end > ts[0]}
    if not covered <= {sid for sid, _ in roles}:
        raise ValueError('Every duty active in context must retain an explicit role')
    for t in targets:
        if t is not None and (len(t) != 3 or (t[0], t[1]) not in roles or not np.isfinite(t[2]) or not 0 <= t[2] <= .03):
            raise ValueError('Targets must retain declared source/digit roles and physical hover height')
    lo, hi = np.asarray(graph.limits.lower), np.asarray(graph.limits.upper)
    speed, acc = np.asarray(graph.limits.speed), np.asarray(graph.limits.acceleration)
    if np.any(q0 < lo-1e-12) or np.any(q0 > hi+1e-12):
        raise ValueError('Seed outside unchanged anatomical box')
    q0 = np.clip(q0, lo, hi)
    scale = np.where(np.arange(n) < 3, .05, 1.)
    fractions = np.linspace(0., 1., collocation_samples)
    weights = np.array([[comb(5, k)*u**k*(1-u)**(5-k) for k in range(6)] for u in fractions])
    sites = []
    for s in range(m-1):
        for k, u in enumerate(fractions):
            t = ts[s] if k == 0 else ts[s+1] if k == len(fractions)-1 else ts[s]+u*(ts[s+1]-ts[s])
            held = tuple((sid, f) for sid, f in roles if graph.by_id[sid].start <= t <= graph.by_id[sid].end)
            target = targets[s] if k == 0 else targets[s+1] if k == len(fractions)-1 else None
            sites.append((s, k, t, held, target))

    static = []
    if static_iterations:
        for k, t in enumerate(ts):
            held = tuple((sid, f) for sid, f in roles if graph.by_id[sid].start <= t <= graph.by_id[sid].end)
            original = q0[k]/scale
            def residual(z):
                return np.r_[np.minimum(site_margins(graph, z*scale, t, roles, held, targets[k]), 0.),
                             .0001*(z-original)]
            fit = least_squares(residual, np.clip(original, lo/scale+1e-12, hi/scale-1e-12),
                                bounds=(lo/scale, hi/scale), max_nfev=static_iterations,
                                ftol=1e-10, xtol=1e-10, gtol=1e-10)
            q0[k] = fit.x*scale
            static.append(dict(anchor=k, success=bool(fit.success), evaluations=int(fit.nfev),
                minimum_margin=float(np.min(site_margins(graph, q0[k], t, roles, held, targets[k])))))

    nq, nv = m*n, (m-2)*n
    size = nq+2*nv+1
    def unpack(x):
        q = x[:nq].reshape(m, n)*scale
        v, a = np.zeros((m, n)), np.zeros((m, n))
        v[1:-1] = x[nq:nq+nv].reshape(m-2, n)*speed
        a[1:-1] = x[nq+nv:-1].reshape(m-2, n)*acc
        return q, v, a

    def controls(x):
        return quintic_controls(*unpack(x), ts)

    zero = np.zeros(size)
    maps = [np.empty(arr.shape+(size,)) for arr in controls(zero)]
    for j in range(size):
        unit = zero.copy(); unit[j] = 1.
        for mat, arr in zip(maps, controls(unit)):
            mat[..., j] = arr
    bm, dm, am, jm = maps
    site_maps = [np.einsum('k,knv->nv', weights[k], bm[s]) for s, k, *_ in sites]

    def dynamics(x, jac=False):
        b, d, dd, _ = controls(x)
        matrices = [bm/(hi-lo)[None, None, :, None], -bm/(hi-lo)[None, None, :, None],
                    -dm/speed[None, None, :, None], dm/speed[None, None, :, None],
                    -am/acc[None, None, :, None], am/acc[None, None, :, None]]
        arrays = [(b-lo)/(hi-lo), (hi-b)/(hi-lo), x[-1]-d/speed, x[-1]+d/speed,
                  x[-1]-dd/acc, x[-1]+dd/acc]
        for mat in matrices[2:]:
            mat[..., -1] += 1.
        for arr, mat, limit in ((d[:, :, :3], dm[:, :, :3], graph.limits.root_speed),
                                (dd[:, :, :3], am[:, :, :3], graph.limits.root_acceleration)):
            norm = np.linalg.norm(arr, axis=2)
            arrays.append(x[-1]-norm/limit)
            grad = -np.einsum('ski,skiv->skv', arr/np.maximum(norm[..., None], 1e-30), mat)/limit
            grad[..., -1] = 1.
            matrices.append(grad)
        return (np.concatenate([z.ravel() for z in arrays]),
                np.concatenate([z.reshape(-1, size) for z in matrices])) if jac else np.concatenate([z.ravel() for z in arrays])

    # Natural dimensionless jerk: duration^5 * integral (q'''/range)^2 dt.
    # This defines an objective only; neither its weight nor C3 is a human grade.
    gram = np.array([[comb(2, i)*comb(2, j)/((5)*comb(4, i+j)) for j in range(3)] for i in range(3)])
    normalized_dt = dt/duration
    if np.any(normalized_dt <= 0) or not np.isfinite(normalized_dt).all():
        raise ValueError('Nonrepresentable normalized time intervals')
    normalized_jm = 60*np.diff(bm, n=3, axis=1)/normalized_dt[:, None, None, None]**3
    metric = normalized_dt[:, None, None]/(hi-lo)[None, None, :]**2
    def jerk_cost(x):
        j = np.einsum('sinv,v->sin', normalized_jm, x)
        weighted = np.einsum('ij,sjn->sin', gram, j)*metric
        cost = float(np.sum(j*weighted))
        grad = 2*np.einsum('sin,sinv->v', weighted, normalized_jm)
        return cost, grad
    # Scale the optional objective against the initial context, not a clinical cap.
    x0 = np.r_[(q0/scale).ravel(), np.clip(v0[1:-1]/speed, -1, 1).ravel(),
               np.clip(a0[1:-1]/acc, -1, 1).ravel(), 0.]
    _, d0, dd0, _ = controls(x0)
    initial = max(float(np.max(abs(d0)/speed)), float(np.max(abs(dd0)/acc)),
                  float(np.max(np.linalg.norm(d0[:, :, :3], axis=2))/graph.limits.root_speed),
                  float(np.max(np.linalg.norm(dd0[:, :, :3], axis=2))/graph.limits.root_acceleration))
    x0[-1] = initial if epigraph_cap is None else min(initial, epigraph_cap)
    jerk_reference = max(jerk_cost(x0)[0], 1.)
    def objective(x):
        if jerk_weight == 0:
            grad = np.zeros(size); grad[-1] = 1.
            return float(x[-1]), grad
        cost, grad = jerk_cost(x)
        grad *= jerk_weight/jerk_reference
        grad[-1] += 1.
        return float(x[-1]+jerk_weight*(cost/jerk_reference)), grad

    # Linear equalities for physical jerk continuity, dimensionless scaling only.
    c3map = ((jm[:-1, -1]-jm[1:, 0])*duration/acc[None, :, None]).reshape(-1, size)
    cache = {}
    counts = dict(constraint_evaluations=0, local_geometry_evaluations=0, jacobian_evaluations=0)
    def margins(x):
        if 'x' not in cache or not np.array_equal(x, cache['x']):
            values, poses = [], []
            for M, (_, _, t, held, target) in zip(site_maps, sites):
                pose = M@x
                poses.append(pose)
                values.append(site_margins(graph, pose, t, roles, held, target))
            cache.clear(); cache.update(x=x.copy(), poses=poses, values=values)
            counts['constraint_evaluations'] += 1
            counts['local_geometry_evaluations'] += len(sites)
        return np.r_[dynamics(x), np.concatenate(cache['values'])]

    def jacobian(x):
        margins(x)
        rows = [dynamics(x, jac=True)[1]]
        for M, pose, base, (_, _, t, held, target) in zip(site_maps, cache['poses'], cache['values'], sites):
            local = np.empty((len(base), n))
            for j in range(n):
                step = 2e-7*scale[j]
                perturbed = pose.copy(); perturbed[j] += step
                local[:, j] = (site_margins(graph, perturbed, t, roles, held, target)-base)/step
            counts['local_geometry_evaluations'] += n
            rows.append(local@M)
        counts['jacobian_evaluations'] += 1
        return np.concatenate(rows)

    history = []
    def callback(x):
        history.append(dict(iteration=len(history)+1, epigraph=float(x[-1]), minimum_margin=float(np.min(margins(x))),
                            maximum_c3_residual=float(np.max(abs(c3map@x), initial=0.))))
        if on_iteration is not None:
            on_iteration(*unpack(x), history[-1])
        if len(history) % 20 == 0:
            print(history[-1], flush=True)
    bounds = list(zip(lo/scale, hi/scale))*m+[(-1., 1.)]*(2*nv)+[(0., epigraph_cap)]
    constraints = [dict(type='ineq', fun=margins, jac=jacobian)]
    if c3 and m > 2:
        constraints.append(dict(type='eq', fun=lambda x: c3map@x, jac=lambda x: c3map))
    fit = minimize(lambda x: objective(x)[0], x0, jac=lambda x: objective(x)[1], method='SLSQP', bounds=bounds,
                   constraints=constraints, callback=callback, options=dict(maxiter=max_iterations, ftol=1e-9))
    q, v, a = unpack(fit.x)
    b, d, dd, j = controls(fit.x)
    minimum = float(np.min(margins(fit.x)))
    sr, ar = float(np.max(abs(d)/speed)), float(np.max(abs(dd)/acc))
    ws, wa = (float(np.max(np.linalg.norm(z[:, :, :3], axis=2))/limit)
              for z, limit in ((d, graph.limits.root_speed), (dd, graph.limits.root_acceleration)))
    result = dict(schema='context-clearance-patch/v1', optimizer='SLSQP', optimizer_success=bool(fit.success),
        message=str(fit.message), iterations=int(fit.nit), minimum_scaled_constraint_margin=minimum,
        maximum_scaled_c3_residual=float(np.max(abs(c3map@fit.x), initial=0.)), c3_equalities_enforced=c3,
        epigraph=float(fit.x[-1]), initial_control_utilization=initial, epigraph_cap=epigraph_cap,
        jerk_weight=jerk_weight, dimensionless_integrated_squared_jerk=jerk_cost(fit.x)[0], jerk_reference=jerk_reference,
        control_speed_utilization=sr, control_acceleration_utilization=ar,
        wrist_vector_speed_control_utilization=ws, wrist_vector_acceleration_control_utilization=wa,
        control_position_margin=float(np.min(np.minimum(b-lo, hi-b))), joint_jerk_control_bound=float(np.max(abs(j[:, :, 3:]))),
        moving_coordinates=list(range(n)), locked_coordinates=[], collocation_fractions=fractions.tolist(),
        static_prefit=static, history=history, **counts, all_time_native_geometry_certified=False,
        jerk_limit_declared=False, grace_validated=False, performance_accepted=False)
    return q, v, a, result
