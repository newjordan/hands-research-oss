"""Opt-in rigid-wrist approach proposals on an existing native candidate graph.

Unlike finger-only hover IK, a free-hand proposal translates a validated contact
shape vertically. It never translates a held hand. Proposals are not admissions:
all original state/transition gates must still be run by the caller.
"""
import math

import numpy as np

from .hand_potential import BudgetExceeded, Layer, State


def add_rigid_approaches(graph, *, horizon=.16, hover_heights=(.002, .006)):
    """Append contact-shape hover poses only at layers with no physical holds.

    No IK, altered limits or altered clock. Original states/features are exact
    prefixes. At least one genuinely contacting donor digit must be present;
    every such digit clears its undeformed source key by the requested height.
    All wrist x/y and joint angles remain identical to the donor. The graph's
    ordinary native geometry gate independently evaluates each proposal later.
    """
    from blockout.rig_qa import key_surface

    heights = tuple(hover_heights)
    if (not math.isfinite(horizon) or not 0. < horizon <= .5 or
            not 1 <= len(heights) <= 4 or len(set(heights)) != len(heights) or
            any(not math.isfinite(h) or not 0. < h <= .03 for h in heights)):
        raise ValueError('Finite horizon (0,.5] and one to four unique heights (0,.03] required')
    if getattr(graph, '_rigid_approaches_added', False):
        raise ValueError('Rigid approaches may only augment a graph once')
    original = graph.layers
    donors = []
    for j, layer in enumerate(original):
        for k, state in enumerate(layer.states):
            roles = tuple((sid, f) for sid, f in graph.roles[state.name]
                          if graph.by_id[sid].start <= layer.time <= graph.by_id[sid].end)
            if not roles or graph.geometry_reasons(layer.time, state.q, state.assignments,
                                                   graph.roles[state.name]):
                continue
            q = np.asarray(state.q, float)
            if np.any(q < graph.limits.lower) or np.any(q > graph.limits.upper):
                continue
            donors.append((j, k, state, roles))
    requests = []
    for i, layer in enumerate(original):
        # Inclusive end: never lift a source before its actual note-off.
        if any(d.start <= layer.time <= d.end for d in graph.duties):
            continue
        for j, k, state, roles in donors:
            if abs(original[j].time-layer.time) <= horizon:
                for height in heights:
                    requests.append((i, j, k, state, roles, height))
    counts = [len(l.states) for l in original]
    for i, *_ in requests:
        counts[i] += 1
    if (any(c > graph.budget.max_states_per_layer for c in counts) or
            sum(a*b for a, b in zip(counts, counts[1:])) > graph.budget.max_edges):
        raise BudgetExceeded('Rigid approach request exceeds state/edge budget; no pruning')
    additions, new_roles, proposals = [[] for _ in original], {}, []
    for i, j, k, donor, roles, height in requests:
        q = np.asarray(donor.q, float).copy()
        _, _, pads, _, _ = graph._geometry(q)
        shift = max(key_surface(graph.keyboard[graph.by_id[sid].pitch], pads[f, 1], 0.)
                    + height - pads[f, 2] for sid, f in roles)
        # Lifting is required; a nominal contact role is not enough.
        if shift <= 0.:
            continue
        q[2] += shift
        if np.any(q < graph.limits.lower) or np.any(q > graph.limits.upper):
            continue
        gains = np.ones(len(graph.rig.lo))
        for f in {f for _, f in roles}:
            gains[graph.rig.sl[f]:graph.rig.sl[f+1]] = .15
        comfort = float(np.mean(gains*((q[3:]-graph.rig.q_rest)/np.maximum(graph.rig.rng, 1e-6))**2))
        coupling = [(q[3+a+ch.i_dip]-ch.k_dip*q[3+a+ch.i_pip])/.2
                    for ch, a in zip(graph.rig.chains, graph.rig.sl[:-1]) if ch.k_dip]
        naturalness = float(np.mean(np.square(coupling))) if coupling else 0.
        name = f'rigid-approach:{i}:{j}:{k}:{height:.17g}'
        additions[i].append(State(name, tuple(q), (), comfort, naturalness))
        new_roles[name] = roles
        proposals.append(dict(layer=i, name=name, donor_layer=j, donor_state=k,
                              contact_roles=roles, hover_height=height, wrist_lift=float(shift)))
    graph.layers = tuple(Layer(l.time, l.states+tuple(a)) for l, a in zip(original, additions))
    graph.roles.update(new_roles)
    graph._rigid_approaches_added = True
    return dict(schema='rigid-hand-approaches/v1', requested=len(requests), added=len(proposals),
                proposals=proposals, source_times_changed=False, limits_changed=False,
                held_hand_translated=False, performance_accepted=False)
