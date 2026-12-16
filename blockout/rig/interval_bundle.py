"""Opt-in conjunction of native-proxy hard grades for a single held-role quintic.

This is NOT production actuation, a path splice, full-skin or performance admission.
Only fixed root orientation and CONSTANT unambiguous source-role windows are
supported. Refuse policy changes rather than extending a midpoint policy in time.
All limits/policies are supplied by the existing native graph. Never counts an
unresolved leaf as a pass. Uses the classifiers' frozen-float/exact-real scope.
"""
import math

import numpy as np

from .interval_contact import ContactIntervals
from .interval_ownership import OwnershipIntervals
from .interval_thumb import ThumbIntervals
from .interval_upper import UpperKeyIntervals
from .interval_keybed import KeybedIntervals
from .interval_self import SelfIntervals
from .interval_kinematics import KinematicIntervals
from .interval_depression import DepressionIntervals


def certify_quintic(g, start, end, roles, q0, q1, *, max_depth=24, max_cells=8191):
    """Rest-to-rest quintic; roles must all be held throughout [start,end].

    The caller owns the complete role declaration, as with NativeMatrix gates.
    Unassigned digits are still checked against ALL forbidden keys, upper/bed
    collision, and all native self pairs. A fixed wrist position is required
    here, removing moving-root proxy ambiguity. No exterior-jet promise.
    """
    if not all(math.isfinite(t) for t in (start, end)) or not start < end:
        raise ValueError('finite ordered original times required')
    roles = tuple(tuple(r) for r in roles)
    if (not roles or len(set(roles)) != len(roles) or
            len({f for _, f in roles}) != len(roles)):
        raise ValueError('nonempty unambiguous held roles required')
    allowed = [None]*5
    declared = {sid for sid, _ in roles}
    if declared != {d.source_id for d in g.duties
                    if d.start <= end and d.end >= start}:
        raise ValueError('exactly the source set active on the requested interval is required')
    for sid, f in roles:
        if sid not in g.by_id or type(f) is not int or not 0 <= f < 5:
            raise ValueError('known source identity and native digit required')
        d = g.by_id[sid]
        if not d.start <= start < end <= d.end:
            raise ValueError('this bundle only supports continuously held source roles')
        # The held condition implies the closed attack/release permission is
        # stable, including both exact endpoints. No temporal split is omitted.
        if not d.start-g.spec.attack_lead <= start < end <= d.end+g.spec.release_tail:
            raise ValueError('permission changes inside the requested quintic')
        if d.pitch in allowed:
            raise ValueError('duplicate pitch owners unsupported')
        allowed[f] = d.pitch
    q0, q1 = np.asarray(q0, float), np.asarray(q1, float)
    n = len(g.limits.lower)
    if (q0.shape != (n,) or q1.shape != (n,) or
            not np.isfinite(q0).all() or not np.isfinite(q1).all() or
            q0[:3].tobytes() != q1[:3].tobytes()):
        raise ValueError('finite complete endpoints and bit-identical fixed wrist required')
    budget = dict(max_depth=max_depth, max_cells=max_cells)
    h, z = end-start, np.zeros(n)
    contact = ContactIntervals(g.rig, g.rotation, g.keyboard)
    B = contact.bernstein(q0, z, z, q1, z, z, h)
    own = OwnershipIntervals(g.rig, g.rotation, g.keyboard)
    thumb = ThumbIntervals(g.rig, g.rotation, g.keyboard)
    upper = UpperKeyIntervals(g.rig, g.rotation, g.keyboard, g.piano)
    bed = KeybedIntervals(g.rig, g.rotation, g.keyboard, g.piano)
    self_ci = SelfIntervals(g.rig, g.rotation, g.keyboard)
    dep = DepressionIntervals(g.rig, g.rotation, g.keyboard)
    kin = KinematicIntervals(g.limits)
    checks = []
    def add(name, grade):
        checks.append(dict(name=name, **grade))
    near_black = any(g.piano.is_black(g.by_id[sid].pitch) for sid, _ in roles)
    for sid, f in roles:
        pitch = g.by_id[sid].pitch
        add(f'contact:{sid}:{f}', contact.classify(B, f, pitch,
            g.piano.hitpad(pitch, f, near_black), g.spec.minimum_hold_depth,
            g.spec.contact_tolerance, **budget))
        add(f'ownership:{sid}:{f}', own.classify(B, f, pitch, **budget))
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
    add('kinematics', kin.classify(B, h, **budget))
    status = ('witnessed_violation' if any(c['status'] == 'witnessed_violation' for c in checks)
              else 'unresolved' if any(c['status'] != 'certified' for c in checks)
              else 'certified')
    return dict(schema='native-proxy-quintic-bundle/v1', status=status,
                start=start, end=end, duration=h, roles=roles, allowed=allowed,
                checks=checks, evaluated_cells=sum(c['evaluated_cells'] for c in checks),
                performance_accepted=False, native_roundoff_certified=False)
