"""Dependency-preserving nonlinear thumb/wrist/bed covering, research only.

Shared FK cancels the distal origin in section-minus-pad height BEFORE boxing.
Order-four physical-time Taylor jets supply centered wrist acceleration bounds.
Saved binary64 coefficients/constants are exact reals, not native roundoff proofs.
"""
from fractions import Fraction as F
import math
import numpy as np

from .interval_composite_thumb import CompositeThumbIntervals, exact, derivative, power_bernstein
from .interval_taylor import Taylor, centered_enclosure, SupportUnresolved


def mm(a, b):
    return [[sum(x*y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def mv(a, b):
    return [sum(x*y for x, y in zip(row, b)) for row in a]


def add(a, b):
    return [x+y for x, y in zip(a, b)]


class CenteredThumbIntervals(CompositeThumbIntervals):
    def controls(self, angular, depth, h):
        h = exact(h)
        if h <= 0 or len(angular) != 6 or any(len(r) != 4 for r in angular) or len(depth) != 6:
            raise ValueError('positive duration and five quintic channels required')
        channels = [list(map(exact, row)) for row in zip(*angular)]+[list(map(exact, depth))]
        result = []
        for row in channels:
            for _ in range(5):
                result.append([self.rat(x) for x in power_bernstein(row)])
                row = derivative(row, h)
        # Physical time is also subdivided: its radius never comes from a float
        # duration recomputed from rounded cell endpoints.
        return result+[[self.rat(F(0)), self.rat(h)]]

    def geometry(self, boxes):
        iv, s = self.iv, self.pad.s
        def const(x):
            return Taylor([s(x)]+[s(0)]*4, iv)
        def array(x):
            return [[const(t) for t in row] for row in np.asarray(x)]
        def vector(x):
            return [const(t) for t in x]
        def rotation(axis, q):
            x, y, z = map(float, axis)
            K = array([[0,-z,y],[z,0,-x],[-y,x,0]])
            K2 = mm(K, K); sn, cs = q.sincos()
            return [[const(int(i == j))+sn*K[i][j]+(1-cs)*K2[i][j]
                     for j in range(3)] for i in range(3)]
        data = [Taylor([boxes[5*j+k]/math.factorial(k) for k in range(5)], iv)
                for j in range(5)]
        angles, depth = data[:4], data[4]/s(self.inp['travel'])
        ch = self.g.rig.chains[0]
        W = array(self.pad.bases[0][0]); H = vector(self.pad.bases[0][1])
        frames, increments, k = [], [], 0
        for i, bone in enumerate(ch.bones):
            step = mv(W, vector(ch.off[i])); increments.append(step); H = add(H, step)
            R = array(ch.rel[i]); nd = sum(d[0] == bone for d in ch.dofs)
            for j in range(nd):
                R = mm(R, rotation(ch.dofs[k+j][2], angles[k+j]))
            k += nd; W = mm(W, R); frames.append((H, W))
        # Soft-pad samples relative to the common distal-bone origin.
        samples = []
        for u in (.55, .7, .85, 1.):
            w, zp, zm = [const(x) for x in ch._sect_at(2, min(u, .95))]
            centre = [W[i][1]*const(ch.L[2])*const(u)+W[i][2]*(zp-zm)/2 for i in range(3)]
            phi = np.linspace(-math.acos(.15), math.acos(.15), 9)
            for sn, cs in zip(np.sin(phi), np.cos(phi)):
                samples.append([centre[i]+const(sn)*w*W[i][0]
                                +const(cs)*(zp+zm)/2*const(ch.palm_sign[2])*W[i][2] for i in range(3)])
        origin = samples[0]
        weights = [const(1)]+[(-(p[2]-origin[2])/const(.0015)).exp() for p in samples[1:]]
        total = sum(weights)
        if total.c[0].a <= 0:
            raise SupportUnresolved('uncertain positive soft-pad denominator')
        offset = [origin[i]+sum(w*(p[i]-origin[i]) for w, p in zip(weights[1:], samples[1:]))/total for i in range(3)]
        pad = add(H, offset)
        wx, wy = self.anchor
        lever = (const(self.key['y0'])+const(self.key['l'])-pad[1]-wy)*const(.010)/const(self.key['l'])
        wrist = const(self.key['top'])-depth*lever-pad[2]
        sections = []
        for i, (Hi, Wi) in enumerate(frames):
            # H_i-H_distal = -sum of downstream frame offsets, without repeated
            # interval origins. This identity also cancels the wrist translation.
            relative = [-sum((step[j] for step in increments[i+1:]), const(0)) for j in range(3)]
            for u in (.2, .5, .8, 1.):
                w, zp, zm = [const(x) for x in ch._sect_at(i, min(u, .95))]
                delta = [Wi[j][1]*const(ch.L[i])*const(u)+Wi[j][2]*(zp-zm)/2 for j in range(3)]
                support = ((w*Wi[2][0])*(w*Wi[2][0])+((zp+zm)/2*Wi[2][2])*((zp+zm)/2*Wi[2][2])).sqrt()
                low = const(self.key['top'])-depth*lever+relative[2]+delta[2]-offset[2]-support
                sections.append((f'bone{i}:u{u:g}', Hi[0]+delta[0]+wx, Hi[1]+delta[1]+wy, low, w.c[0]))
        return wrist, sections

    def evaluate(self, controls, *, mechanical_bed=True):
        if self.anchor is None or len(controls) != 26:
            raise ValueError('bound anchor and 26 derivative/time nets required')
        boxes = self.pad.box(controls)
        center = self.pad.midpoint(controls)
        radius = (boxes[-1].b-boxes[-1].a)/2
        full_w, full_sections = self.geometry(boxes[:25])
        mid_w, mid_sections = self.geometry(center[:25])
        s = self.pad.s
        margins = dict(wrist_speed=s(self.g.spec.wrist_speed)-abs(centered_enclosure(full_w, mid_w, radius, 1)),
                       wrist_acceleration=s(self.g.spec.wrist_acceleration)-abs(centered_enclosure(full_w, mid_w, radius, 2)))
        if mechanical_bed:
            p = self.g.piano
            allowance = s(p.KEYBED_COMPLIANCE)+s(self.g.spec.environment_tolerance)/self.iv.sqrt(s(p.KEYBED_STOP_W))
            for (name, x, y, low, w), (midname, mx, my, ml, _) in zip(full_sections, mid_sections):
                if name != midname:
                    raise ValueError('section order mismatch')
                xx, yy, zz = [centered_enclosure(a, b, radius) for a, b in ((x, mx), (y, my), (low, ml))]
                probes = [self.bed.floor(xx+s(dx)*s(.8)*w, yy+s(dy)*s(.8)*w)
                          for dx, dy in ((0.,0.), (.8,0.), (-.8,0.), (0.,.8), (0.,-.8))]
                floor = self.iv.mpf([max(v.a for v in probes), max(v.b for v in probes)])
                margins['bed:'+name] = zz+allowance-floor
        return margins

    def classify(self, controls, *, max_cells=2047, max_depth=24, mechanical_bed=True):
        if type(max_cells) is not int or max_cells < 1 or type(max_depth) is not int or not 0 <= max_depth <= 40:
            raise ValueError('positive bounded cell/depth budgets required')
        stack = [(controls, 0., 1., 0)]; leaves = []; evaluated = 0; support_splits = 0
        while stack:
            net, lo, hi, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='cell_budget')); continue
            evaluated += 1; problem = None
            try:
                values = self.evaluate(net, mechanical_bed=mechanical_bed)
                if all(v.a >= 0 for v in values.values()):
                    leaves.append(dict(start=lo, end=hi, status='certified', lower_margins={
                        k:math.nextafter(float(v.a), -math.inf) for k,v in values.items()})); continue
            except (SupportUnresolved, ZeroDivisionError, OverflowError) as exc:
                problem = str(exc); support_splits += 1
            if depth >= max_depth:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='support' if problem else 'depth_budget', detail=problem)); continue
            try:
                point = self.evaluate([[x] for x in self.pad.midpoint(net)], mechanical_bed=mechanical_bed)
                failed = {k:[math.nextafter(float(v.a), -math.inf), math.nextafter(float(v.b), math.inf)]
                          for k,v in point.items() if v.b < 0}
            except (SupportUnresolved, ZeroDivisionError, OverflowError):
                failed = {}
            if failed:
                leaves.append(dict(start=lo, end=hi, status='witnessed_violation', witness_fraction=(lo+hi)/2, failed_margins=failed)); continue
            left, right = self.pad.split(net); mid = (lo+hi)/2
            stack.extend([(right, mid, hi, depth+1), (left, lo, mid, depth+1)])
        leaves.sort(key=lambda x:x['start'])
        if not leaves or leaves[0]['start'] != 0 or leaves[-1]['end'] != 1 or any(a['end'] != b['start'] for a,b in zip(leaves, leaves[1:])):
            raise ValueError('invalid covering partition')
        fractions = {status:sum(x['end']-x['start'] for x in leaves if x['status'] == status)
                     for status in ('certified', 'unresolved', 'witnessed_violation')}
        status = 'witnessed_violation' if fractions['witnessed_violation'] else 'unresolved' if fractions['unresolved'] else 'certified'
        return dict(status=status, evaluated_cells=evaluated, support_refinements=support_splits, partition_fraction=fractions, cells=leaves)
