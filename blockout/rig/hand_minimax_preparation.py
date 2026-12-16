"""Opt-in joint minimax hover/contact proposals, never trajectory admission.

The wrist and every non-moving digit are bit-exact. SLSQP jointly varies the
new digit's hover and attack coordinates, minimizing an epigraph bound on the
largest speed-normalized excursion. Native geometry must still admit each
endpoint; a good speed grade is a necessary condition, not a motion certificate.
"""
import math

import numpy as np


def minimax_digit_pair(graph, hover, contact, *, digit, pitch, duration,
                       hover_height, max_iterations=120):
    """Return bounded paired poses plus honest numerical-optimization diagnostics.

    Uses the same hitpad and target contact depth as the native generator, and
    retains the requested positive clearance above the undeformed key. No source,
    clock, limit or gate mutation. Numerical optimizer convergence is not enough:
    post-solve feasibility is checked independently of its success flag. This is
    a local finite-budget optimizer, not a proof of global pose optimality.
    """
    from scipy.optimize import minimize
    from blockout.rig_qa import key_surface

    h, c = np.asarray(hover, float), np.asarray(contact, float)
    size = len(graph.limits.speed)
    if (h.shape != (size,) or c.shape != (size,) or not np.isfinite(h).all()
            or not np.isfinite(c).all() or type(digit) is not int or not 0 <= digit < 5
            or pitch not in graph.keyboard or not math.isfinite(duration) or duration <= 0.
            or not math.isfinite(hover_height) or not 0. < hover_height <= .03
            or type(max_iterations) is not int or not 1 <= max_iterations <= 500):
        raise ValueError('Finite native poses, valid digit/key, positive time/height and iteration budget required')
    ids = np.arange(3+graph.rig.sl[digit], 3+graph.rig.sl[digit+1])
    locked = np.setdiff1d(np.arange(size), ids)
    if not np.array_equal(h[locked], c[locked]):
        raise ValueError('All non-moving coordinates must already be identical')
    low, high = np.asarray(graph.limits.lower), np.asarray(graph.limits.upper)
    if np.any(h < low) or np.any(h > high) or np.any(c < low) or np.any(c > high):
        raise ValueError('Both seeds must be within unchanged position bounds')
    n = len(ids)
    scale = np.asarray(graph.limits.speed)[ids]*duration
    key = graph.keyboard[pitch]
    ymin, ymax = graph.piano.hitpad(pitch, digit, key['black'])
    xroom = key['w']/2-key.get('gap', 0. if key['black'] else .0006)-.0001
    if xroom <= 0. or ymin >= ymax:
        raise ValueError('Nonempty interior key target required')

    def unpack(x):
        qh, qc = h.copy(), c.copy()
        qh[ids], qc[ids] = x[:n], x[n:2*n]
        return qh, qc

    calls = 0
    def margins(x):
        nonlocal calls
        calls += 1
        qh, qc = unpack(x)
        out = []
        for q, is_hover in ((qh, True), (qc, False)):
            _, _, pads, _, _ = graph._geometry(q)
            p = pads[digit]
            out.extend(((xroom-(p[0]-key['x']))/.01, (xroom+(p[0]-key['x']))/.01,
                        (p[1]-ymin)/.01, (ymax-p[1])/.01))
            target = key_surface(key, p[1], 0. if is_hover else graph.spec.target_depth)
            if is_hover:
                target += hover_height
            # A narrow equality band stays on the declared hover/contact surfaces.
            # Never accept an under-clearance hover, even at numerical tolerance.
            if is_hover:
                out.extend(((p[2]-target)/.01, (target+.00002-p[2])/.01))
            else:
                out.extend(((p[2]-target+.00001)/.01, (target+.00001-p[2])/.01))
        delta = (x[n:2*n]-x[:n])/scale
        out.extend(x[-1]-delta)
        out.extend(x[-1]+delta)
        return np.asarray(out)

    initial = float(np.max(abs(c[ids]-h[ids])/scale))
    x0 = np.r_[h[ids], c[ids], max(initial, 1e-9)]
    bounds = list(zip(low[ids], high[ids]))*2+[(0., None)]
    result = minimize(lambda x: x[-1], x0, method='SLSQP', bounds=bounds,
                      constraints=[dict(type='ineq', fun=margins)],
                      options=dict(maxiter=max_iterations, ftol=1e-10, disp=False))
    qh, qc = unpack(result.x)
    minimum = float(np.min(margins(result.x)))
    _, _, pads, _, _ = graph._geometry(qh)
    hover_margin = float(pads[digit, 2]-key_surface(key, pads[digit, 1], 0.)-hover_height)
    feasible = bool(result.success and minimum >= -1e-7 and hover_margin >= -1e-10)
    return qh, qc, dict(schema='minimax-digit-pair/v1', optimizer='SLSQP',
        optimizer_success=bool(result.success), feasible=feasible, message=str(result.message),
        iterations=int(result.nit), geometry_evaluations=calls*2,
        initial_speed_ratio=initial, final_speed_ratio=float(np.max(abs(qc-qh)/np.asarray(graph.limits.speed)/duration)),
        epigraph=float(result.x[-1]), minimum_scaled_constraint_margin=minimum,
        hover_margin=hover_margin, locked_coordinates=locked.tolist(), moving_coordinates=ids.tolist(),
        global_optimum_proven=False, trajectory_admitted=False)
