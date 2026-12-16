"""Opt-in thumb contact enclosure using an analytic interval path derivative.

The mean-value theorem is applied in the *local cell parameter* [0,1]. Both
the natural and mean-value bounds contain the same exact-real pad; intersect
them, never replace a failed grade by a sampled pass. Native roundoff, model
uncertainty and physical contact are outside this nominal-proxy contract.
"""
import math

import numpy as np

from .interval_contact import ContactIntervals


class MeanContactIntervals(ContactIntervals):
    def pad_derivative(self, box, tangent):
        """Thumb pad and its path derivative over independent coordinate boxes.

        tangent encloses dq/du for this local cell (not physical seconds).
        The softmin shift and reference are arbitrary constants, so their
        derivatives vanish. Differentiate the original normalized weighted sum.
        """
        iv, s = self.iv, self.s
        ch = self.rig.chains[0]
        W = self.array(self.bases[0][0])
        H = self.array(self.bases[0][1])+iv.matrix(box[:3])
        dW, dH = iv.matrix(3, 3), iv.matrix(tangent[:3])
        q = box[3+self.rig.sl[0]:3+self.rig.sl[1]]
        dq = tangent[3+self.rig.sl[0]:3+self.rig.sl[1]]
        k = 0
        for i, bone in enumerate(ch.bones):
            off = self.array(ch.off[i])
            H, dH = H+W*off, dH+dW*off
            R, dR = self.array(ch.rel[i]), iv.matrix(3, 3)
            nd = sum(d[0] == bone for d in ch.dofs)
            for j in range(nd):
                axis = ch.dofs[k+j][2]
                x, y, z = map(float, axis)
                K = self.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
                A = self.rotation(axis, q[k+j])
                dA = (iv.cos(q[k+j])*K+iv.sin(q[k+j])*(K*K))*dq[k+j]
                R, dR = R*A, dR*A+R*dA
            k += nd
            W, dW = W*R, dW*R+W*dR
        P, D = [], []
        angles = np.linspace(-math.acos(.15), math.acos(.15), 9)
        for u in (.55, .7, .85, 1.):
            w, zp, zm = map(s, ch._sect_at(2, min(u, .95)))
            height = (zp+zm)/2
            centre = H+W[:, 1]*s(ch.L[2])*s(u)+W[:, 2]*(zp-zm)/2
            dcentre = dH+dW[:, 1]*s(ch.L[2])*s(u)+dW[:, 2]*(zp-zm)/2
            for sn, cs in zip(np.sin(angles), np.cos(angles)):
                P.append(centre+s(sn)*w*W[:, 0]+s(cs)*height*s(ch.palm_sign[2])*W[:, 2])
                D.append(dcentre+s(sn)*w*dW[:, 0]+s(cs)*height*s(ch.palm_sign[2])*dW[:, 2])
        shift = min(p[2].a for p in P)
        weights = [iv.exp(-(p[2]-shift)/s(.0015)) for p in P]
        dw = [-w*d[2]/s(.0015) for w, d in zip(weights, D)]
        total, dt = sum(weights), sum(dw)
        ref = iv.matrix([s((float(P[0][i].a)+float(P[0][i].b))/2) for i in range(3)])
        zero = iv.matrix([0, 0, 0])
        N = sum((w*(p-ref) for w, p in zip(weights, P)), zero)
        dN = sum((v*(p-ref)+w*d for v, w, p, d in zip(dw, weights, P, D)), zero)
        return ref+N/total, (dN-(N/total)*dt)/total

    def enclose(self, controls, finger):
        natural = super().enclose(controls, finger)
        if finger != 0:
            return natural
        tangent = self.box([[5*(b-a) for a, b in zip(row, row[1:])]
                            for row in controls])
        _, derivative = self.pad_derivative(self.box(controls), tangent)
        centre = self.pad(self.midpoint(controls), finger)
        mean = centre+self.iv.mpf([-.5, .5])*derivative
        out = []
        for n, m in zip(natural, mean):
            lo, hi = max(n.a, m.a), min(n.b, m.b)
            if lo > hi:
                raise ArithmeticError('disjoint purported pad enclosures')
            out.append(self.iv.mpf([lo, hi]))
        return self.iv.matrix(out)
