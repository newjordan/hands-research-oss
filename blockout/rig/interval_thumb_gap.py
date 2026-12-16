"""Research-only intrinsic thumb pad/collision gap, independent of translation.

Uses the existing frozen-binary64/exact-real model. No collision allowance,
permission, production effector or geometry is changed. A positive lower bound
is NOT an instrument-collision proof: actual surface heights must also be bound.
"""
import math

import numpy as np

from .interval_contact import ContactIntervals


class ThumbGapIntervals(ContactIntervals):
    def vertical(self, angles):
        """World-z row of the distal frame, WITHOUT assuming exact orthogonality.

        Frozen calibrated matrices are only approximately rotations. In particular
        replacing this row with an exactly unit vector would change the model.
        """
        ch = self.rig.chains[0]
        if len(angles) != len(ch.dofs):
            raise ValueError('complete native thumb angle box required')
        W = self.array(self.bases[0][0])
        k = 0
        for i, bone in enumerate(ch.bones):
            R = self.array(ch.rel[i])
            count = sum(d[0] == bone for d in ch.dofs)
            for j in range(count):
                R = R*self.rotation(ch.dofs[k+j][2], angles[k+j])
            k += count
            W = W*R
        return [W[2, j] for j in range(3)]

    def gap(self, vertical):
        """Enclose pad_z minus minimum of FOUR distal collision-section lows.

        Retains native binary64 sin/cos angle constants. Common distal translation
        cancels algebraically, and a common reference pad point centres the soft
        weights. Full proximal envelope gap can only be larger than this gap.
        No unit-norm or ideal-rotation shortcut is used.
        """
        if len(vertical) != 3 or any(not (
                math.isfinite(float(x.a)) and math.isfinite(float(x.b))) for x in vertical):
            raise ValueError('finite distal vertical row required')
        ch, s = self.rig.chains[0], self.s
        nx, ny, nz = vertical
        angles = np.linspace(-math.acos(.15), math.acos(.15), 9)
        points = []
        for u in (.55, .7, .85, 1.):
            w, zp, zm = map(s, ch._sect_at(2, min(u, .95)))
            for sn, cs in zip(np.sin(angles), np.cos(angles)):
                points.append((s(sn)*w, s(ch.L[2])*s(u),
                    (zp-zm)/2+s(cs)*(zp+zm)/2*s(ch.palm_sign[2])))
        # Any fixed sample is a valid common exponential reference. Choosing
        # the smallest midpoint tightens arithmetic without altering the formula.
        def dot(p):
            return nx*p[0]+ny*p[1]+nz*p[2]
        ref = min(points, key=lambda p: float(dot(p).mid))
        delta = [dot(tuple(a-b for a,b in zip(p, ref))) for p in points]
        weights = [self.iv.exp(-d/s(.0015)) for d in delta]
        numerator = sum(w*d for w,d in zip(weights, delta))
        # Sum positive exponentials may not be replaced by its midpoint.
        mean_delta = numerator/sum(weights)
        differences = []
        for u in (.2, .5, .8, 1.):
            w, zp, zm = map(s, ch._sect_at(2, min(u, .95)))
            low_from_ref = (ny*(s(ch.L[2])*s(u)-ref[1])
                +nz*((zp-zm)/2-ref[2])-nx*ref[0]
                -self.iv.sqrt((w*nx)**2+(((zp+zm)/2)*nz)**2))
            differences.append(mean_delta-low_from_ref)
        return self.iv.mpf([max(v.a for v in differences), max(v.b for v in differences)])

    def classify(self, lower, upper, threshold, *, max_cells=20000, max_depth=40):
        """Partition a closed FOUR-joint box. Exhaustion always stays unresolved.

        Certified means only intrinsic gap > threshold throughout the domain.
        A cell that cannot prove this strict inequality remains unresolved;
        this routine does not infer a collision or feasibility from a midpoint.
        Dyadic routes record exact joint-domain coverage, including shared edges.
        """
        n = len(self.rig.chains[0].dofs)
        if (len(lower) != n or len(upper) != n or
                any(not math.isfinite(x) for x in (*lower, *upper, threshold)) or
                any(a > b for a,b in zip(lower, upper)) or
                type(max_cells) is not int or max_cells < 1 or
                type(max_depth) is not int or not 0 <= max_depth <= 80):
            raise ValueError('finite ordered joint domain and bounded budget required')
        original = [self.s(b)-self.s(a) for a,b in zip(lower,upper)]
        stack = [([self.iv.mpf([a,b]) for a,b in zip(lower,upper)], '', 0)]
        leaves, evaluated = [], 0
        while stack:
            box, route, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(route=route,status='unresolved',reason='cell_budget'))
                continue
            evaluated += 1
            value = self.gap(self.vertical(box))
            bound = [math.nextafter(float(value.a), -math.inf),math.nextafter(float(value.b), math.inf)]
            if value.a > self.s(threshold).b:
                leaves.append(dict(route=route,status='certified',gap_m=bound))
                continue
            if depth >= max_depth:
                leaves.append(dict(route=route,status='unresolved',reason='depth_budget',gap_m=bound))
                continue
            # Widest normalized joint side; splitting itself uses exact-real
            # interval endpoints, not rounded decimal coordinates.
            widths = [float((x.b-x.a)/w) if w.a > 0 else 0. for x,w in zip(box,original)]
            axis = max(range(n),key=lambda j: widths[j])
            if widths[axis] == 0:
                leaves.append(dict(route=route,status='unresolved',reason='zero_width',gap_m=bound))
                continue
            x = box[axis]; mid = (x.a+x.b)/2
            left, right = box[:], box[:]
            left[axis] = self.iv.mpf([x.a,mid.b])
            right[axis] = self.iv.mpf([mid.a,x.b])
            stack.extend([(right,route+str(axis)+'R',depth+1),(left,route+str(axis)+'L',depth+1)])
        return dict(status='certified' if all(z['status']=='certified' for z in leaves) else 'unresolved',
            threshold_m=threshold,evaluated_cells=evaluated,leaves=leaves,
            performance_accepted=False,physical_contact_certified=False)
