"""Opt-in all-digit C2 clearance proposals, never trajectory admission.

Native envelopes, pad ownership and held contact are finite collocations. Shared
q/v/a and unchanged Bernstein derivative bounds cover motion, not continuous
geometry. Local FK Jacobians chain through the affine quintic parameterization.
"""
from math import comb

import numpy as np

from .hand_c2_preparation import quintic_controls
from blockout.rig_qa import key_surface, pad_on_key


def site_margins(graph, pose, time, roles, held, target=None, *, contact_inset=.0001,
                 environment_inset=.00005, idle_height=.001):
    """Fixed-size native physical margins in metres; deliberately non-compensating.

    Reproduce native key ownership and envelope construction. Extra strict idle
    hover and contact insets narrow, never widen, existing physical gates. Native
    pad/section proxy is not full triangle skin, arms, or interhand geometry.
    """
    rr, rp, pads, sections, clearances = graph._geometry(pose)
    allowed = {}
    for sid, f in roles:
        duty = graph.by_id[sid]
        if duty.start-graph.spec.attack_lead <= time <= duty.end+graph.spec.release_tail:
            allowed.setdefault(f, set()).add(duty.pitch)
    depth, keys = {}, [None]*5
    unintended = []
    idle = {f for _, f in roles}
    for f, pad in enumerate(pads):
        own = [p for p in allowed.get(f, ()) if pad_on_key(pad, graph.keyboard[p], graph.keyboard)]
        if own:
            p = min(own, key=lambda p: abs(pad[0]-graph.keyboard[p]['x']))
            key = graph.keyboard[p]
            travel = key['top']-key_surface(key, pad[1], 1.)
            depth[p] = max(depth.get(p, 0.), float(np.clip((key['top']-pad[2])/max(travel, 1e-9), 0., 1.)))
            keys[f] = p
        rooms = [pad[2]-key_surface(key, pad[1], .5) for p, key in graph.keyboard.items()
                 if p not in allowed.get(f, ()) and pad_on_key(pad, key, graph.keyboard)]
        # A constant positive margin when no key overlaps preserves feature count.
        unintended.append(min(rooms, default=.01))
        if f not in idle:
            unintended.append(pad[2]-graph.piano.surface_under(pad[0], pad[1], 0., {})-idle_height)
    env = graph.piano._key_env(depth, [p is not None for p in keys], rig=graph.rig, pressing_keys=keys)
    residual = np.asarray(env(sections, rr, rp), float)
    out = [graph.spec.environment_tolerance-environment_inset-residual,
           np.asarray(clearances)-graph.spec.minimum_self_clearance,
           np.asarray(unintended)]
    near = any(graph.piano.is_black(graph.by_id[sid].pitch) for sid, _ in held)

    def pad_band(sid, f, zlo, zhi, black):
        p = pads[f]
        key = graph.keyboard[graph.by_id[sid].pitch]
        ymin, ymax = graph.piano.hitpad(key['pitch'], f, black)
        xroom = key['w']/2-key.get('gap', 0. if key['black'] else .0006)
        return np.array([xroom-abs(p[0]-key['x']), p[1]-ymin, ymax-p[1], p[2]-zlo, zhi-p[2]])

    for sid, f in held:
        p = pads[f]
        key = graph.keyboard[graph.by_id[sid].pitch]
        out.append(pad_band(sid, f, key_surface(key, p[1], 1.)-graph.spec.contact_tolerance+contact_inset,
                            key_surface(key, p[1], graph.spec.minimum_hold_depth)-contact_inset, near))
    if target is not None:
        sid, f, hover_height = target
        p = pads[f]
        key = graph.keyboard[graph.by_id[sid].pitch]
        z = key_surface(key, p[1], 0. if hover_height else graph.spec.target_depth)+hover_height
        out.append(pad_band(sid, f, z if hover_height else z-.00001,
                            z+.00002 if hover_height else z+.00001, key['black']))
    result = np.concatenate(out)/.01
    if not np.isfinite(result).all():
        raise ValueError('Nonfinite native geometry margins')
    return result


def clearance_c2_patch(graph, seed_q, seed_v, seed_a, *, roles, old_source, new_source,
                       times, hover_height, max_iterations=180, collocation_samples=9,
                       static_iterations=0):
    """Free all coordinates, adding native collision constraints to C2 contact.

    Analytic affine q/v/a maps plus local forward differences avoid repeating all
    FK sites for every global variable. No original candidate, cost or gate is
    modified. The utilization epigraph is uncapped; solver success is not admission.
    """
    from scipy.optimize import minimize, least_squares
    q0, v0, a0, ts = (np.array(x, dtype=float, copy=True) for x in (seed_q, seed_v, seed_a, times))
    n = len(graph.limits.speed)
    roles = tuple(map(tuple, roles))
    if (q0.shape != (4, n) or v0.shape != q0.shape or a0.shape != q0.shape or ts.shape != (4,)
            or not all(np.isfinite(x).all() for x in (q0, v0, a0, ts)) or np.any(np.diff(ts) <= 0.)
            or old_source not in dict(roles) or new_source not in dict(roles)
            or dict(roles)[old_source] == dict(roles)[new_source]
            or type(max_iterations) is not int or not 1 <= max_iterations <= 500
            or type(collocation_samples) is not int or not 5 <= collocation_samples <= 33
            or type(static_iterations) is not int or not 0 <= static_iterations <= 200
            or not np.isfinite(hover_height) or not 0 < hover_height <= .03):
        raise ValueError('Finite frozen four-anchor patch, distinct roles, floor and bounded budgets required')
    lo, hi = np.asarray(graph.limits.lower), np.asarray(graph.limits.upper)
    speed, acc = np.asarray(graph.limits.speed), np.asarray(graph.limits.acceleration)
    if np.any(q0 < lo) or np.any(q0 > hi):
        raise ValueError('Seed outside unchanged anatomical box')
    scale = np.where(np.arange(n) < 3, .05, 1.)
    fractions = np.linspace(0., 1., collocation_samples)
    weights = np.array([[comb(5, k)*u**k*(1-u)**(5-k) for k in range(6)] for u in fractions])
    sites = []
    for s in range(3):
        for k, u in enumerate(fractions):
            t = ts[s] if k == 0 else ts[s+1] if k == len(fractions)-1 else ts[s]+u*(ts[s+1]-ts[s])
            held = tuple((sid, f) for sid, f in roles if graph.by_id[sid].start <= t <= graph.by_id[sid].end)
            target = None
            if (s == 0 and k in (0, len(fractions)-1)) or (s == 1 and k == len(fractions)-1):
                target = (new_source, dict(roles)[new_source], hover_height if s == 0 else 0.)
            sites.append((s, k, t, held, target))

    static = []
    if static_iterations:
        for k in range(4):
            t = ts[k]
            held = tuple((sid, f) for sid, f in roles if graph.by_id[sid].start <= t <= graph.by_id[sid].end)
            target = (new_source, dict(roles)[new_source], hover_height if k < 2 else 0.) if k < 3 else None
            original = q0[k]/scale
            def residual(z):
                m = site_margins(graph, z*scale, t, roles, held, target)
                return np.r_[np.minimum(m, 0.), .0001*(z-original)]
            fit = least_squares(residual, np.clip(original, lo/scale+1e-12, hi/scale-1e-12),
                                bounds=(lo/scale, hi/scale), max_nfev=static_iterations,
                                ftol=1e-10, xtol=1e-10, gtol=1e-10)
            q0[k] = fit.x*scale
            static.append(dict(anchor=k, success=bool(fit.success), evaluations=int(fit.nfev),
                               minimum_margin=float(np.min(site_margins(graph, q0[k], t, roles, held, target)))))

    def unpack(x):
        q = x[:4*n].reshape(4, n)*scale
        v, a = np.zeros((4, n)), np.zeros((4, n))
        v[1:3] = x[4*n:6*n].reshape(2, n)*speed
        a[1:3] = x[6*n:8*n].reshape(2, n)*acc
        return q, v, a

    # A single scalar map per coordinate: b/d/dd depend affinely on q/v/a.
    def controls(x):
        return quintic_controls(*unpack(x), ts)[:3]
    zero = np.zeros(8*n+1)
    maps = [np.empty(arr.shape+(8*n+1,)) for arr in controls(zero)]
    for j in range(8*n+1):
        unit = zero.copy(); unit[j] = 1.
        for m, arr in zip(maps, controls(unit)):
            m[..., j] = arr
    bm, dm, am = maps
    site_maps = [np.einsum('k,knv->nv', weights[k], bm[s]) for s, k, *_ in sites]

    def dynamics(x, jac=False):
        b, d, dd = controls(x)
        matrices = [bm/(hi-lo)[None, None, :, None], -bm/(hi-lo)[None, None, :, None],
                    -dm/speed[None, None, :, None], dm/speed[None, None, :, None],
                    -am/acc[None, None, :, None], am/acc[None, None, :, None]]
        arrays = [(b-lo)/(hi-lo), (hi-b)/(hi-lo), x[-1]-d/speed, x[-1]+d/speed,
                  x[-1]-dd/acc, x[-1]+dd/acc]
        for m in matrices[2:]:
            m[..., -1] += 1.
        for arr, m, limit in ((d[:, :, :3], dm[:, :, :3], graph.limits.root_speed),
                              (dd[:, :, :3], am[:, :, :3], graph.limits.root_acceleration)):
            norm = np.linalg.norm(arr, axis=2)
            arrays.append(x[-1]-norm/limit)
            grad = -np.einsum('ski,skiv->skv', arr/np.maximum(norm[..., None], 1e-30), m)/limit
            grad[..., -1] = 1.
            matrices.append(grad)
        return (np.concatenate([z.ravel() for z in arrays]),
                np.concatenate([z.reshape(-1, len(x)) for z in matrices])) if jac else np.concatenate([z.ravel() for z in arrays])

    cache = {}
    counts = dict(constraint_evaluations=0, local_geometry_evaluations=0, jacobian_evaluations=0)
    def margins(x):
        if 'x' not in cache or not np.array_equal(x, cache['x']):
            values, poses = [], []
            for M, (_, _, t, held, target) in zip(site_maps, sites):
                pose = M@x
                poses.append(pose)
                values.append(site_margins(graph, pose, t, roles, held, target))
            counts['constraint_evaluations'] += 1
            counts['local_geometry_evaluations'] += len(sites)
            cache.clear(); cache.update(x=x.copy(), poses=poses, values=values)
        return np.r_[dynamics(x), np.concatenate(cache['values'])]

    def jacobian(x):
        margins(x)
        _, linear = dynamics(x, jac=True)
        rows = [linear]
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

    _, d0, dd0 = controls(np.r_[(q0/scale).ravel(), (v0[1:3]/speed).ravel(), (a0[1:3]/acc).ravel(), 0.])
    initial = max(float(np.max(abs(d0)/speed)), float(np.max(abs(dd0)/acc)),
                  float(np.max(np.linalg.norm(d0[:, :, :3], axis=2))/graph.limits.root_speed),
                  float(np.max(np.linalg.norm(dd0[:, :, :3], axis=2))/graph.limits.root_acceleration))
    x0 = np.r_[(q0/scale).ravel(), np.clip(v0[1:3]/speed, -1, 1).ravel(),
               np.clip(a0[1:3]/acc, -1, 1).ravel(), initial]
    bounds = list(zip(lo/scale, hi/scale))*4+[(-1., 1.)]*(4*n)+[(0., None)]
    history = []
    def callback(x):
        history.append(dict(iteration=len(history)+1, epigraph=float(x[-1]), minimum_margin=float(np.min(margins(x)))))
        if len(history) % 20 == 0:
            print(history[-1], flush=True)
    objective_jac = np.zeros_like(x0); objective_jac[-1] = 1.
    result = minimize(lambda x: x[-1], x0, jac=lambda x: objective_jac, method='SLSQP', bounds=bounds,
        constraints=[dict(type='ineq', fun=margins, jac=jacobian)], callback=callback,
        options=dict(maxiter=max_iterations, ftol=1e-9, disp=False))
    q, v, a = unpack(result.x)
    b, d, dd, ddd = quintic_controls(q, v, a, ts)
    minimum = float(np.min(margins(result.x)))
    feasible = bool(result.success and minimum >= -1e-7)
    sr, ar = float(np.max(abs(d)/speed)), float(np.max(abs(dd)/acc))
    ws = float(np.max(np.linalg.norm(d[:, :, :3], axis=2))/graph.limits.root_speed)
    wa = float(np.max(np.linalg.norm(dd[:, :, :3], axis=2))/graph.limits.root_acceleration)
    return q, v, a, dict(schema='clearance-c2-patch/v1', optimizer='SLSQP', optimizer_success=bool(result.success),
        message=str(result.message), iterations=int(result.nit), proposal_constraints_feasible=feasible,
        moving_coordinates=list(range(n)), locked_coordinates=[], minimum_scaled_constraint_margin=minimum,
        initial_control_utilization=initial, epigraph=float(result.x[-1]), control_speed_utilization=sr,
        control_acceleration_utilization=ar, wrist_vector_speed_control_utilization=ws,
        wrist_vector_acceleration_control_utilization=wa, control_position_margin=float(np.min(np.minimum(b-lo, hi-b))),
        joint_jerk_control_bound=float(np.max(abs(ddd[:, :, 3:]))), c2_by_construction=True,
        conservative_dynamics_within_limits=bool(feasible and max(sr, ar, ws, wa) <= 1.),
        collocation_fractions=fractions.tolist(), static_prefit=static, history=history, **counts,
        native_envelopes_collocated=True, unintended_notes_collocated=True, idle_floor_above_undeformed_keys=.001,
        global_optimum_proven=False, jerk_limit_declared=False, all_time_contact_certified=False,
        all_time_native_geometry_certified=False, trajectory_admitted=False)
