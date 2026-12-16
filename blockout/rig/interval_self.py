"""Opt-in all-time native finger skin-tube clearance proxy; NOT full skin.

Uses frozen binary64 rig constants as exact reals, and ContactIntervals' local
outward arithmetic. Native chooses minimum AXIS distance among five candidates,
not minimum skin clearance. Every possible winning candidate is enclosed; ties
are hulled. No epsilon geometry, changed policy or production hooks.
"""
import math

from .interval_contact import ContactIntervals


class SelfIntervals(ContactIntervals):
    def hull(self, values):
        return self.iv.mpf([min(v.a for v in values), max(v.b for v in values)])

    def clip(self, x, lo=0., hi=1.):
        lo, hi = self.s(lo), self.s(hi)
        return self.iv.mpf([max(lo.a, min(hi.a, x.a)), max(lo.b, min(hi.b, x.b))])

    @staticmethod
    def dot(a, b):
        return sum(x*y for x, y in zip(a, b))

    @staticmethod
    def norm2(a):
        return sum(x**2 for x in a)

    def geometry(self, box, fingers):
        """Native _skin_geometry, with common wrist translation cancelled.

        This cancellation is exact over the real-valued proxy, NOT over every
        binary64 native subtraction path. Keep native pair order for fallback.
        """
        out = {}
        for f in fingers:
            ch = self.rig.chains[f]
            W, H = (self.array(x) for x in self.bases[f])
            q = box[3+self.rig.sl[f]:3+self.rig.sl[f+1]]
            k = 0
            for i, bone in enumerate(ch.bones):
                H = H+W*self.array(ch.off[i])
                R = self.array(ch.rel[i])
                nd = sum(d[0] == bone for d in ch.dofs)
                for j in range(nd):
                    R = R*self.rotation(ch.dofs[k+j][2], q[k+j])
                k += nd
                W = W*R
                if (f, i) not in self.rig._skin_ids:
                    continue
                idx = self.rig._skin_ids.index((f, i))
                sec = self.rig._skin_sections[idx, 1]
                centre = H+W[:, 2]*(self.s(sec[1])-self.s(sec[2]))/2
                length = self.s(self.rig._skin_length[idx])
                start = centre+W[:, 1]*length*self.s(self.rig._skin_start[idx])
                end = centre+W[:, 1]*length*self.s(self.rig._skin_end[idx])
                out[idx] = (start, end, W)
        return out

    def radius(self, idx, fraction, normal, W):
        s = self.s
        u = s(self.rig._skin_start[idx])+fraction*(s(self.rig._skin_end[idx])-s(self.rig._skin_start[idx]))
        options = []
        for k in (0, 1):
            # Native k=(u>.5): closed over-enclosures at the piece boundary.
            if (k == 0 and u.a > s(.5).b) or (k == 1 and u.b <= s(.5).a):
                continue
            domain = self.iv.mpf([max(u.a, s(.5).a) if k else u.a,
                                  u.b if k else min(u.b, s(.5).b)])
            # Freeze the native binary64 branch-knot construction (not .1+.4
            # performed in exact arithmetic). Section interpolation is outward.
            blend = self.clip((domain-s(.1+.4*k))/s(.4))
            sec = [s(a)*(1-blend)+s(b)*blend for a, b in zip(
                self.rig._skin_sections[idx, k], self.rig._skin_sections[idx, k+1])]
            nx, ny, nz = [self.dot(normal, W[:, j]) for j in range(3)]
            options.append(self.iv.sqrt((sec[0]*nx)**2+((sec[1]+sec[2])/2*nz)**2
                                        +(s(.002*self.rig.sk.scale)*ny)**2))
        return self.hull(options)

    def candidate_clearance(self, ia, ib, sa, tb, delta, d2, geometry):
        distance = self.iv.sqrt(d2)
        eta = self.s(1e-10)
        normals = []
        if distance.a < eta.b:
            normals.append(geometry[ia][2][:, 0])
        if distance.b >= eta.a:
            denominator = self.iv.mpf([max(eta.a, distance.a), distance.b])
            normals.append(delta/denominator)
        return self.hull([distance-self.radius(ia, sa, n, geometry[ia][2])
                         -self.radius(ib, tb, n, geometry[ib][2]) for n in normals])

    def pair_clearance(self, box, pair):
        ia, ib = map(int, pair)
        fingers = sorted({self.rig._skin_ids[i][0] for i in (ia, ib)})
        g = self.geometry(box, fingers)
        p, pend, _ = g[ia]
        q, qend, _ = g[ib]
        u, v, w = pend-p, qend-q, p-q
        aa, bb, cc, dd, ee = self.norm2(u), self.dot(u, v), self.norm2(v), self.dot(u, w), self.dot(v, w)
        # If over-enclosure loses positive segment lengths, subdivision must
        # recover them; never invent a denominator or admit this box.
        if aa.a <= 0 or cc.a <= 0:
            return self.iv.mpf([-math.inf, math.inf])
        zero, one = self.s(0), self.s(1)
        candidates = [(zero, self.clip(ee/cc), True),
                      (one, self.clip((ee+bb)/cc), True),
                      (self.clip(-dd/aa), zero, True),
                      (self.clip((bb-dd)/aa), one, True)]
        den = aa*cc-bb**2
        threshold = self.s(1e-16)
        if den.b > threshold.a:
            restricted = self.iv.mpf([max(den.a, threshold.a), den.b])
            raw_s, raw_t = (bb*ee-cc*dd)/restricted, (aa*ee-bb*dd)/restricted
            if raw_s.b >= 0 and raw_s.a <= 1 and raw_t.b >= 0 and raw_t.a <= 1:
                sa = self.iv.mpf([max(zero.a, raw_s.a), min(one.b, raw_s.b)])
                tb = self.iv.mpf([max(zero.a, raw_t.a), min(one.b, raw_t.b)])
                universal = (den.a > threshold.b and raw_s.a >= 0 and raw_s.b <= 1
                             and raw_t.a >= 0 and raw_t.b <= 1)
                candidates.append((sa, tb, universal))
        rows = []
        for sa, tb, universal in candidates:
            delta = w+sa*u-tb*v
            rows.append((sa, tb, delta, self.norm2(delta), universal))
        upper = min(d2.b for _, _, _, d2, universal in rows if universal)
        possible = [self.candidate_clearance(ia, ib, sa, tb, delta, d2, g)
                    for sa, tb, delta, d2, _ in rows if d2.a <= upper]
        return self.hull(possible)

    def classify(self, controls, pair_index, minimum_clearance, *, max_depth=18, max_cells=4095):
        if type(pair_index) is not int or not 0 <= pair_index < len(self.rig._skin_pairs):
            raise ValueError('known native skin pair index required')
        if not math.isfinite(minimum_clearance):
            raise ValueError('finite signed minimum clearance required')
        if type(max_depth) is not int or not 0 <= max_depth <= 40 or type(max_cells) is not int or max_cells < 1:
            raise ValueError('positive bounded cell budget and depth in [0,40] required')
        if len(controls) != 3+len(self.rig.lo) or any(len(row) != 6 for row in controls):
            raise ValueError('complete native quintic coordinates required')
        if any(not (math.isfinite(float(z.a)) and math.isfinite(float(z.b))) for row in controls for z in row):
            raise ValueError('finite interval controls required')
        pair = self.rig._skin_pairs[pair_index]
        stack, cells, evaluated = [(controls, 0., 1., 0)], [], 0
        while stack:
            c, lo, hi, depth = stack.pop()
            row = dict(start=lo, end=hi)
            if evaluated >= max_cells:
                cells.append(dict(row, status='unresolved', reason='cell_budget'))
                continue
            evaluated += 1
            margin = self.pair_clearance(self.box(c), pair)-self.s(minimum_clearance)
            if margin.a >= 0:
                cells.append(dict(row, status='certified', reason='native_skin_pair',
                                  lower_margin=math.nextafter(float(margin.a), -math.inf)))
                continue
            point = self.pair_clearance(self.midpoint(c), pair)-self.s(minimum_clearance)
            if point.b < 0:
                cells.append(dict(row, status='witnessed_violation', reason='native_skin_pair',
                    witness_fraction=(lo+hi)/2,
                      witness_margin=[math.nextafter(float(point.a), -math.inf),
                                      math.nextafter(float(point.b), math.inf)]))
            elif depth >= max_depth:
                cells.append(dict(row, status='unresolved', reason='depth_budget'))
            else:
                left, right = self.split(c)
                mid = (lo+hi)/2
                stack.extend([(right, mid, hi, depth+1), (left, lo, mid, depth+1)])
        fractions = {s: sum(c['end']-c['start'] for c in cells if c['status'] == s)
                     for s in ('certified', 'witnessed_violation', 'unresolved')}
        status = ('witnessed_violation' if fractions['witnessed_violation'] else
                  'unresolved' if fractions['unresolved'] else 'certified')
        return dict(status=status, evaluated_cells=evaluated, partition_fraction=fractions,
                    cells=sorted(cells, key=lambda c: c['start']))
