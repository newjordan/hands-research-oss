"""Opt-in unique transverse native key-depth events; NOT acoustic note-on.

Conjoins existing whole-window crossing confinement with strictly signed dF/dt
on its bracket, where F=top-z-theta*travel*lever. Reuses analytic native pad
Jacobians, including normalized soft-min derivatives. Frozen-binary64/exact-real
nominal model only. No controller, policy, tolerance or motion changes.
"""
import math

from .interval_key_threshold import KeyThresholdIntervals, threshold_event
from .interval_pad_mean import CenteredPadArrivalIntervals
from .interval_path import _status


class KeyTransversalityIntervals(KeyThresholdIntervals):
    def directional(self, box, tangent, finger):
        if finger == 0:
            return self.pad_derivative(box, tangent)
        return CenteredPadArrivalIntervals.pad_directional(self, box, tangent, finger)

    def rate_bounds(self, controls, finger, pitch, threshold, duration, *, midpoint=False):
        """Physical seconds use exact supplied duration (possibly an interval).

        A support pole returns None, never a sampled or finite-difference pass.
        Root depth-rate bounds apply only WHERE F=0, not everywhere in the cell.
        """
        tangent = [[5*(b-a)/duration for a, b in zip(row, row[1:])]
                   for row in controls]
        box = self.midpoint(controls) if midpoint else self.box(controls)
        if midpoint:
            # midpoint supports arbitrary-degree controls, including quartic dq/dt.
            tangent = self.midpoint(tangent)
        else:
            tangent = self.box(tangent)
        pair = self.directional(box, tangent, finger)
        if pair is None:
            return None
        pad, derivative = pair
        key, s = self.keyboard[pitch], self.s
        lever = (s(key['y0'])+s(key['l'])-pad[1])/s(key['l'])
        f_rate = -derivative[2]+s(threshold)*s(.010)*derivative[1]/s(key['l'])
        root_rate = f_rate/(s(.010)*lever) if lever.a > 0 else None
        return pad, f_rate, root_rate

    def classify_rate(self, controls, finger, pitch, threshold, duration, *,
                      direction='increasing', max_depth=24, max_cells=8191):
        """Strict signed F rate AND native engagement on a CLOSED interval.

        Negative opposite rate at an engaged midpoint is a rigorous witness.
        Zero rate, support poles, ambiguous ownership and budgets are unresolved.
        Each child keeps the corresponding exact half-duration; dividing by the
        parent duration after subdivision would silently mis-scale physical rates.
        """
        if (type(finger) is not int or not 0 <= finger < 5 or
                type(pitch) is not int or pitch not in self.keyboard or
                type(threshold) not in (int, float) or not math.isfinite(threshold) or
                not 0 < threshold < 1 or direction not in ('increasing', 'decreasing')):
            raise ValueError('known digit/key, interior threshold and direction required')
        if (type(max_depth) is not int or not 0 <= max_depth <= 40 or
                type(max_cells) is not int or max_cells < 1):
            raise ValueError('bounded positive subdivision budget required')
        if (len(controls) != 3+len(self.rig.lo) or any(len(row) != 6 for row in controls) or
                any(not(math.isfinite(float(x.a)) and math.isfinite(float(x.b)))
                    for row in controls for x in row)):
            raise ValueError('finite complete native quintic controls required')
        h = self.iv.mpf(duration)
        if not(math.isfinite(float(h.a)) and math.isfinite(float(h.b))) or h.a <= 0:
            raise ValueError('finite strictly positive duration required')
        stack, leaves, evaluated = [(controls, h, 0., 1., 0)], [], 0
        sign = 1 if direction == 'increasing' else -1

        def bounds(x):
            return [math.nextafter(float(x.a), -math.inf),
                    math.nextafter(float(x.b), math.inf)]

        while stack:
            c, dt, lo, hi, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='cell_budget'))
                continue
            evaluated += 1
            pair = self.rate_bounds(c, finger, pitch, threshold, dt)
            if pair is not None:
                pad, rate, root_rate = pair
                if self.engaged(pad, pitch) and (sign*rate).a > 0:
                    leaves.append(dict(start=lo, end=hi, status='certified',
                        reason='engaged_strict_'+direction, signed_surface_rate_m_per_s=bounds(rate),
                        depth_rate_at_roots_per_s=bounds(root_rate)))
                    continue
            point = self.rate_bounds(c, finger, pitch, threshold, dt, midpoint=True)
            if point is not None and self.engaged(point[0], pitch) and (sign*point[1]).b < 0:
                leaves.append(dict(start=lo, end=hi, status='witnessed_violation',
                    reason='opposite_surface_rate', witness_fraction=(lo+hi)/2,
                    witness_surface_rate_m_per_s=bounds(point[1])))
            elif depth >= max_depth:
                leaves.append(dict(start=lo, end=hi, status='unresolved',
                                   reason='depth_budget_or_support_pole'))
            else:
                left, right = self.split(c)
                mid = (lo+hi)/2
                stack.extend([(right, dt/2, mid, hi, depth+1),
                              (left, dt/2, lo, mid, depth+1)])
        leaves.sort(key=lambda x: x['start'])
        return dict(status=_status(leaves), evaluated_cells=evaluated, cells=leaves,
                    finger=finger, pitch=pitch, threshold=threshold, direction=direction,
                    scope='engaged signed threshold surface rate ONLY; not sound or safety')


def transverse_event(g, candidate, source, finger, threshold, bracket, *,
                     max_depth=24, max_cells=8191):
    """Exactly one upward geometric crossing on the declared candidate window.

    Full prefix/below + suffix/above confines all roots; positive F rate on EVERY
    bracket piece gives strict monotonicity there. Original shared knot jets give
    continuity at joins. The rate is not required positive outside the bracket.
    Conjunction cannot replace the original independent full safety certificate.
    """
    import numpy as np
    # Match threshold_event's binary64 normalization before ANY subtraction.
    # Otherwise float32 timestamp arrays yield two different Hermite interpolants.
    normalized = dict(candidate)
    for key in ('times', 'coordinates', 'velocities', 'accelerations'):
        normalized[key] = np.asarray(candidate[key], float)
    confinement = threshold_event(g, normalized, source, finger, threshold, bracket,
                                 max_depth=max_depth, max_cells=max_cells)
    ci = KeyTransversalityIntervals(g.rig, g.rotation, g.keyboard)
    ts = normalized['times']
    q, v, a = [normalized[k] for k in ('coordinates', 'velocities', 'accelerations')]
    parts = []
    for i in range(len(ts)-1):
        lo, hi = max(ts[i], bracket[0]), min(ts[i+1], bracket[1])
        if lo < hi:
            B = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], ts[i+1]-ts[i])
            net = ci.restrict_time(B, ts[i], ts[i+1], lo, hi)
            result = ci.classify_rate(net, finger, confinement['pitch'], threshold,
                ci.s(hi)-ci.s(lo), max_depth=max_depth, max_cells=max_cells)
            parts.append(dict(segment=i, start=lo, end=hi, **result))
    if not parts:
        raise ValueError('nonempty bracket coverage required')
    status = _status([confinement]+parts)
    good = status == 'certified'
    root_bounds = [leaf['depth_rate_at_roots_per_s'] for part in parts for leaf in part['cells']
                   if leaf['status'] == 'certified']
    return dict(schema='native-transverse-key-threshold-event/v1', status=status,
        source=source, finger=finger, pitch=confinement['pitch'], threshold=threshold,
        horizon=[ts[0], ts[-1]], bracket=list(bracket), confinement=confinement, rate_parts=parts,
        root_uniqueness_certified=good, at_least_one_crossing=good,
        all_crossings_confined_to_bracket=good,
        depth_rate_at_unique_root_per_s=([min(b[0] for b in root_bounds), max(b[1] for b in root_bounds)]
                                        if good else None),
        evaluated_cells=confinement['evaluated_cells']+sum(p['evaluated_cells'] for p in parts),
        physical_note_on_certified=False, native_roundoff_certified=False,
        full_safety_certified=False, performance_accepted=False)
