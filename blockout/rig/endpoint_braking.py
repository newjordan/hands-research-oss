"""Exact necessary rest-start -> endpoint -> future joint-limit viability grade.

No path optimizer or positive feasibility verdict. The scalar double-integrator
outer bound ignores speed/coupling/jerk, so a strict negative margin is sufficient
to exclude, but a nonnegative margin proves nothing. Inputs are frozen rationals.
"""
from fractions import Fraction
import math


def value(x):
    if isinstance(x, bool) or not isinstance(x, (int, float, Fraction)):
        raise ValueError('finite scalar required')
    if isinstance(x, float) and not math.isfinite(x):
        raise ValueError('finite scalar required')
    return Fraction(x)


def exact(x):
    return dict(numerator=x.numerator, denominator=x.denominator)


def rest_endpoint_future(q0, q1, lower, upper, acceleration, duration, future):
    """Necessary viability for an absolutely continuous velocity, |q''|<=A.

    q'(0)=0. At T the endpoint velocity is FREE. Continued lower/upper joint
    compliance is required for the following H seconds. D is displacement toward
    the endpoint's direction. For terminal directional velocity s,

        D <= A*T*T/4 + s*T/2 - s*s/(4*A)
          <= A*T*T/4 + s*T/2.

    Hence s >= b=2*D/T-A*T/2. If b>0 then even maximum braking bounds displacement
    toward the limit below by b*h-A*h*h/2, h=min(H,b/A). A strict negative remaining
    position margin excludes EVERY rest-start transfer reaching this endpoint and
    continuing safely through H, not just a constant-acceleration proposal.
    """
    q0,q1,lower,upper,A,T,H=map(value,(q0,q1,lower,upper,acceleration,duration,future))
    if not lower<=q0<=upper or not lower<=q1<=upper or A<=0 or T<=0 or H<0:
        raise ValueError('in-limit endpoints, positive rates/time, nonnegative future required')
    D=abs(q1-q0)
    direction='lower' if q1<q0 else 'upper'
    remaining=q1-lower if direction=='lower' else upper-q1
    b=2*D/T-A*T/2
    h=min(H,max(Fraction(0),b/A))
    margin=remaining-b*h+A*h*h/2
    return dict(schema='rest-endpoint-future/v1',
        status='certified_infeasible' if margin<0 else 'unresolved',
        direction=direction,displacement=exact(D),
        terminal_directional_velocity_lower=exact(b),
        future_check_time=exact(h),remaining_to_limit=exact(remaining),
        future_position_margin=exact(margin),initial_velocity_zero_assumed=True,
        endpoint_velocity_free=True,feasible=False)
