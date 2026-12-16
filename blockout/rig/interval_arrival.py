"""Conditional signed terminal-velocity exclusion; research only, never actuation.

Frozen binary64 inputs are exact reals, followed by outward interval operations.
A box that is not excluded is UNRESOLVED, not reachable. Target wrist/root fixed;
only the selected digit enters this necessary condition. No continuation, physical
onset, native-roundoff or whole-performance certificate is provided.
"""
import math

import numpy as np

from .interval_reach import ReachIntervals
from .interval_depression import DepressionIntervals
from .interval_upper import UpperKeyIntervals


class ArrivalIntervals(ReachIntervals):
    def upper_displacement(self, v, V, A, h):
        """Outward F(v,h) = integral_0^h min(V, v+A*s) ds; may be NEGATIVE."""
        switch = (V-v)/A
        slow = v*h+A*h*h/2
        capped = V*h-(V-v)**2/(2*A)
        if h.b <= switch.a:
            return slow
        if h.a >= switch.b:
            return capped
        return self.iv.mpf([min(slow.a, capped.a), max(slow.b, capped.b)])

    def terminal_velocity_forbidden(self, target, time, end, finger, pitch, limits,
                                    velocity_lower, velocity_upper, *, piano=None,
                                    environment_tolerance=None,
                                    possible_other_pitches=(), max_cells=8191,
                                    max_depth=24):
        """Exclude every path in a terminal digit-velocity box, conditionally.

        At end: exact target and l <= v_end <= u. At time: digit has NO key
        permission in upper-key mode (or pitch forbidden in pad-only mode).
        Every other possibly depressed key must be declared; its depth is free
        in [0,1]. Other digits need not be fixed. Caller establishes assumptions.

        q_end-F(u,h) <= q(time) <= q_end+F(-l,h), intersect position bounds.
        This follows from reversed acceleration and speed bounds; discarded
        correlations/intermediate constraints only enlarge the box. Velocity is
        absolutely continuous with bounded acceleration a.e. Wrist/root fixed.
        A complete exclusion is necessary-condition infeasibility, NOT safety.
        """
        n = 3+len(self.rig.lo)
        target = np.asarray(target, float)
        arrays = [np.asarray(getattr(limits, k), float)
                  for k in ('lower', 'upper', 'speed', 'acceleration')]
        if (target.shape != (n,) or not np.isfinite(target).all() or
                any(x.shape != (n,) or not np.isfinite(x).all() for x in arrays)):
            raise ValueError('complete finite target and limits required')
        lo, hi, speed, acc = arrays
        if (np.any(lo > hi) or np.any(target < lo) or np.any(target > hi) or
                np.any(speed <= 0) or np.any(acc <= 0)):
            raise ValueError('ordered position and positive rate bounds required')
        if (not all(math.isfinite(t) for t in (time, end)) or not time < end or
                type(finger) is not int or not 1 <= finger < 5 or pitch not in self.keyboard or
                type(max_cells) is not int or max_cells < 1 or
                type(max_depth) is not int or not 0 <= max_depth <= 40):
            raise ValueError('ordered horizon, non-thumb key and bounded budget required')
        ids = list(range(3+self.rig.sl[finger], 3+self.rig.sl[finger+1]))
        vl, vu = np.asarray(velocity_lower, float), np.asarray(velocity_upper, float)
        if (vl.shape != (len(ids),) or vu.shape != (len(ids),) or
                not np.isfinite(vl).all() or not np.isfinite(vu).all() or
                np.any(vl > vu) or np.any(vl < -speed[ids]) or np.any(vu > speed[ids])):
            raise ValueError('ordered finite digit-local terminal velocity bounds within speed limits required')
        possible_other_pitches = frozenset(possible_other_pitches)
        s, iv = self.s, self.iv
        upper = None
        if piano is not None:
            if (environment_tolerance is None or not math.isfinite(environment_tolerance) or
                    environment_tolerance < 0 or not possible_other_pitches <= self.keyboard.keys() or
                    pitch in possible_other_pitches):
                raise ValueError('finite tolerance and complete other-key declarations required')
            upper = UpperKeyIntervals(self.rig, np.eye(3), self.keyboard, piano)
            upper.bases, upper.iv = self.bases, self.iv
        elif environment_tolerance is not None or possible_other_pitches:
            raise ValueError('upper-key policy requires a piano')
        def outward(cell):
            return [[math.nextafter(float(x.a), -math.inf),
                     math.nextafter(float(x.b), math.inf)] for x in cell]
        common = dict(schema='terminal-velocity-forbidden-exclusion/v1',
            time=time, end=end, finger=finger, pitch=pitch,
            velocity_lower=vl.tolist(), velocity_upper=vu.tolist(),
            wrist_assumed_fixed=True, forbidden_at_time_assumed=True,
            digit_has_no_permission_assumed=upper is not None,
            possible_other_pitches=sorted(possible_other_pitches),
            environment_tolerance=environment_tolerance, performance_accepted=False,
            continuation_certified=False, native_roundoff_certified=False)
        h = s(end)-s(time)
        box = [s(x) for x in target]
        for k, j in enumerate(ids):
            down = self.upper_displacement(s(vu[k]), s(speed[j]), s(acc[j]), h)
            up = self.upper_displacement(-s(vl[k]), s(speed[j]), s(acc[j]), h)
            a = max(s(lo[j]).a, (s(target[j])-down).a)
            b = min(s(hi[j]).b, (s(target[j])+up).b)
            if a > b:
                return dict(**common, status='certified_infeasible',
                    exclusion_kind='rate_position_empty', empty_coordinate=j,
                    empty_bounds=[math.nextafter(float(a), -math.inf),
                                  math.nextafter(float(b), math.inf)],
                    initial_box=None, evaluated_cells=0, excluded_leaves=0,
                    unresolved_leaves=0, leaves=[], splits=[])
            box[j] = iv.mpf([a, b])
        initial = outward(box)
        stack, leaves, splits, evaluated = [(box, 0, '')], [], [], 0
        while stack:
            cell, depth, route = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(status='unresolved', reason='cell_budget', depth=depth, route=route))
                continue
            evaluated += 1
            reason, margin = None, None
            if upper is not None:
                depths = {p: iv.mpf([0, 1]) for p in possible_other_pitches}
                margin = upper.section_margin(finger, upper.sections(cell, finger)[-1],
                    environment_tolerance, depths, (None,)*5, ((False, False),)*5)
                if margin.b < 0:
                    reason = 'forced_unpermitted_upper_key_collision'
            if reason is None:
                hull, natural = self.support_hull(cell, finger), self.pad(cell, finger)
                bounds = [(max(a.a, b.a), min(a.b, b.b)) for a, b in zip(hull, natural)]
                if any(a > b for a, b in bounds):
                    raise ArithmeticError('disjoint purported pad enclosures')
                pad = iv.matrix([iv.mpf([a, b]) for a, b in bounds])
                if DepressionIntervals.key_state(self, pad, pitch) == 'violation':
                    reason = 'forced_forbidden_half_depression'
            if reason is not None:
                leaves.append(dict(status='excluded', reason=reason, depth=depth, route=route,
                    box=outward(cell), upper_margin=math.nextafter(float(margin.b), math.inf)
                    if margin is not None else None))
            elif depth >= max_depth or all(cell[j].delta == 0 for j in ids):
                leaves.append(dict(status='unresolved', reason='depth_or_singleton', depth=depth, route=route))
            else:
                j = max(ids, key=lambda i: float(cell[i].delta))
                mid = (cell[j].a+cell[j].b)/2
                left, right = cell.copy(), cell.copy()
                left[j], right[j] = iv.mpf([cell[j].a, mid.b]), iv.mpf([mid.a, cell[j].b])
                splits.append(dict(route=route, coordinate=int(j), midpoint=outward([mid])[0]))
                stack.extend([(right, depth+1, route+'R'), (left, depth+1, route+'L')])
        return dict(**common,
            status='certified_infeasible' if all(x['status']=='excluded' for x in leaves) else 'unresolved',
            exclusion_kind='forbidden_snapshot', initial_box=initial,
            evaluated_cells=evaluated, excluded_leaves=sum(x['status']=='excluded' for x in leaves),
            unresolved_leaves=sum(x['status']=='unresolved' for x in leaves), leaves=leaves, splits=splits)
