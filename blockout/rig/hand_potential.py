"""Finite hand-state potentials and exact layered shortest paths (opt-in).

Hard gates never participate in weighted tradeoffs. Optimality and no-path
results apply ONLY to the supplied finite candidates and quintic primitives.
Geometry callbacks inspect declared sites; they do not certify continuous skin,
forces, human comfort, naturalness, or a complete performance.
"""
from collections import Counter
from dataclasses import dataclass
import math
from numbers import Integral

import numpy as np


class BudgetExceeded(ValueError):
    """The requested matrix exceeds a declared budget; nothing was pruned."""


@dataclass(frozen=True)
class Duty:
    source_id: int
    pitch: int
    start: float
    end: float


@dataclass(frozen=True)
class State:
    name: str
    q: tuple
    assignments: tuple = ()  # (immutable source_id, zero-based digit)
    comfort: float = 0.
    naturalness: float = 0.


@dataclass(frozen=True)
class Layer:
    time: float
    states: tuple


@dataclass(frozen=True)
class Limits:
    lower: tuple
    upper: tuple
    speed: tuple
    acceleration: tuple
    # If supplied, the first three pose coordinates are wrist translation (m).
    root_speed: float | None = None
    root_acceleration: float | None = None


@dataclass(frozen=True)
class Weights:
    comfort: float = 1.
    naturalness: float = 1.
    timing: float = 1.


@dataclass(frozen=True)
class Budget:
    max_layers: int = 256
    max_states_per_layer: int = 256
    max_edges: int = 1_000_000
    max_samples: int = 33
    max_dimensions: int = 128


@dataclass(frozen=True)
class MatrixResult:
    status: str
    path: tuple
    total_cost: float | None
    state_costs: tuple
    transitions: tuple
    rejections: dict
    dead_layer: int | None
    candidate_states: int
    candidate_edges: int
    geometry_samples_per_edge: int
    state_geometry_checked: bool
    transition_geometry_checked: bool
    optimal_within_candidates: bool = True
    continuous_geometry_certified: bool = False
    performance_accepted: bool = False
    reachability: dict | None = None


def quintic(u):
    """Rest-to-rest C2 primitive: zero endpoint velocity AND acceleration."""
    u = np.asarray(u, dtype=float)
    if not np.isfinite(u).all() or np.any(u < 0.) or np.any(u > 1.):
        raise ValueError('Quintic parameter must lie in [0, 1]')
    return u**3 * (10. + u * (-15. + 6.*u))


def _positive(value, name, *, zero=False):
    if (not np.isscalar(value) or isinstance(value, (bool, str)) or
            not math.isfinite(value) or value < 0. or (not zero and value == 0.)):
        raise ValueError(f'Finite {"nonnegative" if zero else "positive"} {name} required')


def _integer(value):
    return isinstance(value, Integral) and not isinstance(value, bool)


def _reasons(value):
    # False/None/NaN or an unstructured number is NOT an approval receipt.
    if not isinstance(value, (tuple, list)) or any(not isinstance(v, str) or not v for v in value):
        raise ValueError('A gate must return a sequence of nonempty reason strings (empty means pass)')
    return tuple(value)


def _active(duties, time):
    return tuple(d for d in duties if d.start <= time < d.end)


def _assignment_failures(state, active):
    assigned = dict(state.assignments)
    if set(assigned) != {d.source_id for d in active}:
        return ('source duty coverage',)
    by_finger, by_pitch = {}, {}
    for d in active:
        finger = assigned[d.source_id]
        by_finger.setdefault(finger, set()).add(d.pitch)
        by_pitch.setdefault(d.pitch, []).append((d, finger))
    reasons = []
    if any(len(ps) > 1 for ps in by_finger.values()):
        reasons.append('finger occupancy')
    for rows in by_pitch.values():
        if len({d.start for d, _ in rows}) > 1:
            reasons.append('overlapping reattack')
        if len({f for _, f in rows}) > 1:
            reasons.append('shared key has multiple fingers')
    return tuple(reasons)


def _readonly(array):
    array.setflags(write=False)
    return array


def _speed_reachability(layers, duties, poses, unary, speed, root_speed):
    """Necessary endpoint-displacement bounds, independent of interpolant.

    Called ONLY after solve_matrix validates clocks, poses and source coverage.
    A ratio > 1 rules out every differentiable speed-limited curve between these
    endpoints. A ratio <= 1 is NOT admission: acceleration, contact, collisions
    and simultaneous attainability of bounds remain unchecked. Unary-infinite
    states and held-finger changes stay excluded. The minimax path is only a
    lower-bound witness, never an exported performance.
    """
    costs = np.where(np.isfinite(unary[0]), 0., np.inf)
    first_dead = 0 if not np.isfinite(costs).any() else None
    reachable = np.isfinite(costs)
    backs, boundaries = [], []
    for i, (left, right) in enumerate(zip(layers, layers[1:])):
        dt = right.time-left.time
        held = {d.source_id for d in duties if d.start <= left.time and d.end > right.time}
        pair_cost = np.full((len(left.states), len(right.states)), np.inf)
        best, witness = math.inf, None
        for a, source in enumerate(left.states):
            if not np.isfinite(unary[i][a]):
                continue
            before = dict(source.assignments)
            for b, target in enumerate(right.states):
                if not np.isfinite(unary[i+1][b]):
                    continue
                after = dict(target.assignments)
                if any(before[sid] != after[sid] for sid in held):
                    continue
                delta = np.abs(poses[i+1][b]-poses[i][a])
                joint_time = delta/speed
                k = int(np.argmax(joint_time))
                required = float(joint_time[k])
                metric = 'coordinate speed'
                if root_speed is not None:
                    root_time = float(np.linalg.norm(delta[:3])/root_speed)
                    if root_time > required:
                        required, metric, k = root_time, 'Euclidean wrist speed', None
                ratio = required/dt
                pair_cost[a, b] = ratio
                if ratio < best:
                    best = ratio
                    witness = dict(left_state=a, right_state=b, metric=metric,
                                   coordinate=k, required_seconds=required,
                                   available_seconds=dt,
                                   coordinate_displacement=float(delta[k]) if k is not None else None)
        next_reachable = (np.any(reachable[:, None] & (pair_cost <= 1.), axis=0)
                          if len(reachable) else np.zeros(len(right.states), dtype=bool))
        if first_dead is None and not next_reachable.any():
            first_dead = i+1
        reachable = next_reachable
        candidates = np.maximum(costs[:, None], pair_cost)
        if len(costs):
            back = np.argmin(candidates, axis=0)
            costs = candidates[back, np.arange(len(right.states))]
        else:
            back = np.zeros(len(right.states), dtype=int)
            costs = np.full(len(right.states), np.inf)
        backs.append(back)
        boundaries.append(dict(left_layer=i, right_layer=i+1,
                               minimum_speed_ratio=best if math.isfinite(best) else None,
                               compatible_pairs=int(np.isfinite(pair_cost).sum()),
                               speed_possible_pairs=int(np.count_nonzero(pair_cost <= 1.)),
                               best_pair=witness))
    path, minimum = (), None
    if np.isfinite(costs).any():
        k = int(np.argmin(costs)); minimum = float(costs[k]); selected = [k]
        for back in reversed(backs):
            k = int(back[k]); selected.append(k)
        path = tuple(reversed(selected))
    return dict(schema='endpoint-speed-reachability/v1',
                minimum_uniform_speed_scale_lower_bound=minimum,
                lower_bound_path=path, first_speed_disconnected_layer=first_dead,
                boundaries=boundaries, interpolant_independent=True,
                static_gates_retained=True, held_ownership_retained=True,
                acceleration_checked=False, transition_geometry_checked=False,
                performance_accepted=False)


def solve_matrix(layers, duties, limits, *, weights=Weights(), budget=Budget(),
                 samples=9, state_gate=None, transition_gate=None):
    """Materialize unary potentials and adjacent transition matrices, then DP.

    State callback: (layer, state, active_duties) -> rejection strings.
    Edge callback: (left_state, right_state, time, q, active_assignments) -> reasons.
    Every endpoint and `samples-2` interior sites are tested on each admissible
    edge. Pose arrays passed to callbacks are read-only. Exceptions abort rather
    than turning unknown geometry into a pass. All source boundaries inside the
    graph domain must be explicit layers, so short duties cannot disappear.
    """
    layers, duties = tuple(layers), tuple(duties)
    for name, value in vars(budget).items():
        if not _integer(value) or value < 1:
            raise ValueError(f'Positive integer budget {name} required')
    if not layers:
        raise ValueError('At least one time layer is required')
    if not _integer(samples) or samples < 3:
        raise ValueError('At least three integer transition samples required')
    edges = sum(len(a.states)*len(b.states) for a, b in zip(layers, layers[1:]))
    if (len(layers) > budget.max_layers or samples > budget.max_samples or
            any(len(l.states) > budget.max_states_per_layer for l in layers) or edges > budget.max_edges):
        raise BudgetExceeded('Matrix request exceeds declared layer/state/edge/sample budget; no pruning')
    arrays = tuple(np.asarray(getattr(limits, name), dtype=float)
                   for name in ('lower', 'upper', 'speed', 'acceleration'))
    lo, hi, speed, acceleration = arrays
    if (lo.ndim != 1 or not len(lo) or any(a.shape != lo.shape or not np.isfinite(a).all() for a in arrays)
            or np.any(lo > hi) or np.any(speed <= 0.) or np.any(acceleration <= 0.)):
        raise ValueError('Finite matching pose bounds and positive speed/acceleration arrays required')
    if len(lo) > budget.max_dimensions:
        raise BudgetExceeded('Pose dimension budget exceeded')
    for name in ('root_speed', 'root_acceleration'):
        value = getattr(limits, name)
        if value is not None:
            _positive(value, name)
            if len(lo) < 3:
                raise ValueError('Wrist limits require three translation coordinates')
    for name, value in vars(weights).items():
        _positive(value, name, zero=True)
    times = np.asarray([l.time for l in layers], float)
    if not np.isfinite(times).all() or np.any(np.diff(times) <= 0.):
        raise ValueError('Layer clock must be finite and strictly increasing')
    ids = set()
    for d in duties:
        if (not _integer(d.source_id) or d.source_id < 0 or d.source_id in ids or
                not _integer(d.pitch) or not 0 <= d.pitch <= 127 or
                not math.isfinite(d.start) or not math.isfinite(d.end) or d.end <= d.start):
            raise ValueError('Unique integer source identity, MIDI pitch, and finite positive duty required')
        ids.add(d.source_id)
        for t in (d.start, d.end):
            if times[0] < t < times[-1] and t not in times:
                raise ValueError('Every source duty boundary inside the domain must be a layer')
    poses = []
    for layer in layers:
        names, row = set(), []
        for state in layer.states:
            q = np.array(state.q, dtype=float)
            if q.shape != lo.shape or not np.isfinite(q).all():
                raise ValueError('Every candidate must have a finite matching pose vector')
            if not isinstance(state.name, str) or not state.name or state.name in names:
                raise ValueError('Unique nonempty state names per layer required')
            names.add(state.name)
            _positive(state.comfort, 'comfort feature', zero=True)
            _positive(state.naturalness, 'naturalness feature', zero=True)
            seen = set()
            for sid, finger in state.assignments:
                if (not _integer(sid) or sid not in ids or sid in seen or
                        not _integer(finger) or not 0 <= finger < 5):
                    raise ValueError('Assignments require unique known source IDs and digits 0..4')
                seen.add(sid)
            row.append(_readonly(q))
        poses.append(row)
    rejections = Counter()
    unary = []
    for layer, row in zip(layers, poses):
        costs = np.full(len(row), np.inf)
        active = _active(duties, layer.time)
        for j, (state, q) in enumerate(zip(layer.states, row)):
            reasons = list(_assignment_failures(state, active))
            if np.any(q < lo) or np.any(q > hi):
                reasons.append('joint bounds')
            if not reasons and state_gate is not None:
                reasons.extend(_reasons(state_gate(layer, state, active)))
            if reasons:
                rejections.update(set(reasons))
            else:
                costs[j] = weights.comfort*state.comfort + weights.naturalness*state.naturalness
                if not math.isfinite(costs[j]):
                    raise ValueError('Weighted state feature overflow')
        unary.append(_readonly(costs))
    reachability = _speed_reachability(layers, duties, poses, unary, speed, limits.root_speed)
    transitions = []
    peak_acceleration = 10./math.sqrt(3.)
    sites = np.linspace(0., 1., samples)
    for i, (left, right) in enumerate(zip(layers, layers[1:])):
        matrix = np.full((len(left.states), len(right.states)), np.inf)
        dt = right.time-left.time
        for a, source in enumerate(left.states):
            if not np.isfinite(unary[i][a]):
                continue
            before = dict(source.assignments)
            for b, target in enumerate(right.states):
                if not np.isfinite(unary[i+1][b]):
                    continue
                after = dict(target.assignments)
                held = {d.source_id for d in duties if d.start <= left.time and d.end > right.time}
                reasons = []
                if any(before[sid] != after[sid] for sid in held):
                    reasons.append('held finger reassignment')
                delta = poses[i+1][b]-poses[i][a]
                velocity = 1.875*np.abs(delta)/dt
                accel = peak_acceleration*np.abs(delta)/(dt*dt)
                if np.any(velocity > speed):
                    reasons.append('speed limit')
                if np.any(accel > acceleration):
                    reasons.append('acceleration limit')
                if limits.root_speed is not None and 1.875*np.linalg.norm(delta[:3])/dt > limits.root_speed:
                    reasons.append('wrist speed limit')
                if (limits.root_acceleration is not None and
                        peak_acceleration*np.linalg.norm(delta[:3])/(dt*dt) > limits.root_acceleration):
                    reasons.append('wrist acceleration limit')
                if not reasons and transition_gate is not None:
                    for u in sites:
                        time = left.time+float(u)*dt
                        if u == 1.:
                            time = right.time
                        active = _active(duties, time)
                        assignment = tuple((d.source_id, (after if d.start > left.time else before)[d.source_id])
                                           for d in active)
                        q = _readonly(poses[i][a]+float(quintic(u))*delta)
                        reasons.extend(_reasons(transition_gate(source, target, time, q, assignment)))
                        if reasons:
                            break
                if reasons:
                    rejections.update(set(reasons))
                else:
                    cost = weights.timing*float(np.mean((velocity/speed)**2 + (accel/acceleration)**2))
                    if not math.isfinite(cost):
                        raise ValueError('Transition feature overflow')
                    matrix[a, b] = cost
        transitions.append(_readonly(matrix))
    # Exact shortest path in the finite DAG, no beam/greedy fallback.
    costs = unary[0].copy()
    dead = 0 if not np.isfinite(costs).any() else None
    backs = []
    for i, matrix in enumerate(transitions):
        candidates = costs[:, None]+matrix
        if len(costs):
            back = np.argmin(candidates, axis=0)
            costs = candidates[back, np.arange(len(back))]+unary[i+1]
        else:
            back = np.zeros(len(unary[i+1]), dtype=int)
            costs = np.full(len(back), np.inf)
        backs.append(back)
        if dead is None and not np.isfinite(costs).any():
            dead = i+1
    found = bool(np.isfinite(costs).any())
    path, total = (), None
    if found:
        k = int(np.argmin(costs)); total = float(costs[k]); selected = [k]
        for back in reversed(backs):
            k = int(back[k]); selected.append(k)
        path = tuple(reversed(selected))
    return MatrixResult('path_found' if found else 'no_path_within_candidates', path, total,
                        tuple(unary), tuple(transitions), dict(rejections), dead,
                        sum(len(l.states) for l in layers), edges,
                        samples if transition_gate is not None else 0,
                        state_gate is not None, transition_gate is not None,
                        reachability=reachability)
