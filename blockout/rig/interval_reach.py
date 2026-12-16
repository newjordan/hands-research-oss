"""Opt-in necessary endpoint reachability for a REST-START fixed-wrist digit.

A certificate here is an INFEASIBILITY result, never permission to emit a note.
Each coordinate's acceleration/speed envelope encloses every possible endpoint;
interval subdivision then excludes held contact over that whole joint box.
Frozen binary64 model constants/inputs are exact reals. No native-roundoff,
uncertainty, full-skin, physical-onset or whole-performance guarantee is made.
"""
import math

import numpy as np

from .interval_contact import ContactIntervals
from .interval_depression import DepressionIntervals


class ReachIntervals(ContactIntervals):
    def terminal_rest_forbidden(self, target, time, end, finger, pitch, limits, *,
                                piano=None, environment_tolerance=None,
                                possible_other_pitches=(), max_cells=8191, max_depth=24):
        """Exclude reaching one REST-END target without earlier forbidden contact.

        Time reversal of the rest-start rate envelope encloses every possible
        pose at ``time`` for any path arriving at target with EXACTLY zero digit
        velocity at ``end``. The wrist and root rotation are fixed. Other digits
        do not enter this digit-local necessary condition. The caller must establish
        that pitch is forbidden at time; this method cannot grant permission.
        All boxes must force forbidden-half-depression or (in upper-key mode)
        a native distal-section upper-key collision while this digit has NO permission.
        possible_other_pitches must include every key any other digit may press
        at time. Their depths are freely enclosed in [0,1], not frozen from target.
        Exhaustion is unresolved. This is NOT exclusion of all held endpoints.
        """
        n = 3+len(self.rig.lo)
        target = np.asarray(target, float)
        arrays = [np.asarray(getattr(limits, k), float)
                  for k in ('lower', 'upper', 'speed', 'acceleration')]
        if (target.shape != (n,) or not np.isfinite(target).all() or
                any(x.shape != (n,) or not np.isfinite(x).all() for x in arrays)):
            raise ValueError('complete finite target pose and limits required')
        lo, hi, speed, acc = arrays
        if (np.any(lo > hi) or np.any(target < lo) or np.any(target > hi) or
                np.any(speed <= 0) or np.any(acc <= 0)):
            raise ValueError('ordered positions and positive kinematic bounds required')
        if (not all(math.isfinite(t) for t in (time, end)) or not time < end or
                type(finger) is not int or not 1 <= finger < 5 or pitch not in self.keyboard or
                type(max_cells) is not int or max_cells < 1 or
                type(max_depth) is not int or not 0 <= max_depth <= 40):
            raise ValueError('ordered horizon, non-thumb key and bounded budget required')
        possible_other_pitches = frozenset(possible_other_pitches)
        s, iv = self.s, self.iv
        upper = None
        if piano is not None:
            from .interval_upper import UpperKeyIntervals
            if (environment_tolerance is None or not math.isfinite(environment_tolerance)
                    or environment_tolerance < 0 or
                    not set(possible_other_pitches) <= self.keyboard.keys() or
                    pitch in possible_other_pitches):
                raise ValueError('finite environment tolerance and other-key permissions required')
            upper = UpperKeyIntervals(self.rig, np.eye(3), self.keyboard, piano)
            upper.bases, upper.iv = self.bases, self.iv
        elif environment_tolerance is not None or possible_other_pitches:
            raise ValueError('upper-key policy requires a piano')
        h = s(end)-s(time)
        indices = list(range(3+self.rig.sl[finger], 3+self.rig.sl[finger+1]))
        box = [s(x) for x in target]
        for j in indices:
            V, A = s(speed[j]), s(acc[j])
            switch = V/A
            if h.b <= switch.a:
                radius = A*h*h/2
            elif h.a >= switch.b:
                radius = V*h-V*V/(2*A)
            else:
                radius = iv.mpf([0, max((A*h*h/2).b, (V*h-V*V/(2*A)).b)])
            box[j] = iv.mpf([max(s(lo[j]).a, (s(target[j])-radius).a),
                             min(s(hi[j]).b, (s(target[j])+radius).b)])
        def outward(cell):
            return [[math.nextafter(float(x.a), -math.inf),
                     math.nextafter(float(x.b), math.inf)] for x in cell]
        initial_box = outward(box)
        stack, leaves, evaluated, splits = [(box, 0, '')], [], 0, []
        while stack:
            cell, depth, route = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(status='unresolved', reason='cell_budget', depth=depth, route=route))
                continue
            evaluated += 1
            reason, upper_margin = None, None
            if upper is not None:
                depths = {p: iv.mpf([0, 1]) for p in possible_other_pitches}
                # A single definitely failing native residual suffices. Restrict
                # to bone2/u1 for efficiency; no all-section safety claim is made.
                upper_margin = upper.section_margin(finger, upper.sections(cell, finger)[-1],
                    environment_tolerance, depths, (None,)*5, ((False, False),)*5)
                if upper_margin.b < 0:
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
                leaves.append(dict(status='excluded', reason=reason,
                                   depth=depth, route=route, box=outward(cell),
                                   upper_margin=math.nextafter(float(upper_margin.b), math.inf)
                                       if upper_margin is not None else None))
            elif depth >= max_depth or all(cell[j].delta == 0 for j in indices):
                leaves.append(dict(status='unresolved', reason='depth_or_singleton', depth=depth, route=route))
            else:
                j = max(indices, key=lambda i: float(cell[i].delta))
                mid = (cell[j].a+cell[j].b)/2
                left, right = cell.copy(), cell.copy()
                left[j] = iv.mpf([cell[j].a, mid.b])
                right[j] = iv.mpf([mid.a, cell[j].b])
                splits.append(dict(route=route, coordinate=int(j), midpoint=outward([mid])[0]))
                stack.extend([(right, depth+1, route+'R'), (left, depth+1, route+'L')])
        return dict(schema='terminal-rest-forbidden-exclusion/v1',
            status='certified_infeasible' if all(x['status']=='excluded' for x in leaves) else 'unresolved',
            time=time, end=end, finger=finger, pitch=pitch, initial_box=initial_box,
            evaluated_cells=evaluated, excluded_leaves=sum(x['status']=='excluded' for x in leaves),
            unresolved_leaves=sum(x['status']=='unresolved' for x in leaves), leaves=leaves, splits=splits,
            terminal_velocity_assumed_zero=True, wrist_assumed_fixed=True,
            forbidden_at_time_assumed=True, digit_has_no_permission_assumed=upper is not None,
            possible_other_pitches=sorted(possible_other_pitches),
            environment_tolerance=environment_tolerance, performance_accepted=False,
            native_roundoff_certified=False)

    def support_hull(self, box, finger):
        """Enclose the positive softmin average by its four support points' hull.

        This deliberately drops the weights, not their positivity: every true
        normalized softmin coordinate lies in this hull. Non-thumb only; these
        are the native elliptical support points, NOT bone tips/local effectors.
        """
        if finger == 0:
            raise ValueError('non-thumb support hull only')
        iv, s = self.iv, self.s
        ch = self.rig.chains[finger]
        W = self.array(self.bases[finger][0])
        H = self.array(self.bases[finger][1])+iv.matrix(box[:3])
        q = box[3+self.rig.sl[finger]:3+self.rig.sl[finger+1]]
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
            w, zp, zm = map(s, ch._sect_at(2, min(u, .95)))
            height = (zp+zm)/2
            centre = H+W[:, 1]*s(ch.L[2])*s(u)+W[:, 2]*(zp-zm)/2
            bx, bz = W[2, 0], W[2, 2]
            den = iv.sqrt((w*bx)**2+(height*bz)**2)+s(1e-12)
            P.append(centre-W[:, 0]*(w*w*bx/den)-W[:, 2]*(height*height*bz/den))
        return iv.matrix([iv.mpf([min(p[j].a for p in P), max(p[j].b for p in P)])
                          for j in range(3)])

    def rest_start_contact(self, q0, start, end, finger, pitch, hitpad,
                           minimum_depth, contact_tolerance, limits, *,
                           max_cells=8191, max_depth=24):
        """Exclude ALL endpoint configurations, not merely one interpolant.

        Assumptions: initial velocity is EXACTLY zero; every other digit and
        wrist coordinate is locked to q0; fixed root rotation. No terminal jet
        is assumed. |v_j|<=V_j, |a_j|<=A_j and position bounds imply
        |q_j(h)-q_j(0)| <= integral_0^h min(A_j*t,V_j) dt.
        Durations use exact-real differences of the supplied binary64 times.
        Ignoring environment/self/ownership can only enlarge the reachable set.
        """
        n = 3+len(self.rig.lo)
        q0 = np.asarray(q0, float)
        arrays = [np.asarray(getattr(limits, k), float)
                  for k in ('lower', 'upper', 'speed', 'acceleration')]
        if (q0.shape != (n,) or not np.isfinite(q0).all() or
                any(x.shape != (n,) or not np.isfinite(x).all() for x in arrays)):
            raise ValueError('complete finite native pose and limits required')
        lo, hi, speed, acc = arrays
        if (np.any(lo > hi) or np.any(q0 < lo) or np.any(q0 > hi) or
                np.any(speed <= 0) or np.any(acc <= 0)):
            raise ValueError('ordered positions and positive kinematic bounds required')
        if (not all(math.isfinite(t) for t in (start, end)) or not start < end or
                type(finger) is not int or not 1 <= finger < 5 or pitch not in self.keyboard or
                len(hitpad) != 2 or not all(math.isfinite(x) for x in hitpad) or hitpad[0] > hitpad[1] or
                not math.isfinite(minimum_depth) or not 0 <= minimum_depth <= 1 or
                not math.isfinite(contact_tolerance) or contact_tolerance < 0):
            raise ValueError('finite ordered horizon and non-thumb contact policy required')
        if (type(max_cells) is not int or max_cells < 1 or
                type(max_depth) is not int or not 0 <= max_depth <= 40):
            raise ValueError('bounded positive budget required')
        s, iv = self.s, self.iv
        h = s(end)-s(start)
        indices = list(range(3+self.rig.sl[finger], 3+self.rig.sl[finger+1]))
        box = [s(x) for x in q0]
        for j in indices:
            V, A = s(speed[j]), s(acc[j])
            # Outward min: both expressions agree at the switch; interval
            # uncertainty there uses the larger of the two possible uppers.
            switch = V/A
            if h.b <= switch.a:
                radius = A*h*h/2
            elif h.a >= switch.b:
                radius = V*h-V*V/(2*A)
            else:
                radius = iv.mpf([0, max((A*h*h/2).b, (V*h-V*V/(2*A)).b)])
            box[j] = iv.mpf([max(s(lo[j]).a, (s(q0[j])-radius).a),
                             min(s(hi[j]).b, (s(q0[j])+radius).b)])
        def outward(cell):
            return [[math.nextafter(float(x.a), -math.inf),
                     math.nextafter(float(x.b), math.inf)] for x in cell]
        initial_box = outward(box)
        stack = [(box, 0)]
        leaves, evaluated = [], 0
        while stack:
            cell, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(status='unresolved', reason='cell_budget', depth=depth))
                continue
            evaluated += 1
            pad = self.support_hull(cell, finger)
            margins, occlusions = self.margins(pad, pitch, hitpad, minimum_depth, contact_tolerance)
            failures = [name for name, value in margins.items() if value.b < 0]
            if any(inside for _, inside in occlusions):
                failures.append('black_key_occlusion')
            if failures:
                leaves.append(dict(status='excluded', reason=','.join(failures), depth=depth,
                    box=outward(cell),
                    margin_uppers={k: math.nextafter(float(margins[k].b), math.inf)
                                   for k in failures if k in margins}))
            elif depth >= max_depth:
                leaves.append(dict(status='unresolved', reason='depth_budget', depth=depth))
            else:
                j = max(indices, key=lambda i: float(cell[i].delta))
                mid = (cell[j].a+cell[j].b)/2
                left, right = cell.copy(), cell.copy()
                # Using both endpoints of an interval midpoint OVERLAPS children
                # if rounded, so subdivision cannot drop any real configuration.
                left[j] = iv.mpf([cell[j].a, mid.b])
                right[j] = iv.mpf([mid.a, cell[j].b])
                stack.extend([(right, depth+1), (left, depth+1)])
        return dict(schema='rest-start-contact-exclusion/v1',
            status='certified_infeasible' if all(x['status']=='excluded' for x in leaves) else 'unresolved',
            start=start, end=end, finger=finger, pitch=pitch, initial_box=initial_box,
            evaluated_cells=evaluated, excluded_leaves=sum(x['status']=='excluded' for x in leaves),
            unresolved_leaves=sum(x['status']=='unresolved' for x in leaves), leaves=leaves,
            initial_velocity_assumed_zero=True, other_coordinates_assumed_locked=True,
            terminal_velocity_constrained=False, performance_accepted=False,
            native_roundoff_certified=False)
