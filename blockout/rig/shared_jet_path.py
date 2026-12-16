"""Exact-real shared-jet quintics for opt-in research, never native admission.

Serialized coefficients are rational strings. One shared (position, physical
velocity, physical acceleration) jet defines BOTH sides of each join. Converting
these coefficients back to binary64 invalidates the exact continuity claim.
"""
from fractions import Fraction as F
import math


def binary(x):
    if isinstance(x, bool) or not math.isfinite(float(x)):
        raise ValueError('finite binary64 scalar required')
    return F.from_float(float(x))


def derivative(c, h):
    if h <= 0:
        raise ValueError('positive exact duration required')
    return [i*c[i]/h for i in range(1, len(c))]


def value(c, u):
    out = F(0)
    for x in reversed(c):
        out = out*u+x
    return out


def hermite(left, right, h):
    """Normalized power coefficients, exact endpoints and physical derivatives."""
    if not isinstance(h, F) or h <= 0 or len(left) != 3 or len(right) != 3:
        raise ValueError('two exact 2-jets and positive rational duration required')
    if not all(isinstance(x, F) for x in (*left, *right)):
        raise ValueError('rational jets required')
    p, v, a = left
    q, w, b = right
    c0, c1, c2 = p, h*v, h*h*a/2
    A = q-c0-c1-c2
    B = h*w-c1-2*c2
    C = h*h*b-2*c2
    return [c0, c1, c2, 10*A-4*B+C/2, -15*A+7*B-C, 6*A-3*B+C/2]


def complete_rest_hold(angular, depths, knots, release):
    """Rebuild saved float spans from shared jets, then append exact rest.

    Interior shared jets come from each RIGHT span's start; final position comes
    from the last span's endpoint, with final velocity/acceleration set to zero.
    This is a NEW candidate, not certification of the old float coefficients.
    """
    times = [binary(x) for x in knots]
    if (not angular or len(angular) != len(depths) or len(times) != len(angular)+1
            or any(b <= a for a, b in zip(times, times[1:]))
            or not isinstance(release, F) or release <= times[-1]):
        raise ValueError('complete increasing spans and later exact release required')
    channels = []
    for angles, depth in zip(angular, depths):
        if (len(angles) != 6 or any(len(row) != 4 for row in angles)
                or len(depth) != 6 or any(len(row) != 1 for row in depth)):
            raise ValueError('four angular and one depth quintic required')
        channels.append([[binary(x) for x in row] for row in zip(*angles)]
                        + [[binary(row[0]) for row in depth]])
    jets = []
    for i, part in enumerate(channels):
        h = times[i+1]-times[i]
        jets.append([(c[0], c[1]/h, 2*c[2]/(h*h)) for c in part])
    jets.append([(value(c, F(1)), F(0), F(0)) for c in channels[-1]])
    spans = [[hermite(l, r, times[i+1]-times[i]) for l, r in zip(jets[i], jets[i+1])]
             for i in range(len(channels))]
    spans.append([[j[0]]+[F(0)]*5 for j in jets[-1]])
    return times+[release], spans


def interval_controls(classifier, channels, h):
    """26 derivative/time Bernstein nets without a rational->float round trip."""
    if (not isinstance(h, F) or h <= 0 or len(channels) != 5
            or any(len(row) != 6 or not all(isinstance(x, F) for x in row) for row in channels)):
        raise ValueError('five rational quintics and positive rational duration required')
    nets = []
    for channel in channels:
        c = list(channel)
        for _ in range(5):
            n = len(c)-1
            b = [sum((c[k]*F(math.comb(i, k), math.comb(n, k)) for k in range(i+1)), F(0))
                 for i in range(n+1)]
            nets.append([classifier.rat(x) for x in b])
            c = derivative(c, h)
    return nets+[[classifier.rat(F(0)), classifier.rat(h)]]


def join_defects(times, spans):
    if len(times) != len(spans)+1 or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError('increasing complete clock required')
    defects = [F(0)]*3
    for i in range(len(spans)-1):
        for l, r in zip(spans[i], spans[i+1]):
            l, r = list(l), list(r)
            for k in range(3):
                defects[k] = max(defects[k], abs(value(l, F(1))-r[0]))
                l = derivative(l, times[i+1]-times[i])
                r = derivative(r, times[i+2]-times[i+1])
    return defects
