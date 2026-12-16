"""Opt-in C2 held-role path certificate, with nonzero shared endpoint jets.

Fixed root pose only. Same nominal native-proxy gates as interval_bundle; no
production hooks, uncertainty guarantee, exterior splice, or grace admission.
One knot array owns each shared jet, so no tolerance-based join is accepted.
"""
import math

import numpy as np

from .interval_bundle import (ContactIntervals, OwnershipIntervals, ThumbIntervals,
    UpperKeyIntervals, KeybedIntervals, SelfIntervals, DepressionIntervals,
    KinematicIntervals)


def certify_path(g, times, roles, coordinates, velocities, accelerations, *,
                 max_depth=24, max_cells=8191, contact_method='natural'):
    """Certify every complete quintic and its exact C2 joins, or fail closed.

    max_cells is PER SUBGRADE per segment, not a global budget. Input binary64
    knots/jets/durations are frozen as exact reals, as in constituent classifiers.
    The representable difference times[i+1]-times[i] is the frozen duration.
    """
    if contact_method not in ('natural', 'mean_value'):
        raise ValueError('known opt-in contact enclosure required')
    ts = np.asarray(times, float)
    arrays = [np.asarray(x, float) for x in
              (coordinates, velocities, accelerations)]
    n = len(g.limits.lower)
    if (ts.ndim != 1 or len(ts) < 2 or not np.isfinite(ts).all() or
            not np.all(np.diff(ts) > 0) or
            any(x.shape != (len(ts), n) or not np.isfinite(x).all() for x in arrays)):
        raise ValueError('finite ordered times and complete finite knot jets required')
    if (type(max_depth) is not int or not 0 <= max_depth <= 40 or
            type(max_cells) is not int or max_cells < 1):
        raise ValueError('valid finite subdivision budgets required')
    q, v, a = arrays
    if (any(row[:3].tobytes() != q[0, :3].tobytes() for row in q) or
            np.any(v[:, :3] != 0) or np.any(a[:, :3] != 0)):
        raise ValueError('fixed wrist pose and zero wrist jets required')
    roles = tuple(tuple(r) for r in roles)
    if (not roles or any(len(r) != 2 for r in roles) or
            any(type(s) is not int or type(f) is not int or not 0 <= f < 5
                for s, f in roles) or
            len({s for s, _ in roles}) != len(roles) or
            len({f for _, f in roles}) != len(roles)):
        raise ValueError('nonempty distinct source/digit roles required')
    declared = {s for s, _ in roles}
    if declared != {d.source_id for d in g.duties
                    if d.start <= ts[-1] and d.end >= ts[0]}:
        raise ValueError('complete closed-interval source set required')
    if any(s not in g.by_id or not g.by_id[s].start <= ts[0] < ts[-1] <= g.by_id[s].end
           for s, _ in roles):
        raise ValueError('only continuously held roles supported')
    allowed = [None]*5
    for s, f in roles:
        p = g.by_id[s].pitch
        if p in allowed:
            raise ValueError('duplicate pitch owners unsupported')
        allowed[f] = p
    if contact_method == 'mean_value':
        from .interval_contact_mean import MeanContactIntervals
        contact = MeanContactIntervals(g.rig, g.rotation, g.keyboard)
    else:
        contact = ContactIntervals(g.rig, g.rotation, g.keyboard)
    own = OwnershipIntervals(g.rig, g.rotation, g.keyboard)
    thumb = ThumbIntervals(g.rig, g.rotation, g.keyboard)
    upper = UpperKeyIntervals(g.rig, g.rotation, g.keyboard, g.piano)
    bed = KeybedIntervals(g.rig, g.rotation, g.keyboard, g.piano)
    dep = DepressionIntervals(g.rig, g.rotation, g.keyboard)
    self_ci = SelfIntervals(g.rig, g.rotation, g.keyboard)
    kin = KinematicIntervals(g.limits)
    budget = dict(max_depth=max_depth, max_cells=max_cells)
    near_black = any(g.piano.is_black(g.by_id[s].pitch) for s, _ in roles)
    segments = []
    for i, h in enumerate(np.diff(ts)):
        B = contact.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(h))
        checks = []
        def add(name, grade):
            checks.append(dict(name=name, **grade))
        for s, f in roles:
            p = g.by_id[s].pitch
            add(f'contact:{s}:{f}', contact.classify(B, f, p,
                g.piano.hitpad(p, f, near_black), g.spec.minimum_hold_depth,
                g.spec.contact_tolerance, **budget))
            add(f'ownership:{s}:{f}', own.classify(B, f, p, **budget))
        if any(f == 0 for _, f in roles):
            add('thumb', thumb.classify(B, **budget))
        for f in range(5):
            add(f'upper:{f}', upper.classify(B, f, g.spec.environment_tolerance,
                                           allowed=allowed, **budget))
            add(f'bed:{f}', bed.classify(B, f, g.spec.environment_tolerance, **budget))
            add(f'depression:{f}', dep.classify(B, f,
                set() if allowed[f] is None else {allowed[f]}, **budget))
        for j in range(len(g.rig._skin_pairs)):
            add(f'self:{j}', self_ci.classify(B, j, g.spec.minimum_self_clearance, **budget))
        add('kinematics', kin.classify(B, float(h), **budget))
        segments.append(dict(index=i, start=float(ts[i]), end=float(ts[i+1]),
            duration=float(h), checks=checks, status=_status(checks),
            evaluated_cells=sum(c['evaluated_cells'] for c in checks)))
    result = dict(schema='native-proxy-c2-held-path/v1', status=_status(segments),
        segments=segments, roles=roles, allowed=allowed,
        evaluated_cells=sum(s['evaluated_cells'] for s in segments),
        c2_by_shared_knot_jets=True, exterior_splice_certified=False,
        performance_accepted=False, native_roundoff_certified=False)
    if contact_method != 'natural':
        result['contact_enclosure'] = contact_method
    return result


def _status(grades):
    return ('witnessed_violation' if any(c['status'] == 'witnessed_violation' for c in grades)
            else 'unresolved' if any(c['status'] != 'certified' for c in grades)
            else 'certified')
