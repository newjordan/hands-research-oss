"""Opt-in fixed-role entry/hold path, including exact temporal policy edges.

Nominal frozen-float/exact-real native proxies ONLY. No production admission,
physical note-on model, uncertainty, full skin, or exterior splice certificate.
One source/pitch per digit for the whole path; substitutions are refused.
"""
import math

import numpy as np

from .interval_bundle import (OwnershipIntervals, ThumbIntervals, UpperKeyIntervals,
    KeybedIntervals, SelfIntervals, DepressionIntervals, KinematicIntervals)
from .interval_contact_mean import MeanContactIntervals
from .interval_path import _status


def policy_schedule(g, start, end, roles):
    """Constant open interiors plus explicit closed-permission boundary policies.

    Closed geometric classification of interiors uses the interior policy also
    at endpoints (conservative). Boundary singleton checks do not replace it.
    Duty ends are checked as departing closed contact, matching held-path scope.
    """
    if not all(math.isfinite(t) for t in (start, end)) or not start < end:
        raise ValueError('finite ordered interval required')
    roles = tuple(tuple(r) for r in roles)
    if (not roles or any(len(r) != 2 for r in roles) or
            any(type(s) is not int or type(f) is not int or
                s not in g.by_id or not 0 <= f < 5 for s, f in roles) or
            len({s for s, _ in roles}) != len(roles) or
            len({f for _, f in roles}) != len(roles) or
            len({g.by_id[s].pitch for s, _ in roles}) != len(roles)):
        raise ValueError('known globally distinct sources, digits and pitches required')
    needed = {d.source_id for d in g.duties if d.start <= end and d.end >= start}
    if not needed <= {s for s, _ in roles}:
        raise ValueError('missing source duty on closed requested interval')
    lead, tail = g.spec.attack_lead, g.spec.release_tail
    if not all(math.isfinite(t) and t >= 0 for t in (lead, tail)):
        raise ValueError('finite nonnegative permission windows required')
    edges = {float(start), float(end)}
    windows = []
    for s, f in roles:
        d = g.by_id[s]
        if not all(math.isfinite(t) for t in (d.start, d.end)) or not d.start < d.end:
            raise ValueError('finite ordered duty required')
        lo, hi = d.start-lead, d.end+tail
        if not math.isfinite(lo) or not math.isfinite(hi):
            raise ValueError('finite native permission edges required')
        windows.append((s, f, d, lo, hi))
        edges.update(t for t in (lo, d.start, d.end, hi) if start < t < end)
    def policy(a, b):
        allowed = [None]*5
        for s, f, d, lo, hi in windows:
            if lo <= a and b <= hi:
                allowed[f] = d.pitch
        active = [(s, f) for s, f, d, _, _ in windows if d.start <= a and b <= d.end]
        return dict(allowed=allowed, active=active)
    edges = sorted(edges)
    return dict(cells=[dict(start=a, end=b, **policy(a,b)) for a,b in zip(edges,edges[1:])],
                boundaries=[dict(time=t, **policy(t,t)) for t in edges])


def certify_entry_path(g, times, roles, coordinates, velocities, accelerations, *,
                       max_depth=24, max_cells=8191):
    """Every original polynomial, temporal cell and policy singleton must pass.

    Budget is per subgrade, never a global success allowance. Kinematics are
    checked on original (unrestricted) quintics with original frozen duration.
    Event restriction never refits jets. No unknown leaf counts as a pass.
    """
    ts = np.asarray(times, float)
    arrays = [np.asarray(x, float) for x in (coordinates, velocities, accelerations)]
    n = len(g.limits.lower)
    if (ts.ndim != 1 or len(ts) < 2 or not np.isfinite(ts).all() or
            not np.all(np.diff(ts) > 0) or
            any(x.shape != (len(ts), n) or not np.isfinite(x).all() for x in arrays)):
        raise ValueError('finite ordered complete knot jets required')
    if (type(max_depth) is not int or not 0 <= max_depth <= 40 or
            type(max_cells) is not int or max_cells < 1):
        raise ValueError('bounded finite classification budget required')
    q, v, a = arrays
    if (any(row[:3].tobytes() != q[0,:3].tobytes() for row in q) or
            np.any(v[:,:3] != 0) or np.any(a[:,:3] != 0)):
        raise ValueError('bit-identical fixed wrist and zero wrist jets required')
    roles = tuple(tuple(r) for r in roles)
    schedule = policy_schedule(g, float(ts[0]), float(ts[-1]), roles)
    if {s for s, _ in roles} != {d.source_id for d in g.duties
                               if d.start <= ts[-1] and d.end >= ts[0]}:
        raise ValueError('exact complete closed-horizon source set required')
    contact = MeanContactIntervals(g.rig, g.rotation, g.keyboard)
    own = OwnershipIntervals(g.rig, g.rotation, g.keyboard)
    thumb = ThumbIntervals(g.rig, g.rotation, g.keyboard)
    upper = UpperKeyIntervals(g.rig, g.rotation, g.keyboard, g.piano)
    bed = KeybedIntervals(g.rig, g.rotation, g.keyboard, g.piano)
    dep = DepressionIntervals(g.rig, g.rotation, g.keyboard)
    self_ci = SelfIntervals(g.rig, g.rotation, g.keyboard)
    kin = KinematicIntervals(g.limits)
    budget = dict(max_depth=max_depth, max_cells=max_cells)
    def geometry(B, policy):
        checks = []
        def add(name, grade):
            checks.append(dict(name=name, **grade))
        near_black = any(g.piano.is_black(g.by_id[s].pitch) for s, _ in policy['active'])
        for s, f in policy['active']:
            p = g.by_id[s].pitch
            add(f'contact:{s}:{f}', contact.classify(B, f, p,
                g.piano.hitpad(p, f, near_black), g.spec.minimum_hold_depth,
                g.spec.contact_tolerance, **budget))
            add(f'ownership:{s}:{f}', own.classify(B, f, p, **budget))
        # Stronger than the active-only gate: keep the assigned thumb facing down
        # throughout entry, including the pre-permission part.
        if any(f == 0 for _, f in roles):
            add('thumb', thumb.classify(B, **budget))
        for f in range(5):
            add(f'upper:{f}', upper.classify(B, f, g.spec.environment_tolerance,
                                           allowed=policy['allowed'], **budget))
            add(f'bed:{f}', bed.classify(B, f, g.spec.environment_tolerance, **budget))
            add(f'depression:{f}', dep.classify(B, f,
                () if policy['allowed'][f] is None else (policy['allowed'][f],), **budget))
        for j in range(len(g.rig._skin_pairs)):
            add(f'self:{j}', self_ci.classify(B, j, g.spec.minimum_self_clearance, **budget))
        return dict(checks=checks, status=_status(checks),
                    evaluated_cells=sum(c['evaluated_cells'] for c in checks))
    segments = []
    for i, h in enumerate(np.diff(ts)):
        start, end = float(ts[i]), float(ts[i+1])
        B = contact.bernstein(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],float(h))
        temporal = policy_schedule(g, start, end, roles)
        cells = []
        for c in temporal['cells']:
            net = dep.restrict_time(B, start, end, c['start'], c['end'])
            cells.append(dict(**c, **geometry(net,c)))
        boundaries = []
        for b in temporal['boundaries']:
            u = (contact.s(b['time'])-contact.s(start))/(contact.s(end)-contact.s(start))
            point = []
            for row in B:
                while len(row) > 1:
                    row = [(1-u)*x+u*y for x,y in zip(row,row[1:])]
                point.append(row*6)
            boundaries.append(dict(**b, **geometry(point,b)))
        k = dict(name='kinematics', **kin.classify(B,float(h),**budget))
        all_parts = cells+boundaries+[k]
        segments.append(dict(index=i,start=start,end=end,duration=float(h),
            cells=cells,boundaries=boundaries,kinematics=k,status=_status(all_parts),
            evaluated_cells=sum(x['evaluated_cells'] for x in all_parts)))
    return dict(schema='native-proxy-entry-path/v1',status=_status(segments),
        segments=segments,schedule=schedule,roles=roles,
        evaluated_cells=sum(s['evaluated_cells'] for s in segments),
        c2_by_shared_knot_jets=True,contact_enclosure='mean_value',
        performance_accepted=False,native_roundoff_certified=False,
        exterior_splice_certified=False,physical_note_on_certified=False)
