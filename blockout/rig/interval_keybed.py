"""Continuous native mechanical-keybed subgrade; no synthesis or admission.

Extends the frozen-binary64/exact-real scope of interval_contact. Encloses ALL
12 native elliptical section samples per requested digit, and all five native
heightfield probes per sample. The probe displacement is .8*(.8*width), exactly
as in piano._key_env -> surface_under_soft_v. No pad/pressing exemptions apply
to the mechanical bed. Upper key surfaces, self/interhand, full mesh, force and
musical timing are deliberately NOT graded here.
"""
import math

from .interval_contact import ContactIntervals


class KeybedIntervals(ContactIntervals):
    def __init__(self, rig, rotation, keyboard, piano, *, dps=30):
        super().__init__(rig, rotation, keyboard, dps=dps)
        if not piano.SOFT_ENV or not math.isfinite(piano.KEYBED_STOP_W) or piano.KEYBED_STOP_W <= 0:
            raise ValueError('native positive-weight soft mechanical stop required')
        self.piano = piano

    def hull(self, values):
        return self.iv.mpf([min(v.a for v in values), max(v.b for v in values)])

    def clip(self, value, lo, hi):
        lo, hi = self.s(lo), self.s(hi)
        return self.iv.mpf([max(lo.a, min(hi.a, value.a)), max(lo.b, min(hi.b, value.b))])

    def positive(self, value):
        return self.iv.mpf([max(self.s(0).a, value.a), max(self.s(0).b, value.b)])

    def sigmoid(self, value):
        return 1/(1+self.iv.exp(-self.clip(value, -40., 40.)))

    def floor(self, x, y):
        """Enclose native surface_soft_v at all-ones white/black depths.

        White neighbor mixing vanishes algebraically because all white depths
        are one. Enumerate every possible searchsorted branch; no nearest-key
        guess from the midpoint is allowed. Branch domains may overlap at an
        edge; the hull is conservative, never a false certificate.
        """
        p, s = self.piano, self.s
        base = -s(p.KEY_TRAVEL)*self.positive(s(p.WHITE_L)-self.clip(y, 0., p.WHITE_L))/s(p.WHITE_L)
        zb = s(p.BLACK_H)-s(p.KEY_TRAVEL)*self.positive(s(p.WHITE_L)-y)/s(p.BLACK_L)
        yb = self.sigmoid((y-s(p.WHITE_L-p.BLACK_L))/s(p.SOFT_EDGE))
        options = []
        bx = p._BLACK_X
        for k in range(len(bx)+1):
            # numpy.searchsorted(..., side='left'): bx[k-1] < x <= bx[k].
            if k and x.b < s(bx[k-1]).a:
                continue
            if k < len(bx) and x.a > s(bx[k]).b:
                continue
            z = base
            for kk in (k-1, k):
                if 0 <= kk < len(bx):
                    weight = self.sigmoid((s(p.BLACK_W)/2-abs(s(bx[kk])-x))/s(p.SOFT_EDGE))*yb
                    z = z+weight*self.positive(zb-z)
            z = s(p.RAIL_Z)+(z-s(p.RAIL_Z))*self.sigmoid(y/s(p.SOFT_EDGE))
            z = z+(s(p.FALLBOARD_Z)-z)*self.sigmoid((y-s(p.FALLBOARD_Y))/s(p.SOFT_EDGE))
            options.append(z)
        return self.hull(options)

    def sections(self, coordinate_box, finger):
        """Enclose Chain.samples, including the true ellipse lowest z (no epsilon)."""
        ch = self.rig.chains[finger]
        W = self.array(self.bases[finger][0])
        H = self.array(self.bases[finger][1])+self.iv.matrix(coordinate_box[:3])
        q = coordinate_box[3+self.rig.sl[finger]:3+self.rig.sl[finger+1]]
        k, out = 0, []
        for i, bone in enumerate(ch.bones):
            H = H+W*self.array(ch.off[i])
            R = self.array(ch.rel[i])
            nd = sum(d[0] == bone for d in ch.dofs)
            for j in range(nd):
                R = R*self.rotation(ch.dofs[k+j][2], q[k+j])
            k += nd
            W = W*R
            for u in (.2, .5, .8, 1.):
                w, zp, zm = map(self.s, ch._sect_at(i, min(u, .95)))
                c = H+W[:, 1]*self.s(ch.L[i])*self.s(u)+W[:, 2]*(zp-zm)/2
                low = c[2]-self.iv.sqrt((w*W[2, 0])**2+(((zp+zm)/2)*W[2, 2])**2)
                out.append((i, u, c, low, w))
        return out

    def margins(self, coordinate_box, finger, environment_tolerance):
        p, s = self.piano, self.s
        allowance = s(p.KEYBED_COMPLIANCE)+s(environment_tolerance)/self.iv.sqrt(s(p.KEYBED_STOP_W))
        result = {}
        for i, u, c, low, w in self.sections(coordinate_box, finger):
            # Native bed residual is sqrt(weight)*max(floor-low-compliance,0).
            # Do not take the ordinary environment tolerance as bed penetration.
            # Native low>0.02 fast path only skips the upper-surface residual,
            # NOT this mechanical-bed residual.
            probes = [self.floor(c[0]+s(dx)*s(.8)*w, c[1]+s(dy)*s(.8)*w)
                      for dx, dy in ((0., 0.), (.8, 0.), (-.8, 0.), (0., .8), (0., -.8))]
            floor = self.iv.mpf([max(v.a for v in probes), max(v.b for v in probes)])
            result[f'bone{i}:u{u:g}'] = low+allowance-floor
        return result

    def classify(self, controls, finger, environment_tolerance, *, max_depth=18, max_cells=8191):
        if type(finger) is not int or not 0 <= finger < 5:
            raise ValueError('native digit 0..4 required')
        if not math.isfinite(environment_tolerance) or environment_tolerance < 0:
            raise ValueError('finite nonnegative native residual tolerance required')
        if type(max_depth) is not int or not 0 <= max_depth <= 40 or type(max_cells) is not int or max_cells < 1:
            raise ValueError('bounded positive cell budget and depth in [0,40] required')
        if len(controls) != 3+len(self.rig.lo) or any(len(row) != 6 for row in controls):
            raise ValueError('complete native quintic coordinates required')
        if any(not (math.isfinite(float(v.a)) and math.isfinite(float(v.b))) for row in controls for v in row):
            raise ValueError('finite interval controls required')
        stack = [(controls, 0., 1., 0)]
        leaves, evaluated = [], 0
        while stack:
            c, lo, hi, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='cell_budget'))
                continue
            evaluated += 1
            margins = self.margins(self.box(c), finger, environment_tolerance)
            if all(v.a >= 0 for v in margins.values()):
                leaves.append(dict(start=lo, end=hi, status='certified', reason='all_keybed_sections',
                    lower_margin=math.nextafter(min(float(v.a) for v in margins.values()), -math.inf)))
                continue
            pm = self.margins(self.midpoint(c), finger, environment_tolerance)
            failed = {name: [float(v.a), float(v.b)] for name, v in pm.items() if v.b < 0}
            if failed:
                leaves.append(dict(start=lo, end=hi, status='witnessed_violation', reason='keybed_section',
                    witness_fraction=(lo+hi)/2, failing_margins=failed))
            elif depth >= max_depth:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='depth_budget'))
            else:
                left, right = self.split(c)
                mid = (lo+hi)/2
                stack.extend([(right, mid, hi, depth+1), (left, lo, mid, depth+1)])
        fractions = {status: sum(c['end']-c['start'] for c in leaves if c['status'] == status)
                      for status in ('certified', 'witnessed_violation', 'unresolved')}
        status = ('witnessed_violation' if fractions['witnessed_violation'] else
                  'unresolved' if fractions['unresolved'] else 'certified')
        return dict(status=status, evaluated_cells=evaluated, partition_fraction=fractions,
                    cells=sorted(leaves, key=lambda c: c['start']))
