"""Opt-in wrist-carried free digits and isolated lateral reach references.

These are bounded kinematic controller preferences. They do not model muscle
forces or certify the rendered skin's collision-free motion.
"""
import numpy as np


def relaxed_pads(rig, rotation, position):
    vector = np.concatenate([position, np.zeros(3), rig.q_rest])
    _, _, points = rig.points(vector, rotation)
    return np.asarray(rig.effectors(points, rig._rots))


def carried_pad_targets(rig, rotation, position, targets, pressing, quiet,
                        previous, floor, clearance=.003):
    """Transport solved digit angles to the current wrist, not to an old target.

    Only unassigned digits blend towards this carried FK formation. The eased
    off-duty fraction selects carry (1) versus the existing preparation (0).
    Assigned attack/hold/release targets remain byte-for-byte unchanged. A
    floor correction may still require joint motion; this is a soft target
    preference, not a surface-clearance or physiological comfort certificate.
    The chronological predecessor is immutable, including across same-frame
    bimanual reconciliation passes. Its old root is deliberately not reused.
    """
    result = np.array(targets, float, copy=True)
    if previous is None:
        return result
    previous = np.asarray(previous, float)
    quiet = np.asarray(quiet, float)
    pressing = np.asarray(pressing, bool)
    if (previous.shape != (6 + len(rig.lo),) or not np.isfinite(previous).all()
            or result.shape != (5, 3) or not np.isfinite(result).all()
            or quiet.shape != (5,) or not np.isfinite(quiet).all()
            or pressing.shape != (5,) or not np.isfinite(clearance) or clearance < 0.):
        raise ValueError('Expected finite physical hand pose, five pad targets and off-duty fractions')
    vector = np.r_[position, np.zeros(3), np.clip(previous[6:], rig.lo, rig.hi)]
    _, _, points = rig.points(vector, rotation)
    carried = np.asarray(rig.effectors(points, rig._rots))
    for finger in range(5):
        if pressing[finger]:
            continue
        fraction = float(np.clip(quiet[finger], 0., 1.))
        # Zero off-duty fraction preserves the existing preparation exactly.
        if fraction == 0.:
            continue
        result[finger] += fraction * (carried[finger] - result[finger])
        result[finger, 2] = max(result[finger, 2],
                                floor(*result[finger, :2], finger) + clearance)
    return result


def quiet_pad_targets(rig, rotation, position, targets, pressing, quiet,
                      floor, preparation_limit=.004, clearance=.003):
    """Carry a curled pose with the wrist; bound preparation before an attack.

    Targets are bottom-of-pad FK points, not sphere centres. The instrument
    floor can raise a free target; collision resolution still belongs to IK.
    Assigned digits retain their complete attack/hold/release targets.
    """
    result = np.array(targets, float, copy=True)
    rest = relaxed_pads(rig, rotation, position)
    for finger in range(5):
        if pressing[finger]:
            continue
        delta = result[finger] - rest[finger]
        length = np.linalg.norm(delta)
        delta *= min(1., preparation_limit / max(length, 1e-12))
        ready = 1. - float(np.clip(quiet[finger], 0., 1.))
        result[finger] = rest[finger] + ready * delta
        result[finger, 2] = max(result[finger, 2],
                                floor(*result[finger, :2], finger) + clearance)
    return result


def solo_wrist_reference(rig, rotation, position, targets, assigned,
                         activation, other_score_note_held=False, limit=.12):
    """Translate toward one assigned pad while keeping the relaxed abduction.

    Another held score note vetoes this preference. The whole-hand solve and
    trajectory smoothing follow; this reference is not an accepted wrist pose.
    """
    occupied = [f for f, pitch in enumerate(assigned) if pitch is not None]
    result = np.array(position, float, copy=True)
    if len(occupied) != 1 or other_score_note_held:
        return result
    finger = occupied[0]
    pad = relaxed_pads(rig, rotation, position)[finger]
    gain = float(np.clip(activation[finger], 0., 1.))
    gain = gain * gain * (3. - 2. * gain)
    result[0] += gain * np.clip(targets[finger, 0] - pad[0], -limit, limit)
    return result
