"""Opt-in endpoint-REGION compatibility of hold onset and an earlier depth guard.

This is a necessary-condition exclusion, NOT a trajectory or note certificate.
Unlike interval_arrival this covers a caller-declared box of onset endpoints.
At each endpoint cell we either exclude held contact or prove EVERY pose allowed
by a speed-only backward tube already owns and half-depresses the target key.
Ignoring acceleration, collisions and other digits enlarges possibilities.
All endpoints in the declared domain must be excluded for certified_infeasible;
resource exhaustion or surviving cells remain unresolved, never feasible.
Native binary64 constants are exact reals; hardware roundoff is not certified.
"""
import math

import numpy as np

from .interval_reach import ReachIntervals
from .interval_depression import DepressionIntervals


class TimingCompatibilityIntervals(ReachIntervals):
    @staticmethod
    def _exact(cell):
        """Exact dyadic interval endpoints; display boxes are not proof domains."""
        return [[list(a) for a in x._mpi_] for x in cell]

    def _split_coordinate(self, cell, ids):
        choices = []
        for j in ids:
            mid = (cell[j].a+cell[j].b)/2
            for cut in (mid.a, mid.b):
                if cell[j].a < cut < cell[j].b:
                    choices.append((j, cut))
                    break
        if not choices:
            return None
        j, cut = max(choices, key=lambda item: cell[item[0]].delta.b)
        left, right = cell.copy(), cell.copy()
        left[j] = self.iv.mpf([cell[j].a, cut])
        right[j] = self.iv.mpf([cut, cell[j].b])
        return j, cut, left, right

    def _earlier_guard_tree(self, tube, ids, finger, pitch, max_cells, max_depth):
        """Every earlier pose must violate; any survivor prevents exclusion."""
        stack, leaves, splits, evaluated = [(tube, 0, '')], [], [], 0
        while stack:
            cell, depth, route = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(route=route, status='unresolved', reason='cell_budget'))
                continue
            evaluated += 1
            state = DepressionIntervals.key_state(self, self._pad_bound(cell, finger), pitch)
            if state == 'violation':
                leaves.append(dict(route=route, status='excluded', reason='forced_owned_half_depth'))
            elif depth >= max_depth or state == 'safe':
                leaves.append(dict(route=route, status='unresolved', reason=state))
            else:
                split = self._split_coordinate(cell, ids)
                if split is None:
                    leaves.append(dict(route=route, status='unresolved', reason='precision_limit'))
                    continue
                j, cut, left, right = split
                splits.append(dict(route=route, coordinate=j, cut_exact=list(cut._mpi_[0])))
                stack.extend([(right, depth+1, route+'R'), (left, depth+1, route+'L')])
        return dict(initial_box_exact=self._exact(tube), splits=splits, leaves=leaves,
                    evaluated_cells=evaluated,
                    status='excluded' if all(x['status']=='excluded' for x in leaves) else 'unresolved')

    def _pad_bound(self, box, finger):
        natural, hull = self.pad(box, finger), self.support_hull(box, finger)
        bounds = [(max(a.a, b.a), min(a.b, b.b)) for a, b in zip(natural, hull)]
        if any(a > b for a, b in bounds):
            raise ArithmeticError('disjoint native-pad enclosures')
        return self.iv.matrix([self.iv.mpf([a, b]) for a, b in bounds])

    def classify(self, reference, endpoint_lower, endpoint_upper, time, onset,
                 finger, pitch, hitpad, minimum_depth, contact_tolerance, limits,
                 *, max_cells=8191, max_depth=36, tube_max_cells=1, tube_max_depth=28):
        """Fixed wrist/rotation and non-thumb digit; no terminal velocity assumed.

        Full native-length endpoint bounds are required. Non-digit coordinates
        must be singleton reference values. A guard violation includes definite
        geometric ownership; leaving ownership is NOT presumed impossible.
        Uses exact-real onset-time, not a rounded precomputed duration.
        """
        n = 3+len(self.rig.lo)
        ref, low, high = [np.asarray(x, float) for x in
                          (reference, endpoint_lower, endpoint_upper)]
        ll, uu, vv, aa = [np.asarray(getattr(limits, k), float) for k in
                           ('lower', 'upper', 'speed', 'acceleration')]
        if any(x.shape != (n,) or not np.isfinite(x).all()
               for x in (ref, low, high, ll, uu, vv, aa)):
            raise ValueError('finite full native coordinates and limits required')
        if (np.any(ll > uu) or np.any(low > high) or np.any(low < ll) or
                np.any(high > uu) or np.any(ref < ll) or np.any(ref > uu) or
                np.any(vv <= 0) or np.any(aa <= 0)):
            raise ValueError('ordered in-limit domain and positive rates required')
        if (type(finger) is not int or not 1 <= finger < 5 or pitch not in self.keyboard or
                not all(math.isfinite(t) for t in (time, onset)) or not time < onset or
                len(hitpad) != 2 or not all(math.isfinite(x) for x in hitpad) or hitpad[0] > hitpad[1] or
                not math.isfinite(minimum_depth) or not 0 <= minimum_depth <= 1 or
                not math.isfinite(contact_tolerance) or contact_tolerance < 0 or
                type(max_cells) is not int or max_cells < 1 or
                type(max_depth) is not int or not 0 <= max_depth <= 64 or
                type(tube_max_cells) is not int or tube_max_cells < 1 or
                type(tube_max_depth) is not int or not 0 <= tube_max_depth <= 64):
            raise ValueError('valid non-thumb role, horizon, policy and budgets required')
        ids = list(range(3+self.rig.sl[finger], 3+self.rig.sl[finger+1]))
        other = [j for j in range(n) if j not in ids]
        if np.any(low[other] != ref[other]) or np.any(high[other] != ref[other]):
            raise ValueError('non-digit coordinates must be locked to reference')
        s, iv = self.s, self.iv
        h = s(onset)-s(time)
        box = [iv.mpf([s(a).a, s(b).b]) for a, b in zip(low, high)]

        def outward(cell):
            return [[math.nextafter(float(x.a), -math.inf),
                     math.nextafter(float(x.b), math.inf)] for x in cell]

        stack, leaves, splits, evaluated, guard_trees = [(box, 0, '')], [], [], 0, []
        while stack:
            cell, depth, route = stack.pop()
            reason = None
            if evaluated >= max_cells:
                leaves.append(dict(status='unresolved', reason='cell_budget', route=route, depth=depth))
                continue
            evaluated += 1
            m, oc = self.margins(self._pad_bound(cell, finger), pitch, hitpad,
                                minimum_depth, contact_tolerance)
            failing = [name for name, val in m.items() if val.b < 0]
            if failing or any(inside for _, inside in oc):
                reason = 'no_onset_contact:' + ','.join(failing or ['black_occlusion'])
            else:
                tube = cell.copy()
                for j in ids:
                    tube[j] = iv.mpf([max(s(ll[j]).a, (cell[j]-s(vv[j])*h).a),
                                      min(s(uu[j]).b, (cell[j]+s(vv[j])*h).b)])
                guard = self._earlier_guard_tree(tube, ids, finger, pitch, tube_max_cells, tube_max_depth)
                if guard['status'] == 'excluded':
                    reason = 'forced_earlier_owned_half_depth'
                guard_trees.append(dict(endpoint_route=route, **guard))
            if reason is not None:
                leaves.append(dict(status='excluded', reason=reason, route=route, depth=depth,
                                   box=outward(cell)))
            elif depth >= max_depth or all(cell[j].delta == 0 for j in ids):
                leaves.append(dict(status='unresolved', reason='depth_or_singleton', route=route, depth=depth,
                                   box=outward(cell)))
            else:
                split = self._split_coordinate(cell, ids)
                if split is None:
                    leaves.append(dict(status='unresolved', reason='precision_limit', route=route, depth=depth))
                    continue
                j, cut, left, right = split
                splits.append(dict(route=route, coordinate=j, cut_exact=list(cut._mpi_[0])))
                stack.extend([(right, depth+1, route+'R'), (left, depth+1, route+'L')])
        return dict(schema='endpoint-region-timing-compatibility/v1',
            status='certified_infeasible' if all(x['status'] == 'excluded' for x in leaves) else 'unresolved',
            time=time, onset=onset, finger=finger, pitch=pitch,
            hitpad=list(hitpad), minimum_depth=minimum_depth, contact_tolerance=contact_tolerance,
            initial_box=[[float(a),float(b)] for a,b in zip(low,high)],
            initial_box_exact=self._exact(box),
            diagnostic_box_enclosures_not_certified_domains=True,
            digit_indices=ids, evaluated_cells=evaluated, guard_trees=guard_trees,
            excluded_leaves=sum(x['status'] == 'excluded' for x in leaves),
            unresolved_leaves=sum(x['status'] == 'unresolved' for x in leaves),
            leaves=leaves, splits=splits, wrist_assumed_fixed=True,
            endpoint_region_not_single_endpoint=bool(np.any(low != high)),
            acceleration_used=False, speed_tube_only=True,
            guard_forbidden_at_time_assumed=True, native_roundoff_certified=False,
            physical_note_on_certified=False, performance_accepted=False)
