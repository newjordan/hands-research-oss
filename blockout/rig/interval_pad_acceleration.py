"""Research-only second directional jets of the actual native pad proxy.

Frozen binary64 constants, exact-real interval arithmetic. Not a hardware
roundoff certificate. No motion, production policy, tolerance or limit changes.
"""
import math
import numpy as np

from .interval_contact import ContactIntervals


class Jet2:
    """Univariate value, first and second physical-time derivative intervals."""
    def __init__(self, value, first, second):
        self.x, self.v, self.a = value, first, second

    def lift(self, other):
        if isinstance(other, Jet2):
            return other
        zero = self.x*0
        return Jet2(other+zero, zero, zero)

    def __add__(self, other):
        b = self.lift(other)
        return Jet2(self.x+b.x, self.v+b.v, self.a+b.a)

    __radd__ = __add__

    def __neg__(self):
        return Jet2(-self.x, -self.v, -self.a)

    def __sub__(self, other):
        return self+-self.lift(other)

    def __rsub__(self, other):
        return self.lift(other)+-self

    def __mul__(self, other):
        b = self.lift(other)
        return Jet2(self.x*b.x, self.v*b.x+self.x*b.v,
                    self.a*b.x+2*self.v*b.v+self.x*b.a)

    __rmul__ = __mul__

    def inverse(self):
        return Jet2(1/self.x, -self.v/self.x**2,
                    2*self.v**2/self.x**3-self.a/self.x**2)

    def __truediv__(self, other):
        return self*self.lift(other).inverse()

    def __rtruediv__(self, other):
        return self.lift(other)*self.inverse()

    def sin(self, iv):
        return Jet2(iv.sin(self.x), iv.cos(self.x)*self.v,
                    iv.cos(self.x)*self.a-iv.sin(self.x)*self.v**2)

    def cos(self, iv):
        return Jet2(iv.cos(self.x), -iv.sin(self.x)*self.v,
                    -iv.sin(self.x)*self.a-iv.cos(self.x)*self.v**2)

    def exp(self, iv):
        y = iv.exp(self.x)
        return Jet2(y, y*self.v, y*(self.a+self.v**2))

    def sqrt(self, iv):
        y = iv.sqrt(self.x)
        # The native nonthumb support norm must be strictly positive for jets.
        if y.a <= 0:
            raise ValueError('support pole in second pad jet')
        return Jet2(y, self.v/(2*y), self.a/(2*y)-self.v**2/(4*y**3))


def mm(a, b):
    return [[sum(x*y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def mv(a, v):
    return [sum(x*y for x, y in zip(row, v)) for row in a]


def add(a, b):
    return [x+y for x, y in zip(a, b)]


class PadAccelerationIntervals(ContactIntervals):
    def pad_jet(self, q, v, a, finger):
        """Enclose z, dz/dt and d2z/dt2 (and x,y) for supplied full boxes.

        q,v,a may be correlated; their independent interval hull is conservative.
        They must have the full native dimension. Division/support poles raise,
        and callers must retain them as unresolved, never as successful bounds.
        """
        n = 3+len(self.rig.lo)
        if (type(finger) is not int or not 0 <= finger < 5 or
                any(len(x) != n for x in (q, v, a)) or
                any(not (math.isfinite(float(x.a)) and math.isfinite(float(x.b)))
                    for row in (q, v, a) for x in row)):
            raise ValueError('finite full interval jets and native digit required')
        iv = self.iv
        def const(x):
            return Jet2(self.s(x), self.s(0), self.s(0))
        def array(x):
            return [[const(t) for t in row] for row in np.asarray(x)]
        def vector(x):
            return [const(t) for t in x]
        def rotation(axis, angle):
            x, y, z = map(float, axis)
            K = array([[0,-z,y],[z,0,-x],[-y,x,0]])
            K2 = mm(K,K)
            sn, cs = angle.sin(iv), angle.cos(iv)
            return [[const(int(i==j))+sn*K[i][j]+(1-cs)*K2[i][j]
                     for j in range(3)] for i in range(3)]
        data = [Jet2(*x) for x in zip(q,v,a)]
        ch = self.rig.chains[finger]
        W = array(self.bases[finger][0])
        H = add(vector(self.bases[finger][1]), data[:3])
        digit = data[3+self.rig.sl[finger]:3+self.rig.sl[finger+1]]
        k = 0
        for i, bone in enumerate(ch.bones):
            H = add(H,mv(W,vector(ch.off[i])))
            R = array(ch.rel[i])
            nd = sum(d[0] == bone for d in ch.dofs)
            for j in range(nd):
                R = mm(R,rotation(ch.dofs[k+j][2],digit[k+j]))
            k += nd
            W = mm(W,R)
        # Factor the common distal-bone origin out BEFORE differentiation.
        # Normalized softmin is translation-equivariant. Keeping H inside each
        # exponential destroys that dependency in interval arithmetic.
        P = []
        for u in (.55,.7,.85,1.):
            w,zp,zm = [const(t) for t in ch._sect_at(2,min(u,.95))]
            height = (zp+zm)/2
            centre = [W[i][1]*const(ch.L[2])*const(u)+W[i][2]*(zp-zm)/2
                      for i in range(3)]
            if finger == 0:
                angles = np.linspace(-math.acos(.15),math.acos(.15),9)
                for sn,cs in zip(np.sin(angles),np.cos(angles)):
                    P.append([centre[i]+const(sn)*w*W[i][0]+const(cs)*height*const(ch.palm_sign[2])*W[i][2]
                              for i in range(3)])
            else:
                bx,bz = W[2][0],W[2][2]
                norm = ((w*bx)*(w*bx)+(height*bz)*(height*bz)).sqrt(iv)+const(1e-12)
                P.append([centre[i]-W[i][0]*(w*w*bx/norm)-W[i][2]*(height*height*bz/norm)
                          for i in range(3)])
        # Use relative logits. The reference sample has unit weight exactly;
        # this gives a strict denominator lower bound and preserves cancellation.
        origin = P[0]
        weights = [const(1)]+[(-(p[2]-origin[2])/const(.0015)).exp(iv) for p in P[1:]]
        total = sum(weights)
        if total.x.a <= 0:
            raise ValueError('uncertain softmin denominator')
        return [H[i]+origin[i]+sum(w*(p[i]-origin[i]) for w,p in zip(weights[1:],P[1:]))/total
                for i in range(3)]
