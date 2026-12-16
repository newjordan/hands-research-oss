"""Opt-in two-sided, contact-preserving preparation proposals.

A shared wrist/contact shape is solved for adjacent source duties. The old
contact digit is immutable; only the next digit moves. Copies at nearby anchors
have the next digit hovering before its attack. These are candidates, never
trajectory admissions or a claim about complete skin/expressive naturalness.
"""
import math

import numpy as np

from .hand_potential import BudgetExceeded, Layer, State


def adjacent_handoffs(duties):
    """Unambiguous single-note, different-pitch, exact note-off/on handoffs."""
    duties = tuple(duties)
    return tuple((a, b) for a in duties for b in duties
                 if a.end == b.start and a.pitch != b.pitch
                 and sum(d.start == b.start for d in duties) == 1
                 and sum(d.end == a.end for d in duties) == 1)


def add_pair_preparations(graph, *, horizon=.16, hover_heights=(.002, .006), source_pairs=None):
    """Append candidates sharing a locked old contact and a new contact digit.

    Original native attack states only are donors (not earlier augmentations).
    A target finger must respect keyboard ordering. Wrist and all other digits
    are bit-exact locks. A combined-contact solve supplies a common shape on
    both sides; a second solve raises only the new digit before its attack.
    Only layers covered by the pair's physical source roles are proposed, and
    every physical source must be present. Native geometry is still rerun by
    graph.solve(). Budget preflight is conservative and transactional.
    """
    from blockout.rig_qa import key_surface, pad_on_key

    heights = tuple(hover_heights)
    if (not math.isfinite(horizon) or not 0. < horizon <= .5 or
            not 1 <= len(heights) <= 4 or len(set(heights)) != len(heights) or
            any(not math.isfinite(h) or not 0. < h <= .03 for h in heights)):
        raise ValueError('Finite horizon (0,.5] and one to four unique heights (0,.03] required')
    if getattr(graph, '_pair_preparations_added', False):
        raise ValueError('Pair preparation may only augment a graph once')
    pairs = adjacent_handoffs(graph.duties)
    if source_pairs is not None:
        requested_pairs = tuple(tuple(p) for p in source_pairs)
        allowed = {(a.source_id, b.source_id) for a, b in pairs}
        if (not requested_pairs or len(set(requested_pairs)) != len(requested_pairs)
                or any(p not in allowed for p in requested_pairs)):
            raise ValueError('Explicit source pairs must be unique adjacent handoffs')
        pairs = tuple((a, b) for a, b in pairs if (a.source_id, b.source_id) in requested_pairs)
    original = graph.layers
    requests = []
    for old, new in pairs:
        for j, layer in enumerate(original):
            if layer.time != old.start:
                continue
            targets = tuple(i for i, l in enumerate(original)
                            if abs(l.time-new.start) <= horizon
                            and old.start <= l.time <= new.end
                            and all(d.source_id in (old.source_id, new.source_id)
                                    for d in graph.duties if d.start <= l.time <= d.end))
            if not targets:
                continue
            for k, donor in enumerate(layer.states):
                if donor.name != f'{layer.time:.17g}:{k}':
                    continue
                mapping = dict(donor.assignments)
                if set(mapping) != {old.source_id}:
                    continue
                if graph.geometry_reasons(layer.time, donor.q, donor.assignments, graph.roles[donor.name]):
                    continue
                q = np.asarray(donor.q)
                if np.any(q < graph.limits.lower) or np.any(q > graph.limits.upper):
                    continue
                finger = mapping[old.source_id]
                for next_finger in range(5):
                    if (next_finger-finger)*(new.pitch-old.pitch)*(1 if graph.side == 'R' else -1) <= 0:
                        continue
                    requests.append((old, new, j, k, donor, finger, next_finger, targets))
    counts = [len(l.states) for l in original]
    solves = 0
    for old, new, j, k, donor, finger, next_finger, targets in requests:
        solves += 1 + 2*len(heights)
        for i in targets:
            counts[i] += 1 if original[i].time == new.start else len(heights)
    if (any(c > graph.budget.max_states_per_layer for c in counts) or
            sum(a*b for a, b in zip(counts, counts[1:])) > graph.budget.max_edges or
            graph.solve_count+solves > graph.spec.max_solves):
        raise BudgetExceeded('Pair preparation exceeds declared solve/state/edge budget; no pruning')
    additions, roles_added, proposals, attempts = [[] for _ in original], {}, [], []
    actual_solves = 0
    for serial, (old, new, j, k, donor, finger, next_finger, targets) in enumerate(requests):
        roles = ((old.source_id, finger), (new.source_id, next_finger))
        keys = [old.pitch if f == finger else new.pitch if f == next_finger else None for f in range(5)]
        depth = {old.pitch: graph.spec.target_depth, new.pitch: graph.spec.target_depth}
        env = graph.piano._key_env(depth, [p is not None for p in keys], rig=graph.rig, pressing_keys=keys)
        point = graph.piano.contact(new.pitch, graph.piano.is_black(old.pitch) or graph.piano.is_black(new.pitch), next_finger)
        point[2] = key_surface(graph.keyboard[new.pitch], point[1], graph.spec.target_depth)

        def solve_at(seed, target, moving=next_finger):
            nonlocal actual_solves
            aims, weights = [None]*5, [0.]*5
            aims[moving], weights[moving] = target, 20.
            x = graph.rig.solve_fingers(graph.rotation, np.r_[seed[:3], np.zeros(3), seed[3:]],
                aims, weights, env=env, iters=graph.spec.iterations,
                W=dict(fixed_fingers=tuple(f for f in range(5) if f != moving), comfort=9e-6, couple=5e-5, env=20.,
                       self_gap=.001, self_compliance=.001))
            q = np.r_[x[:3], x[6:]]
            frozen = list(range(3))
            for f in range(5):
                if f != moving:
                    frozen.extend(range(3+graph.rig.sl[f], 3+graph.rig.sl[f+1]))
            if not np.array_equal(q[frozen], np.asarray(seed)[frozen]):
                raise RuntimeError('Pair preparation moved a locked wrist or digit')
            actual_solves += 1
            return q

        q_contact = solve_at(np.asarray(donor.q), point)
        _, _, pads, _, _ = graph._geometry(q_contact)
        key = graph.keyboard[new.pitch]
        lo, hi = graph.piano.hitpad(new.pitch, next_finger,
                                    graph.piano.is_black(old.pitch) or graph.piano.is_black(new.pitch))
        pad = pads[next_finger]
        contact_ok = (pad_on_key(pad, key, graph.keyboard) and lo <= pad[1] <= hi
                      and key_surface(key, pad[1], 1.)-graph.spec.contact_tolerance <= pad[2]
                      <= key_surface(key, pad[1], graph.spec.minimum_hold_depth)+1e-9)
        attempts.append(dict(request=serial, donor_layer=j, donor_state=k,
                             old_source=old.source_id, new_source=new.source_id,
                             old_digit=finger, new_digit=next_finger, contact_target_met=bool(contact_ok)))
        if not contact_ok:
            continue
        variants = [('handoff', None, q_contact)]
        for height in heights:
            target = pads[next_finger].copy()
            floor = key_surface(key, target[1], 0.)+height
            target[2] = floor+.002
            q_hover = solve_at(q_contact, target)
            _, _, hpads, _, _ = graph._geometry(q_hover)
            if hpads[next_finger, 2] >= floor:
                variants.append(('prepare', height, q_hover))
            target = pads[finger].copy()
            old_key = graph.keyboard[old.pitch]
            floor = key_surface(old_key, target[1], 0.)+height
            target[2] = floor+.002
            q_release = solve_at(q_contact, target, moving=finger)
            _, _, rpads, _, _ = graph._geometry(q_release)
            if rpads[finger, 2] >= floor:
                variants.append(('release', height, q_release))
        for i in targets:
            time = original[i].time
            assignments = tuple((sid, f) for sid, f in roles if graph.by_id[sid].start <= time < graph.by_id[sid].end)
            phase = 'prepare' if time < new.start else 'release' if time > new.start else 'handoff'
            for variant, height, q in variants:
                if variant != phase:
                    continue
                gains = np.ones(len(graph.rig.lo))
                for f in (finger, next_finger):
                    gains[graph.rig.sl[f]:graph.rig.sl[f+1]] = .15
                comfort = float(np.mean(gains*((q[3:]-graph.rig.q_rest)/np.maximum(graph.rig.rng, 1e-6))**2))
                coupling = [(q[3+a+ch.i_dip]-ch.k_dip*q[3+a+ch.i_pip])/.2
                            for ch, a in zip(graph.rig.chains, graph.rig.sl[:-1]) if ch.k_dip]
                naturalness = float(np.mean(np.square(coupling))) if coupling else 0.
                name = f'pair-prep:{i}:{serial}:{phase}:{height}'
                additions[i].append(State(name, tuple(q), assignments, comfort, naturalness))
                roles_added[name] = roles
                proposals.append(dict(layer=i, name=name, request=serial, donor_layer=j, donor_state=k,
                                      old_source=old.source_id, new_source=new.source_id,
                                      old_digit=finger, new_digit=next_finger, hover_height=height, phase=phase))
    # Graph mutation is delayed until every proposal succeeds; source/limit objects stay untouched.
    graph.layers = tuple(Layer(l.time, l.states+tuple(a)) for l, a in zip(original, additions))
    graph.roles.update(roles_added)
    graph.solve_count += actual_solves
    graph._pair_preparations_added = True
    return dict(schema='paired-hand-preparations/v1', requested=len(requests), added=len(proposals),
                native_solves=actual_solves, conservative_solve_request=solves,
                attempts=attempts, proposals=proposals, source_times_changed=False,
                limits_changed=False, performance_accepted=False)
