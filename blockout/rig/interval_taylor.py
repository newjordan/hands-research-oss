"""Small outward-interval Taylor algebra (coefficients are derivative / k!).

Research only: inputs and constants are exact-real interval quantities. No float
finite differences, derivative fitting, or rounding-error claim for native code.
"""
import math


class SupportUnresolved(ValueError):
    """Subdivision may restore a denominator or differentiable support."""


class EnclosureContradiction(RuntimeError):
    """Two claimed enclosures are disjoint: abort, never subdivide this away."""


class Taylor:
    def __init__(self, coefficients, iv):
        if not coefficients:
            raise ValueError('nonempty Taylor coefficients required')
        self.c, self.iv = list(coefficients), iv

    def lift(self, value):
        if isinstance(value, Taylor):
            if len(value.c) != len(self.c) or value.iv is not self.iv:
                raise ValueError('Taylor order/context mismatch')
            return value
        return Taylor([value+self.c[0]*0]+[self.c[0]*0]*(len(self.c)-1), self.iv)

    def __add__(self, other):
        b = self.lift(other)
        return Taylor([x+y for x, y in zip(self.c, b.c)], self.iv)

    __radd__ = __add__

    def __neg__(self):
        return Taylor([-x for x in self.c], self.iv)

    def __sub__(self, other):
        return self+-self.lift(other)

    def __rsub__(self, other):
        return self.lift(other)+-self

    def __mul__(self, other):
        b = self.lift(other)
        return Taylor([sum(self.c[k]*b.c[n-k] for k in range(n+1))
                       for n in range(len(self.c))], self.iv)

    __rmul__ = __mul__

    def inverse(self):
        if self.c[0].a <= 0 <= self.c[0].b:
            raise SupportUnresolved('Taylor reciprocal denominator contains zero')
        out = [1/self.c[0]]
        for n in range(1, len(self.c)):
            out.append(-sum(self.c[k]*out[n-k] for k in range(1, n+1))/self.c[0])
        return Taylor(out, self.iv)

    def __truediv__(self, other):
        return self*self.lift(other).inverse()

    def __rtruediv__(self, other):
        return self.lift(other)*self.inverse()

    def sincos(self):
        sn, cs = [self.iv.sin(self.c[0])], [self.iv.cos(self.c[0])]
        for n in range(1, len(self.c)):
            sn.append(sum(k*self.c[k]*cs[n-k] for k in range(1, n+1))/n)
            cs.append(-sum(k*self.c[k]*sn[n-k] for k in range(1, n+1))/n)
        return Taylor(sn, self.iv), Taylor(cs, self.iv)

    def exp(self):
        out = [self.iv.exp(self.c[0])]
        for n in range(1, len(self.c)):
            out.append(sum(k*self.c[k]*out[n-k] for k in range(1, n+1))/n)
        return Taylor(out, self.iv)

    def sqrt(self):
        if self.c[0].a <= 0:
            raise SupportUnresolved('Taylor square-root support must be strictly positive')
        out = [self.iv.sqrt(self.c[0])]
        for n in range(1, len(self.c)):
            out.append((self.c[n]-sum(out[k]*out[n-k] for k in range(1, n)))/(2*out[0]))
        return Taylor(out, self.iv)


def intersect(iv, a, b):
    lo, hi = max(a.a, b.a), min(a.b, b.b)
    if lo > hi:
        raise EnclosureContradiction('disjoint supposedly enclosing intervals')
    return iv.mpf([lo, hi])


def centered_enclosure(cell, center, radius, derivative=0):
    """Intersect natural bound with second-order centered Taylor theorem.

    radius encloses half the physical cell duration. All cell coefficients bound
    derivatives at EVERY point, while center coefficients bound the center point.
    The exact function is assumed C^(derivative+2) throughout the cell.
    """
    if cell.iv is not center.iv or len(cell.c) != len(center.c):
        raise ValueError('center and cell Taylor order/context mismatch')
    if type(derivative) is not int or derivative < 0 or radius.a < 0 or derivative+2 >= len(cell.c):
        raise ValueError('nonnegative radius and two higher derivatives required')
    iv = cell.iv
    tau = iv.mpf([-radius.b, radius.b])
    n = derivative
    bound = (math.factorial(n)*center.c[n]
             +math.factorial(n+1)*center.c[n+1]*tau
             +math.factorial(n+2)*cell.c[n+2]*tau**2/2)
    return intersect(iv, math.factorial(n)*cell.c[n], bound)
