"""Interpolant-independent necessary conditions for finite hand-pose continuity.

This diagnostic NEVER supplies transition costs, admission, or exported motion.
A continuous velocity with |q''[k]| <= A[k] satisfies, at three anchor times,

  abs((q2-q1)/h1 - (q1-q0)/h0) <= A*(h0+h1)/2.

Proof: each interval's average velocity differs from velocity at the shared
anchor by at most A*h/2 (integrate the Lipschitz velocity bound). The same proof
using the triangle inequality holds for the Euclidean wrist acceleration bound.
No zero endpoint derivatives are assumed. Passing these necessary conditions is
NOT sufficient for a curve, contact preservation, collision safety or grace.
"""
from numbers import Integral

import numpy as np

from .hand_potential import Budget, BudgetExceeded, solve_matrix


def scalar_endpoint_velocity_interval(average, duration, speed, acceleration):
    """Exact scalar endpoint-velocity projection; opposite velocity is free.

    At endpoint velocity w, the greatest average is the integral of
    min(V, w+A*(h-t)) / h. Invert this envelope, then reflect it for the upper
    endpoint. Time reversal gives the same projection at either end. Position
    bounds, geometry and coupling between coordinates are deliberately relaxed.
    Inputs broadcast; an average outside the speed limit is invalid, not clipped.
    """
    average, duration, speed, acceleration = np.broadcast_arrays(
        *[np.asarray(v, dtype=float) for v in (average, duration, speed, acceleration)])
    if (not all(np.isfinite(v).all() for v in (average, duration, speed, acceleration))
            or np.any(duration <= 0.) or np.any(speed <= 0.)
            or np.any(acceleration <= 0.) or np.any(abs(average) > speed)):
        raise ValueError('Finite averages within positive speed, duration and acceleration required')
    with np.errstate(over='ignore'):
        ah = acceleration*duration
    if not np.isfinite(ah).all() or np.any(ah <= 0.):
        raise ValueError('Acceleration-duration product must be finite and positive')

    def lower(value):
        with np.errstate(over='ignore'):
            # Factored square root avoids overflow in 2*A*h*(V-value).
            drop = np.sqrt(2.)*np.sqrt(ah)*np.sqrt(speed-value)
            raw = np.where(value <= speed-ah/2., value-ah/2., speed-drop)
        return np.maximum(-speed, raw)

    return lower(average), -lower(-average)


def scalar_position_velocity_interval(position, lower, upper, incoming_duration,
                                      outgoing_duration, acceleration):
    """Necessary shared velocity bounds from all-time coordinate position limits.

    In horizon h, outward velocity w forces excursion at least w*t-A*t*t/2,
    t=min(h,w/A), even under maximal braking. Invert for available room.
    Incoming time reverses velocity signs. This does not require anchor stops.
    Only use genuine all-time limits, never candidate-search boxes.
    """
    q, low, high, hin, hout, a = np.broadcast_arrays(*[np.asarray(v, float) for v in
        (position, lower, upper, incoming_duration, outgoing_duration, acceleration)])
    if (not all(np.isfinite(v).all() for v in (q, low, high, hin, hout, a))
            or np.any(low >= high) or np.any(q < low) or np.any(q > high)
            or np.any(hin <= 0.) or np.any(hout <= 0.) or np.any(a <= 0.)):
        raise ValueError('Finite in-bounds positions, ordered limits and positive durations/acceleration required')

    def cap(room, h):
        with np.errstate(over='ignore', invalid='ignore', divide='ignore'):
            ah = a*h
            threshold = ah*h/2.
            result = np.where(room <= threshold, np.sqrt(2.)*np.sqrt(a)*np.sqrt(room),
                              room/h+ah/2.)
        if (not np.isfinite(ah).all() or np.any(ah <= 0.)
                or not np.isfinite(threshold).all() or np.any(threshold <= 0.)
                or not np.isfinite(result).all()):
            raise ValueError('Position-envelope arithmetic outside finite positive float64 range')
        return result

    with np.errstate(over='ignore'):
        below, above = q-low, high-q
    if not np.isfinite(below).all() or not np.isfinite(above).all():
        raise ValueError('Finite position room required')
    return (-np.minimum(cap(above, hin), cap(below, hout)),
            np.minimum(cap(below, hin), cap(above, hout)))


def classify_continuity(layers, duties, limits, unary, *, budget=Budget(), max_triples=10_000_000,
                        speed_capped=False, position_bounded_coordinates=None):
    """Audit a saved static mask without altering any production/planner gate.

    Uses solve_matrix's existing validation for poses, clocks, source coverage,
    anatomy and budgets. Infinite saved unary entries remain excluded. Finite
    entries must also satisfy all structural hard gates. Native static geometry
    is NOT rerun here. A pair-state DP enforces connected necessary conditions;
    independently best triples are not mistaken for a whole passage.

    Opt-in speed_capped intersects exact scalar incoming/outgoing endpoint
    velocity projections. This can reject triples passing the average-jump
    bound. Intersection is necessary only: it does not enforce one velocity
    trajectory across an interval or all coordinates. Explicit opt-in
    position_bounded_coordinates adds unavoidable position-excursion rejection
    using limits.lower/upper in declared all-time coordinates; speed_capped must
    be enabled. Neither option changes production admission. Default unchanged.
    """
    layers, duties, unary = tuple(layers), tuple(duties), tuple(unary)
    if type(speed_capped) is not bool:
        raise ValueError('speed_capped must be Boolean')
    position_bounded = position_bounded_coordinates is not None
    bounded = ()
    if position_bounded:
        try:
            bounded = tuple(position_bounded_coordinates)
        except TypeError as exc:
            raise ValueError('Explicit nonempty coordinate sequence required') from exc
        if (not speed_capped or not bounded or any(not isinstance(k, Integral)
                or isinstance(k, bool) or not 0 <= k < len(limits.speed) for k in bounded)
                or len(set(bounded)) != len(bounded)):
            raise ValueError('Unique in-range position coordinates and speed_capped=True required')
        bounded = tuple(map(int, bounded))
    if (not isinstance(max_triples, Integral) or isinstance(max_triples, bool)
            or max_triples < 1):
        raise ValueError('Positive integer triple budget required')
    if len(unary) != len(layers):
        raise ValueError('One saved unary row per layer required')
    masks, admitted = [], []
    for layer, values in zip(layers, unary):
        values = np.asarray(values, dtype=float)
        if (values.shape != (len(layer.states),) or np.isnan(values).any()
                or np.isneginf(values).any()):
            raise ValueError('Saved unary rows must be finite or positive infinity and match candidates')
        mask = np.isfinite(values)
        masks.append(mask)
        admitted.append({s.name for s, keep in zip(layer.states, mask) if keep})
    # Conservative preflight: no triple pruning and no silent budget growth.
    counts = [int(m.sum()) for m in masks]
    requested = sum(a*b*c for a, b, c in zip(counts, counts[1:], counts[2:]))
    if requested > max_triples:
        raise BudgetExceeded('Continuity triple request exceeds declared budget; no pruning')
    layer_indices = {id(layer): i for i, layer in enumerate(layers)}
    checked = solve_matrix(layers, duties, limits, budget=budget,
        state_gate=lambda layer, state, active: (() if state.name in admitted[layer_indices[id(layer)]]
                                               else ('saved static rejection',)))
    if any(not np.array_equal(mask, np.isfinite(costs))
           for mask, costs in zip(masks, checked.state_costs)):
        raise ValueError('Saved finite unary violates structural/source/anatomical hard gates')
    ids = [np.flatnonzero(mask) for mask in masks]
    dimension = len(limits.speed)
    poses = [np.array([layer.states[j].q for j in row], float).reshape(-1, dimension)
             for layer, row in zip(layers, ids)]
    bounded_ids = np.asarray(bounded, dtype=int)
    speed, acceleration = np.asarray(limits.speed), np.asarray(limits.acceleration)
    times = np.array([layer.time for layer in layers])
    edges, secants, boundaries = [], [], []
    for i, dt in enumerate(np.diff(times)):
        secant = (poses[i+1][None, :, :]-poses[i][:, None, :])/dt
        mask = np.all(abs(secant) <= speed, axis=2)
        if limits.root_speed is not None:
            mask &= np.linalg.norm(secant[:, :, :3], axis=2) <= limits.root_speed
        held = {d.source_id for d in duties if d.start <= times[i] and d.end > times[i+1]}
        before = [dict(layers[i].states[j].assignments) for j in ids[i]]
        after = [dict(layers[i+1].states[j].assignments) for j in ids[i+1]]
        for a, b in zip(*np.nonzero(mask)):
            if any(before[a][sid] != after[b][sid] for sid in held):
                mask[a, b] = False
        pairs = np.argwhere(mask)
        sole = None
        if len(pairs) == 1:
            a, b = pairs[0]
            sole = dict(left_state=int(ids[i][a]), right_state=int(ids[i+1][b]))
        edges.append(mask)
        secants.append(secant)
        boundaries.append(dict(left_layer=i, right_layer=i+1, available_seconds=float(dt),
            speed_possible_pairs=int(mask.sum()), sole_speed_pair=sole))
    first_dead = 0 if not counts[0] else None
    reachable = edges[0].copy() if edges else None
    if edges and not reachable.any() and first_dead is None:
        first_dead = 1
    # Each local support mask starts with speed-only support. Triple tests then
    # remove edges without a local compatible predecessor/successor, respectively.
    incoming_support = [None for _ in edges]
    outgoing_support = [None for _ in edges]
    centres, back_layers = [], []
    for i in range(1, len(layers)-1):
        half_span = float((times[i+1]-times[i-1])/2.)
        speed_count = possible = average_possible = velocity_possible = 0
        best, witness = float('inf'), None
        best_gap, velocity_witness = float('inf'), None
        best_position_gap, position_witness = float('inf'), None
        if position_bounded:
            position_lo, position_hi = scalar_position_velocity_interval(
                poses[i][:, bounded_ids], np.asarray(limits.lower)[bounded_ids],
                np.asarray(limits.upper)[bounded_ids], times[i]-times[i-1],
                times[i+1]-times[i], acceleration[bounded_ids])
        supported_left = np.zeros_like(edges[i-1])
        supported_right = np.zeros_like(edges[i])
        next_reachable = np.zeros_like(edges[i])
        back = np.full(edges[i].shape, -1, dtype=int)
        for b in range(counts[i]):
            for a in np.flatnonzero(edges[i-1][:, b]):
                cs = np.flatnonzero(edges[i][b])
                if not len(cs):
                    continue
                jump = secants[i][b, cs]-secants[i-1][a, b]
                ratios = np.max(abs(jump)/acceleration/half_span, axis=1)
                wrist = (np.linalg.norm(jump[:, :3], axis=1)/limits.root_acceleration/half_span
                         if limits.root_acceleration is not None else np.zeros(len(cs)))
                ratios = np.maximum(ratios, wrist)
                speed_count += len(cs)
                k = int(np.argmin(ratios))
                if ratios[k] < best:
                    best = float(ratios[k])
                    coordinate = int(np.argmax(abs(jump[k])/acceleration))
                    metric = 'coordinate acceleration'
                    if wrist[k] > abs(jump[k, coordinate])/acceleration[coordinate]/half_span:
                        metric, coordinate = 'Euclidean wrist acceleration', None
                    c = int(cs[k])
                    witness = dict(left_state=int(ids[i-1][a]), middle_state=int(ids[i][b]),
                        right_state=int(ids[i+1][c]), metric=metric, coordinate=coordinate,
                        incoming_secant=secants[i-1][a, b].tolist(),
                        outgoing_secant=secants[i][b, c].tolist(),
                        half_span_seconds=half_span)
                keep = ratios <= 1.
                average_possible += int(keep.sum())
                if speed_capped and keep.any():
                    selected = np.flatnonzero(keep)
                    lo_in, hi_in = scalar_endpoint_velocity_interval(
                        secants[i-1][a, b], times[i]-times[i-1], speed, acceleration)
                    lo_out, hi_out = scalar_endpoint_velocity_interval(
                        secants[i][b, cs[selected]], times[i+1]-times[i], speed, acceleration)
                    lo, hi = np.maximum(lo_in, lo_out), np.minimum(hi_in, hi_out)
                    gaps = (lo-hi)/speed
                    maximum_gaps = np.max(gaps, axis=1)
                    k = int(np.argmin(maximum_gaps))
                    if maximum_gaps[k] < best_gap:
                        best_gap = float(maximum_gaps[k])
                        coordinate = int(np.argmax(gaps[k]))
                        c = int(cs[selected[k]])
                        velocity_witness = dict(left_state=int(ids[i-1][a]),
                            middle_state=int(ids[i][b]), right_state=int(ids[i+1][c]),
                            coordinate=coordinate, maximum_gap_ratio=best_gap,
                            incoming_interval=[float(lo_in[coordinate]), float(hi_in[coordinate])],
                            outgoing_interval=[float(lo_out[k, coordinate]), float(hi_out[k, coordinate])],
                            signed_gap=float(lo[k, coordinate]-hi[k, coordinate]),
                            speed_limit=float(speed[coordinate]))
                    # Numerical uncertainty retains, never admits, a triple.
                    keep[selected] &= maximum_gaps <= 64.*np.finfo(float).eps
                    velocity_possible += int(keep.sum())
                    if position_bounded:
                        retained = np.flatnonzero(keep[selected])
                        if len(retained):
                            plow = np.maximum(lo[retained][:, bounded_ids], position_lo[b])
                            phigh = np.minimum(hi[retained][:, bounded_ids], position_hi[b])
                            pgaps = (plow-phigh)/speed[bounded_ids]
                            maximum_position_gaps = np.max(pgaps, axis=1)
                            k = int(np.argmin(maximum_position_gaps))
                            if maximum_position_gaps[k] < best_position_gap:
                                best_position_gap = float(maximum_position_gaps[k])
                                j = int(np.argmax(pgaps[k]))
                                coordinate = int(bounded_ids[j])
                                row = int(retained[k])
                                c = int(cs[selected[row]])
                                position_witness = dict(left_state=int(ids[i-1][a]),
                                    middle_state=int(ids[i][b]), right_state=int(ids[i+1][c]),
                                    coordinate=coordinate, maximum_gap_ratio=best_position_gap,
                                    shared_velocity_interval=[float(lo[row, coordinate]), float(hi[row, coordinate])],
                                    position_velocity_interval=[float(position_lo[b, j]), float(position_hi[b, j])],
                                    signed_gap=float(plow[k, j]-phigh[k, j]),
                                    position=float(poses[i][b, coordinate]),
                                    lower_limit=float(limits.lower[coordinate]),
                                    upper_limit=float(limits.upper[coordinate]),
                                    speed_limit=float(speed[coordinate]))
                            keep[selected[retained]] &= maximum_position_gaps <= 64.*np.finfo(float).eps
                passing = cs[keep]
                possible += len(passing)
                if len(passing):
                    supported_left[a, b] = True
                    supported_right[b, passing] = True
                    if reachable[a, b]:
                        fresh = passing[~next_reachable[b, passing]]
                        back[b, fresh] = a
                        next_reachable[b, passing] = True
        outgoing_support[i-1] = supported_left
        incoming_support[i] = supported_right
        reachable = next_reachable
        if not reachable.any() and first_dead is None:
            first_dead = i+1
        back_layers.append(back)
        centres.append(dict(centre_layer=i, speed_possible_triples=int(speed_count),
            acceleration_possible_triples=int(possible),
            minimum_acceleration_ratio=best if witness is not None else None,
            best_triple=witness,
            classification=('speed_disconnected' if not speed_count else
                            'acceleration_disconnected' if not possible else 'necessary_conditions_pass')))
        if speed_capped:
            centres[-1].update(average_acceleration_possible_triples=int(average_possible),
                velocity_supported_triples=int(velocity_possible), best_velocity_triple=velocity_witness,
                additional_velocity_rejections=int(average_possible-velocity_possible),
                classification=('speed_disconnected' if not speed_count else
                    'acceleration_disconnected' if not average_possible else
                    'shared_velocity_disconnected' if not velocity_possible else 'necessary_conditions_pass'))
        if position_bounded:
            centres[-1].update(position_supported_triples=int(possible),
                additional_position_rejections=int(velocity_possible-possible),
                best_position_triple=position_witness)
            if velocity_possible and not possible:
                centres[-1]['classification'] = 'position_velocity_disconnected'
    path = []
    if len(layers) == 1 and counts[0]:
        path = [int(ids[0][0])]
    elif reachable is not None and reachable.any():
        a, b = map(int, np.argwhere(reachable)[0])
        compressed = [a, b]
        for back in reversed(back_layers):
            a, b = int(back[a, b]), a
            compressed.insert(0, a)
        path = [int(row[j]) for row, j in zip(ids, compressed)]
    for i, row in enumerate(boundaries):
        row['pairs_with_local_acceleration_predecessor'] = (
            int(incoming_support[i].sum()) if incoming_support[i] is not None else None)
        row['pairs_with_local_acceleration_successor'] = (
            int(outgoing_support[i].sum()) if outgoing_support[i] is not None else None)
    report = dict(schema='hand-anchor-continuity/v1', boundaries=boundaries, centres=centres,
        first_disconnected_layer=first_dead, necessary_condition_path=path,
        conservative_triples_requested=requested, max_triples=int(max_triples),
        interpolant_independent=True, zero_endpoint_derivatives_assumed=False,
        static_mask_reused=True, structural_gates_revalidated=True, held_ownership_retained=True,
        sufficient_for_motion=False, transition_geometry_checked=False,
        continuous_geometry_certified=False, performance_accepted=False)
    if speed_capped:
        report.update(schema='hand-speed-capped-continuity/v1', speed_capped_velocity_support=True,
            scalar_intervals_exact_in_relaxation=True, velocity_trajectory_consistency_checked=False,
            velocity_gap_tolerance_in_speed_units=64.*np.finfo(float).eps)
    if position_bounded:
        report.update(schema='hand-position-bounded-continuity/v1',
            position_bounded_coordinates=list(bounded), position_envelope_necessary_only=True,
            endpoint_velocity_coupling_checked=False)
    return report
