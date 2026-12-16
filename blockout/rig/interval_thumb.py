"""Opt-in all-time anatomical thumb-facing subgrade; NOT actuation acceptance.

Encloses Chain.pad_down_margin with the production -.05 threshold and 1e-9
actuation allowance. Frozen binary64 rig constants/controls are exact reals;
this is not a certificate for every native rounding path or physical contact.
Duty/activation coverage is the caller's responsibility. Fixed root rotation,
translation + native joint coordinates, quintic Bernstein segments only.
"""
import math

from .interval_contact import Cell, ContactIntervals


class ThumbIntervals(ContactIntervals):
    maximum_up = -.05
    actuation_allowance = 1e-9

    def normal(self, coordinates):
        ch = self.rig.chains[0]
        W = self.array(self.bases[0][0])
        q = coordinates[3+self.rig.sl[0]:3+self.rig.sl[1]]
        k = 0
        for i, bone in enumerate(ch.bones):
            R = self.array(ch.rel[i])
            nd = sum(d[0] == bone for d in ch.dofs)
            for j in range(nd):
                R = R*self.rotation(ch.dofs[k+j][2], q[k+j])
            W = W*R
            k += nd
        return W[:, 2]*self.s(ch.palm_sign[2])

    def margin(self, coordinates):
        n = self.normal(coordinates)
        length = self.iv.sqrt(sum(x**2 for x in n))
        # A wide orientation box can include zero even though no actual rotation
        # is singular. Never divide by it or invent a unit-length shortcut.
        if length.a < self.s(1e-12).b:
            return None
        return self.s(self.maximum_up)-n[2]/length+self.s(self.actuation_allowance)

    def classify(self, controls, *, max_depth=18, max_cells=8191):
        if (type(max_depth) is not int or not 0 <= max_depth <= 40 or
                type(max_cells) is not int or not 1 <= max_cells <= 1000000):
            raise ValueError('bounded positive cell budget and depth in [0,40] required')
        if (len(controls) != 3+len(self.rig.lo) or
                any(len(row) != 6 for row in controls) or
                any(not (math.isfinite(float(x.a)) and math.isfinite(float(x.b)))
                    for row in controls for x in row)):
            raise ValueError('complete finite native quintic controls required')
        stack = [(controls, 0., 1., 0)]
        leaves, evaluated = [], 0
        while stack:
            c, lo, hi, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(Cell(lo, hi, 'unresolved', 'cell_budget'))
                continue
            evaluated += 1
            margin = self.margin(self.box(c))
            if margin is not None and margin.a >= 0:
                lower = math.nextafter(float(margin.a), -math.inf)
                leaves.append(Cell(lo, hi, 'certified', 'anatomical_pad_facing', lower))
                continue
            witness = self.margin(self.midpoint(c))
            if witness is not None and witness.b < 0:
                leaves.append(Cell(lo, hi, 'witnessed_violation', 'thumb_facing_margin_negative'))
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
