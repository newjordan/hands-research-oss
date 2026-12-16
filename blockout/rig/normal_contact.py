"""Opt-in numerical contact-normal jet proposals, NEVER contact certificates.

Only the supplied digit participates. The least-Euclidean-change projection
preserves tangential joint motion, not necessarily Cartesian tangential motion.
Hessian contraction must be supplied by a diagnostic or a separate enclosure.
"""
import numpy as np


def project_jet(gradient, velocity, acceleration, curvature):
    """Propose J*v=0 and J*a+H[v,v]=0; all outputs are binary64 diagnostics.

    First call with curvature=0 to obtain v; estimate curvature along that SAME
    fixed v; call again with the estimate. Never interprets a small residual as
    an exact equality or admits a contact/root/safety grade.
    """
    J, v, a = [np.asarray(x, float) for x in (gradient, velocity, acceleration)]
    if (J.ndim != 1 or not len(J) or v.shape != J.shape or a.shape != J.shape or
            not all(np.isfinite(x).all() for x in (J, v, a)) or
            isinstance(curvature, (bool, np.bool_)) or np.ndim(curvature) != 0 or
            not np.isfinite(curvature)):
        raise ValueError('finite equal nonempty vectors and scalar curvature required')
    norm2 = float(J @ J)
    if not np.isfinite(norm2) or norm2 <= 0:
        raise ValueError('nonzero representable gradient required')
    with np.errstate(over='ignore', invalid='ignore', divide='ignore'):
        vv = v-J*(J@v/norm2)
        aa = a-J*((J@a+float(curvature))/norm2)
    if not np.isfinite(vv).all() or not np.isfinite(aa).all():
        raise ValueError('finite projected jets required')
    return vv, aa


def overlay(base, digit_indices, start, event, end, left, middle, right):
    """Serializable two-quintic DIGIT overlay; no refit of untouched channels.

    Jets are [position, velocity, acceleration]. Outside [start,end] use the base
    exactly. No solver flag or residual is a contact certificate.
    """
    ts = np.asarray([start, event, end], float)
    n = len(base['coordinates'][0])
    if (not np.isfinite(ts).all() or not np.all(np.diff(ts) > 0) or
            not base['times'][0] <= start < end <= base['times'][-1] or
            not isinstance(digit_indices, (list, tuple)) or not digit_indices or
            any(type(j) is not int or not 3 <= j < n for j in digit_indices) or
            len(set(digit_indices)) != len(digit_indices)):
        raise ValueError('ordered interior event/support and unique angular indices required')
    jets = np.asarray([left, middle, right], float)
    if jets.shape != (3, 3, len(digit_indices)) or not np.isfinite(jets).all():
        raise ValueError('three finite complete digit jets required')
    return dict(schema='native-digit-normal-contact-overlay/v1',
                indices=list(digit_indices), times=ts.tolist(),
                coordinates=jets[:, 0].tolist(), velocities=jets[:, 1].tolist(),
                accelerations=jets[:, 2].tolist(),
                outside_support='evaluate original base without refitting',
                untouched_channels='evaluate original base without refitting',
                exact_contact_certified=False, performance_accepted=False)
