"""All-time native *pad proxy* held-contact grade, not full-hand safety.

Binary64 rig constants and quintic Hermite data are treated as exact reals.
mpmath interval arithmetic encloses all subsequent operations at 30 decimal
places. Bernstein subdivision encloses each coordinate over an entire cell;
interval Rodrigues FK, elliptical support and normalized softmin enclose the
actual Chain.effector formula, NOT a tip or eff_local surrogate. This is a
mathematical proxy certificate, not a floating-point implementation proof.

Three outcomes: certified, witnessed_violation, unresolved. Budget exhaustion
can NEVER produce a certificate. No motion synthesis or production hooks.
"""
from dataclasses import dataclass
import math

import numpy as np
from mpmath.ctx_iv import MPIntervalContext


@dataclass(frozen=True)
class Cell:
    start: float
    end: float
    status: str
    reason: str
    lower_margin: float | None = None


class ContactIntervals:
    def __init__(self, rig, rotation, keyboard, *, dps=30):
        if type(dps) is not int or not 20 <= dps <= 100:
            raise ValueError('interval precision must be an integer in [20,100]')
        self.iv = MPIntervalContext()
        self.iv.dps = dps
        self.rig, self.keyboard = rig, keyboard
        self.bases = rig.bases(rotation, np.zeros(3))

    def s(self, x):
        return self.iv.mpf(float(x))

    def array(self, x):
        return self.iv.matrix(np.asarray(x, float).tolist())

    def bernstein(self, q0, v0, a0, q1, v1, a1, h):
        """Quintic controls with outward arithmetic, no power-basis solve."""
        arrays = [np.asarray(x, float) for x in (q0, v0, a0, q1, v1, a1)]
        if (not math.isfinite(h) or h <= 0 or any(x.ndim != 1 for x in arrays)
                or len({x.shape for x in arrays}) != 1 or not all(np.isfinite(x).all() for x in arrays)):
            raise ValueError('finite equal-size vectors and positive duration required')
        h = self.s(h)
        out = []
        for x0, y0, z0, x1, y1, z1 in zip(*arrays):
            x0, y0, z0, x1, y1, z1 = map(self.s, (x0, y0, z0, x1, y1, z1))
            out.append([x0, x0+h*y0/5, x0+2*h*y0/5+h*h*z0/20,
                        x1-2*h*y1/5+h*h*z1/20, x1-h*y1/5, x1])
        return out

    def split(self, controls):
        left, right = [], []
        for row in controls:
            levels = [row]
            while len(levels[-1]) > 1:
                levels.append([(a+b)/2 for a, b in zip(levels[-1], levels[-1][1:])])
            left.append([lev[0] for lev in levels])
            right.append([lev[-1] for lev in levels[::-1]])
        return left, right

    def box(self, controls):
        return [self.iv.mpf([min(x.a for x in row), max(x.b for x in row)]) for row in controls]

    def midpoint(self, controls):
        return [row[-1] for row in self.split(controls)[0]]

    def rotation(self, axis, angle):
        x, y, z = map(float, axis)
        K = self.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
        return self.iv.eye(3)+self.iv.sin(angle)*K+(1-self.iv.cos(angle))*(K*K)

    def pad(self, coordinate_box, finger):
        ch = self.rig.chains[finger]
        W = self.array(self.bases[finger][0])
        H = self.array(self.bases[finger][1])+self.iv.matrix(coordinate_box[:3])
        q = coordinate_box[3+self.rig.sl[finger]:3+self.rig.sl[finger+1]]
        k = 0
        for i, bone in enumerate(ch.bones):
            H = H+W*self.array(ch.off[i])
            R = self.array(ch.rel[i])
            nd = sum(d[0] == bone for d in ch.dofs)
            for j in range(nd):
                R = R*self.rotation(ch.dofs[k+j][2], q[k+j])
            k += nd
            W = W*R
        P = []
        for u in (.55, .7, .85, 1.):
            w, zp, zm = map(self.s, ch._sect_at(2, min(u, .95)))
            height = (zp+zm)/2
            centre = H+W[:, 1]*self.s(ch.L[2])*self.s(u)+W[:, 2]*(zp-zm)/2
            if finger == 0:
                # Match the frozen binary64 anatomical hemisphere sample angles.
                angles = np.linspace(-math.acos(.15), math.acos(.15), 9)
                for sn, cs in zip(np.sin(angles), np.cos(angles)):
                    P.append(centre+self.s(sn)*w*W[:, 0]+self.s(cs)*height*self.s(ch.palm_sign[2])*W[:, 2])
            else:
                bx, bz = W[2, 0], W[2, 2]
                den = self.iv.sqrt((w*bx)**2+(height*bz)**2)+self.s(1e-12)
                P.append(centre-W[:, 0]*(w*w*bx/den)-W[:, 2]*(height*height*bz/den))
        shift = min(p[2].a for p in P)
        weights = [self.iv.exp(-(p[2]-shift)/self.s(.0015)) for p in P]
        total = sum(weights)
        # Centre before division to avoid multiplying wrist position by uncertain
        # normalization. This is algebraically the SAME normalized soft minimum.
        ref = self.iv.matrix([self.s((float(P[0][i].a)+float(P[0][i].b))/2) for i in range(3)])
        return ref+sum((w*(p-ref) for w, p in zip(weights, P)), self.iv.matrix([0, 0, 0]))/total

    def margins(self, pad, pitch, hitpad, minimum_depth, contact_tolerance):
        """Exact rig_qa ownership/hinged-depth predicate; black occlusion separate."""
        key = self.keyboard[pitch]
        x, y, z = pad
        s = self.s
        gap = key.get('gap', 0. if key['black'] else .0006)
        radius = s(key['w'])/2-s(gap)+s(.00001)
        lever = (s(key['y0'])+s(key['l'])-y)/s(key['l'])
        lever = self.iv.mpf([max(self.iv.mpf(0).a, min(self.iv.mpf(1).a, lever.a)),
                             max(self.iv.mpf(0).b, min(self.iv.mpf(1).b, lever.b))])
        m = dict(x_left=x-(s(key['x'])-radius), x_right=s(key['x'])+radius-x,
                 y_front=y-s(key['y0'])+s(.00001), y_rear=s(key['y0'])+s(key['l'])+s(.00001)-y,
                 hitpad_front=y-s(hitpad[0]), hitpad_rear=s(hitpad[1])-y,
                 hold_upper=s(key['top'])-s(minimum_depth)*s(.010)*lever+s(1e-9)-z,
                 hold_lower=z-(s(key['top'])-s(.010)*lever-s(contact_tolerance)))
        occlusions = []
        if not key['black']:
            for other in self.keyboard.values():
                if not other['black']:
                    continue
                # At least one disjunct must be certified. y limits are CLOSED;
                # x limits OPEN in rig_qa.pad_on_key. Do not conflate the edges.
                outside = (y.b < s(other['y0']).a or y.a > (s(other['y0'])+s(other['l'])).b or
                           x.b <= (s(other['x'])-s(other['w'])/2).a or
                           x.a >= (s(other['x'])+s(other['w'])/2).b)
                inside = (y.a >= s(other['y0']).b and y.b <= (s(other['y0'])+s(other['l'])).a and
                          x.a > (s(other['x'])-s(other['w'])/2).b and
                          x.b < (s(other['x'])+s(other['w'])/2).a)
                occlusions.append((outside, inside))
        return m, occlusions

    def enclose(self, controls, finger):
        """Natural interval extension; research subclasses may intersect bounds."""
        return self.pad(self.box(controls), finger)

    def classify(self, controls, finger, pitch, hitpad, minimum_depth, contact_tolerance,
                 *, max_depth=14, max_cells=20000):
        if type(max_depth) is not int or not 0 <= max_depth <= 40 or type(max_cells) is not int or max_cells < 1:
            raise ValueError('bounded positive cell budget and depth in [0,40] required')
        if type(finger) is not int or not 0 <= finger < 5 or pitch not in self.keyboard:
            raise ValueError('known digit and key required')
        if not (0 <= minimum_depth <= 1 and math.isfinite(contact_tolerance) and contact_tolerance >= 0
                and len(hitpad) == 2 and all(math.isfinite(x) for x in hitpad) and hitpad[0] <= hitpad[1]):
            raise ValueError('finite ordered contact policy required')
        if len(controls) != 3+len(self.rig.lo) or any(len(row) != 6 for row in controls):
            raise ValueError('complete quintic native coordinates required')
        if any(not (math.isfinite(float(x.a)) and math.isfinite(float(x.b))) for row in controls for x in row):
            raise ValueError('finite interval controls required')
        args = (pitch, hitpad, minimum_depth, contact_tolerance)
        stack = [(controls, 0., 1., 0)]
        leaves, evaluated = [], 0
        while stack:
            c, lo, hi, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(Cell(lo, hi, 'unresolved', 'cell_budget'))
                continue
            evaluated += 1
            margins, occlusions = self.margins(self.enclose(c, finger), *args)
            if all(v.a >= 0 for v in margins.values()) and all(out for out, _ in occlusions):
                # Convert with a downward rounding step for the displayed bound.
                lower = math.nextafter(min(float(v.a) for v in margins.values()), -math.inf)
                leaves.append(Cell(lo, hi, 'certified', 'all_hold_predicates', lower))
                continue
            pm, po = self.margins(self.pad(self.midpoint(c), finger), *args)
            failures = [k for k, value in pm.items() if value.b < 0]
            if any(inside for _, inside in po):
                failures.append('black_key_occlusion')
            if failures:
                # A cell marked here contains a failing midpoint; it is NOT a
                # claim that every time in the cell fails. Exact dyadic witness.
                leaves.append(Cell(lo, hi, 'witnessed_violation', ','.join(failures)))
            elif depth >= max_depth:
                leaves.append(Cell(lo, hi, 'unresolved', 'depth_budget'))
            else:
                left, right = self.split(c)
                mid = (lo+hi)/2
                stack.extend([(right, mid, hi, depth+1), (left, lo, mid, depth+1)])
        lengths = {s: sum(c.end-c.start for c in leaves if c.status == s)
                   for s in ('certified', 'witnessed_violation', 'unresolved')}
        status = ('witnessed_violation' if lengths['witnessed_violation'] else
                  'unresolved' if lengths['unresolved'] else 'certified')
        return dict(status=status, evaluated_cells=evaluated, partition_fraction=lengths,
                    cells=[c.__dict__ for c in sorted(leaves, key=lambda c: c.start)])
