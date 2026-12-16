"""Opt-in actual native normalized key-depth speed, not threshold-surface speed.

Strict engagement and 0<D<1 are required on every certified closed cell, so the
clipped native key depth agrees with D=(top-z)/(.010*lever). Frozen binary64 data,
exact-real interval model only; no action, acoustic, uncertainty or safety claim.
"""
import math

from .interval_key_transversality import KeyTransversalityIntervals
from .interval_path import _status


class KeyDepthRateIntervals(KeyTransversalityIntervals):
    def depth_kinematics(self, pad, derivative, pitch):
        """Return actual D, D', vertical-only rate, and lever correction.

        D' = (-z'*ell + (top-z)*y'/L) / (travel*ell**2).
        No fixed threshold substitutes for D here. A nonpositive/uncertain lever
        returns None; engagement and clipping-interior checks belong to the caller.
        """
        s, key = self.s, self.keyboard[pitch]
        length, travel = s(key['l']), s(.010)
        lever = (s(key['y0'])+length-pad[1])/length
        if lever.a <= 0:
            return None
        height = s(key['top'])-pad[2]
        depth = height/(travel*lever)
        rate = (-derivative[2]*lever+height*derivative[1]/length)/(travel*lever**2)
        vertical = -derivative[2]/(travel*lever)
        correction = depth*derivative[1]/(length*lever)
        return depth, rate, vertical, correction

    def depth_rate_bounds(self, controls, finger, pitch, duration, *, midpoint=False):
        tangent = [[5*(b-a)/duration for a, b in zip(row, row[1:])]
                   for row in controls]
        box = self.midpoint(controls) if midpoint else self.box(controls)
        tangent = self.midpoint(tangent) if midpoint else self.box(tangent)
        pair = self.directional(box, tangent, finger)
        if pair is None:
            return None
        pad, derivative = pair
        kinematics = self.depth_kinematics(pad, derivative, pitch)
        return None if kinematics is None else (pad, *kinematics)

    def classify_depth_rate(self, controls, finger, pitch, duration, *,
                            direction='increasing', max_depth=24, max_cells=8191):
        """Strict signed actual depth rate AND engagement AND 0<D<1.

        An opposite signed rate at an engaged, unclipped midpoint is a witness of
        this contract's violation only. Zero rate, clipping, poles and resources
        fail closed. All children inherit half the parent's physical duration.
        """
        if (type(finger) is not int or not 0 <= finger < 5 or
                type(pitch) is not int or pitch not in self.keyboard or
                direction not in ('increasing', 'decreasing')):
            raise ValueError('known native digit/key and direction required')
        if (type(max_depth) is not int or not 0 <= max_depth <= 40 or
                type(max_cells) is not int or max_cells < 1):
            raise ValueError('bounded positive subdivision budget required')
        if (len(controls) != 3+len(self.rig.lo) or any(len(row) != 6 for row in controls) or
                any(not(math.isfinite(float(x.a)) and math.isfinite(float(x.b)))
                    for row in controls for x in row)):
            raise ValueError('finite complete native quintic interval controls required')
        h = self.iv.mpf(duration)
        if not(math.isfinite(float(h.a)) and math.isfinite(float(h.b))) or h.a <= 0:
            raise ValueError('finite strictly positive physical duration required')
        stack, leaves, evaluated = [(controls, h, 0., 1., 0)], [], 0
        sign = 1 if direction == 'increasing' else -1

        def bounds(x):
            return [math.nextafter(float(x.a), -math.inf),
                    math.nextafter(float(x.b), math.inf)]

        def active(pair):
            return (pair is not None and self.engaged(pair[0], pitch)
                    and pair[1].a > 0 and pair[1].b < 1)

        while stack:
            c, dt, lo, hi, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='cell_budget'))
                continue
            evaluated += 1
            pair = self.depth_rate_bounds(c, finger, pitch, dt)
            if active(pair) and (sign*pair[2]).a > 0:
                leaves.append(dict(start=lo, end=hi, status='certified',
                    reason='engaged_unclipped_strict_'+direction,
                    normalized_depth=bounds(pair[1]), depth_rate_per_s=bounds(pair[2]),
                    vertical_only_rate_per_s=bounds(pair[3]),
                    lever_correction_per_s=bounds(pair[4])))
                continue
            point = self.depth_rate_bounds(c, finger, pitch, dt, midpoint=True)
            if active(point) and (sign*point[2]).b < 0:
                leaves.append(dict(start=lo, end=hi, status='witnessed_violation',
                    reason='opposite_actual_depth_rate', witness_fraction=(lo+hi)/2,
                    witness_depth=bounds(point[1]), witness_depth_rate_per_s=bounds(point[2])))
            elif depth >= max_depth:
                leaves.append(dict(start=lo, end=hi, status='unresolved',
                                   reason='depth_budget_engagement_clipping_or_pole'))
            else:
                left, right = self.split(c)
                mid = (lo+hi)/2
                stack.extend([(right, dt/2, mid, hi, depth+1),
                              (left, dt/2, lo, mid, depth+1)])
        leaves.sort(key=lambda x: x['start'])
        return dict(status=_status(leaves), evaluated_cells=evaluated, cells=leaves,
            finger=finger, pitch=pitch, direction=direction,
            scope='engaged interior normalized key-depth rate ONLY; not sound or safety')


def depth_rate_stroke(g, candidate, source, finger, window, *, direction='increasing',
                      max_depth=24, max_cells=8191):
    """Classify EVERY original-segment intersection with a closed time window."""
    import numpy as np
    ts = np.asarray(candidate['times'], float)
    q, v, a = [np.asarray(candidate[k], float) for k in
               ('coordinates', 'velocities', 'accelerations')]
    n = len(g.limits.lower)
    if (ts.ndim != 1 or len(ts) < 2 or not np.isfinite(ts).all() or
            not np.all(np.diff(ts) > 0) or
            any(x.shape != (len(ts), n) or not np.isfinite(x).all() for x in (q, v, a))):
        raise ValueError('finite ordered complete knot jets required')
    if (type(source) is not int or type(finger) is not int or not 0 <= finger < 5 or
            source not in g.by_id or
            [source, finger] not in [list(r) for r in candidate['roles']]):
        raise ValueError('declared known source/digit required')
    if (any(row[:3].tobytes() != q[0, :3].tobytes() for row in q) or
            np.any(v[:, :3] != 0) or np.any(a[:, :3] != 0)):
        raise ValueError('bit-identical fixed wrist and zero wrist jets required')
    if (len(window) != 2 or not all(math.isfinite(t) for t in window) or
            not ts[0] <= window[0] < window[1] <= ts[-1]):
        raise ValueError('nonempty closed window inside candidate required')
    ci = KeyDepthRateIntervals(g.rig, g.rotation, g.keyboard)
    pitch, parts = g.by_id[source].pitch, []
    for i in range(len(ts)-1):
        lo, hi = max(float(ts[i]), window[0]), min(float(ts[i+1]), window[1])
        if lo < hi:
            B = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(ts[i+1]-ts[i]))
            net = ci.restrict_time(B, float(ts[i]), float(ts[i+1]), lo, hi)
            grade = ci.classify_depth_rate(net, finger, pitch, ci.s(hi)-ci.s(lo),
                direction=direction, max_depth=max_depth, max_cells=max_cells)
            parts.append(dict(segment=i, start=lo, end=hi, **grade))
    if not parts:
        raise ValueError('nonempty original-segment coverage required')
    status = _status(parts)
    good = status == 'certified'
    leaves = [leaf for part in parts for leaf in part['cells']]
    return dict(schema='native-interior-key-depth-rate/v1', status=status,
        source=source, finger=finger, pitch=pitch, window=list(window), direction=direction,
        parts=parts, evaluated_cells=sum(p['evaluated_cells'] for p in parts), leaves=len(leaves),
        strict_depth_monotonicity_certified=good,
        depth_rate_per_s=([min(l['depth_rate_per_s'][0] for l in leaves),
                           max(l['depth_rate_per_s'][1] for l in leaves)] if good else None),
        physical_note_on_certified=False, native_roundoff_certified=False,
        full_safety_certified=False, performance_accepted=False)
