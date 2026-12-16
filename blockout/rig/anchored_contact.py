"""Exact necessary timing exclusions for a FIXED affine contact normal.

This is not a Cartesian-curvature model. Each binary64 J entry is a frozen exact
coefficient defining z=J*q. If |J*v(event)|<=epsilon and coordinate acceleration
bounds are A, then |z''|<=B=sum|J_i|A_i. For duration h<=T, displacement is at most
  epsilon*T + B*T^2/2.
Using the known terminal projected speed V gives a second (possibly looser) bound
  (epsilon+V)*T/2 + B*T^2/4,
by bounding speed from the event on [0,h/2] and from the terminal on [h/2,h].
Violation excludes this fixed-pose/normal/anchor family only. Nonviolation is
unresolved: it never proves a feasible trajectory, contact, or graceful playing.
"""
from fractions import Fraction as F
import math


def exact(x):
    if isinstance(x, bool):
        raise ValueError('boolean is not a finite real constant')
    if isinstance(x, F):
        return x
    try:
        if not math.isfinite(float(x)):
            raise ValueError('finite real constants required')
        return F.from_float(float(x))
    except (TypeError, OverflowError) as e:
        raise ValueError('finite real constants required') from e


def record(x):
    return dict(exact=str(x), approximate=float(x))


def anchor_window(gradient, contact_pose, anchor_pose, anchor_velocity,
                  acceleration_limits, window, *, normal_speed_cap=0.):
    arrays=[list(map(exact,x)) for x in (gradient,contact_pose,anchor_pose,
                                       anchor_velocity,acceleration_limits)]
    if not arrays[0] or len({len(x) for x in arrays})!=1:
        raise ValueError('nonempty equally sized vectors required')
    J,q,r,v,A=arrays;T=exact(window);eps=exact(normal_speed_cap)
    if T<=0 or eps<0 or any(a<=0 for a in A) or not any(J):
        raise ValueError('positive window/acceleration, nonnegative speed cap and nonzero normal required')
    displacement=abs(sum(j*(rr-qq) for j,rr,qq in zip(J,r,q)))
    terminal_speed=abs(sum(j*vv for j,vv in zip(J,v)))
    B=sum(abs(j)*a for j,a in zip(J,A))
    one=eps*T+B*T*T/2
    two=(eps+terminal_speed)*T/2+B*T*T/4
    limit=min(one,two);slack=limit-displacement
    return dict(schema='fixed-affine-contact-anchor-window/v1',
        status='certified_infeasible' if slack<0 else 'unresolved',
        projected_displacement_m=record(displacement),projected_acceleration_bound_m_s2=record(B),
        terminal_projected_speed_m_s=record(terminal_speed),normal_speed_cap_m_s=record(eps),
        window_s=record(T),one_sided_displacement_bound_m=record(one),
        two_sided_displacement_bound_m=record(two),necessary_slack_m=record(slack),
        limiter='one_sided' if one<=two else 'two_sided',
        exact_cartesian_normal_certified=False,feasible_motion_certified=False,performance_accepted=False)
