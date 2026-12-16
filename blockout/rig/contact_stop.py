"""Necessary acceleration obstruction for local zero-velocity contact retiming.

Opt-in research only. This does not synthesize a motion or certify feasibility.
All supplied binary64 numbers are frozen exact rationals. A scalar retiming with
phi'(contact)=0 stops EVERY retimed coordinate; preserving endpoint velocities
then requires enough time to brake and restart each coordinate. Compatibility
with that necessary condition is ALWAYS unresolved, never a playing pass.
"""
from fractions import Fraction
import math


def _rational(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, Fraction)):
        raise ValueError('finite real scalar (not Boolean) required')
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError('finite real scalar required')
    return Fraction(value)


def _saved(value):
    try:
        x = float(value)
    except OverflowError as exc:
        raise ValueError('result outside finite binary64 display range') from exc
    if not math.isfinite(x):
        raise ValueError('result outside finite binary64 display range')
    return dict(exact=str(value), outward=[math.nextafter(x, -math.inf),
                                          math.nextafter(x, math.inf)])


def stop_window(start, end, left_velocity, right_velocity, acceleration,
                event_bracket, *, coordinates=None):
    """Exclude ALL bounded-acceleration stops in a declared closed event bracket.

    For |q_j''|<=A_j and q_j'(r)=0, integration gives
        start+|v_left[j]|/A_j <= r <= end-|v_right[j]|/A_j.
    Intersect these exact closed intervals and the requested contact bracket.
    Velocity must be absolutely continuous with bounded derivative almost
    everywhere (equivalently here, Lipschitz with the declared bound). Merely
    C1 position plus bounded acceleration almost everywhere is not sufficient.
    The bracket is a requirement on the REPAIRED event, not inferred from an old
    root unless the repair fixes that root. Empty intersection proves
    infeasibility *under these assumptions only*.
    Equality, an interval of possible stops, or all-zero endpoints is unresolved.
    Position, displacement, speed, ownership, duties and geometry are NOT checked.
    Endpoint velocities must be physical one-sided derivatives, not frame deltas.
    """
    lo, hi = _rational(start), _rational(end)
    vl, vr, aa = [list(map(_rational, row)) for row in
                  (left_velocity, right_velocity, acceleration)]
    bracket = list(map(_rational, event_bracket))
    if (not lo < hi or not vl or len(vl) != len(vr) or len(vl) != len(aa)
            or any(a <= 0 for a in aa) or len(bracket) != 2
            or not lo <= bracket[0] <= bracket[1] <= hi):
        raise ValueError('ordered support/bracket, complete velocities, positive accelerations required')
    ids = list(range(len(vl))) if coordinates is None else list(coordinates)
    if (len(ids) != len(vl) or any(type(j) is not int or j < 0 for j in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError('distinct nonnegative integer coordinate IDs required')
    lower = [lo+abs(v)/a for v, a in zip(vl, aa)]
    upper = [hi-abs(v)/a for v, a in zip(vr, aa)]
    left_j = max(range(len(vl)), key=lower.__getitem__)
    right_j = min(range(len(vl)), key=upper.__getitem__)
    earliest, latest = lower[left_j], upper[right_j]
    possible_lo, possible_hi = max(earliest, bracket[0]), min(latest, bracket[1])
    excluded = possible_lo > possible_hi
    return dict(schema='necessary-contact-stop-window/v1',
        status='certified_infeasible' if excluded else 'unresolved',
        support=[_saved(lo), _saved(hi)], event_bracket=[_saved(t) for t in bracket],
        earliest_stop=_saved(earliest), latest_stop=_saved(latest),
        constrained_lower=_saved(possible_lo), constrained_upper=_saved(possible_hi),
        necessary_slack_s=_saved(possible_hi-possible_lo),
        left_limiter=ids[left_j], right_limiter=ids[right_j],
        coordinates=ids,
        endpoint_constraints=[dict(coordinate=j, left_velocity=_saved(l),
            right_velocity=_saved(r), acceleration=_saved(a),
            earliest=_saved(e), latest=_saved(z))
            for j, l, r, a, e, z in zip(ids, vl, vr, aa, lower, upper)],
        all_declared_stops_excluded=excluded, feasible_motion_certified=False,
        assumptions=['zero velocity in every declared coordinate at contact',
                     'preserved physical endpoint velocities and timestamps',
                     'velocity is Lipschitz with declared acceleration bounds',
                     'repaired event is required to lie in declared bracket'],
        geometry_certified=False, duty_certified=False,
        native_roundoff_certified=False, performance_accepted=False)


def flat_contact_map(x):
    """Septic f and its first three x derivatives, for |x|<=1.

    phi(t)=r+h*f((t-r)/h); identity outside [r-h,r+h]. It is C2,
    strictly increasing, and phi'=phi''=0 at r. With the EXACT root r,
    transverse raw depth becomes cubic: clipped depth is C2, not C3 there.
    A rounded root is not an exact-root certificate. h-dependent acceleration
    and duty constraints must still be checked. This is NOT an interpolant
    exporter; no fitting to the old quintic knot format is justified.
    Fraction inputs retain exact rational results.
    """
    if not isinstance(x, (int, float, Fraction)) or isinstance(x, bool) or not math.isfinite(x) or not -1 <= x <= 1:
        raise ValueError('finite normalized argument in [-1,1] required')
    return (3*x**3-3*x**5+x**7,
            9*x**2-15*x**4+7*x**6,
            18*x-60*x**3+42*x**5,
            18-180*x**2+210*x**4)
