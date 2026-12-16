"""Opt-in duty-guarded free-digit relaxation seed, not a playback filter.

Other digits may be playing. Original duties INCLUDING approach/attack/release
must be supplied by the caller; emitted activation alone is insufficient.
No collision, naturalness, source-join or force guarantee follows from this seed.
"""
import copy
import numpy as np


def relax_free_digit_seed(rig, frame, *, digit, alpha, protected_duties):
    """Convexly relax one unassigned digit toward existing calibrated rest.

    Unknown original ownership protects the entire hand (fail closed). Root,
    all other joint coordinates, activation, keys, timestamps and body are exact.
    alpha=0 returns the original frame exactly, without re-running FK.
    """
    if type(digit) is not int or not 1 <= digit <= 5:
        raise ValueError('Integer digit 1..5 required')
    if not np.isscalar(alpha) or not np.isfinite(alpha) or not 0 <= alpha <= 1:
        raise ValueError('Finite convex relaxation fraction required')
    if protected_duties is None:
        raise ValueError('Explicit original approach/attack/hold/release duties required')
    for duty in protected_duties:
        if not isinstance(duty, dict):
            raise ValueError('Original duty must identify a native digit')
        owner = duty.get('digit')
        if type(owner) is not int or not 1 <= owner <= 5 or owner == digit:
            raise ValueError('Original selected/ambiguous digit duty must be retained')
    h = frame['hands'][rig.side]
    activity = np.asarray(h['activation'], float)
    if (activity.shape != (5,) or not np.isfinite(activity).all()
            or activity[digit-1] != 0 or len(h['assigned_keys']) != 5
            or h['assigned_keys'][digit-1] is not None):
        raise ValueError('Selected digit must be inactive and unassigned')
    q = np.asarray([h['angles'][b][d] for c in rig.chains for b, d, *_ in c.dofs], float)
    root = np.asarray(h['root']['pos'], float)
    wrist = np.asarray(h['wrist'], float)
    R = np.asarray(h['root']['rot'], float)
    if (root.shape != (3,) or wrist.shape != (3,) or R.shape != (3, 3)
            or not all(np.isfinite(a).all() for a in (root, wrist, R, q, rig.q_rest))
            or np.max(abs(root-wrist)) > 1e-9 or np.max(abs(R.T@R-np.eye(3))) > 1e-5
            or abs(np.linalg.det(R)-1) > 1e-5
            or np.any(q < rig.lo-1e-10) or np.any(q > rig.hi+1e-10)
            or np.any(rig.q_rest < rig.lo) or np.any(rig.q_rest > rig.hi)):
        raise ValueError('Finite bounded anatomy and consistent rigid root required')
    out = copy.deepcopy(frame)
    if alpha == 0:
        return out
    start = rig.sl[digit-1]
    end = rig.sl[digit] if digit < 5 else len(q)
    q[start:end] = (1-alpha)*q[start:end] + alpha*rig.q_rest[start:end]
    x = np.r_[root, np.zeros(3), q]
    _, _, points = rig.points(x, R)
    out['hands'][rig.side].update(angles=rig.angles(x), fingers=np.asarray(points).tolist(),
        pads=np.asarray(rig.effectors(points, rig._rots)).tolist())
    return out
