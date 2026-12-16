"""Opt-in nominal clipped-depth boundary events (0 or 1), not piano action.

F_b=top-z-b*travel*lever is the UNCLIPPED boundary surface. In particular,
F_0<0 means raw depth<0, not clipped depth<0. Full footprint engagement is
required even in the zero-depth phase; footprint acquisition is not proved.
"""
import math

from .interval_key_depth_rate import KeyDepthRateIntervals
from .interval_path import _status


class KeyBoundaryIntervals(KeyDepthRateIntervals):
    def classify_boundary(self, controls, finger, pitch, boundary, relation,
                          duration, *, max_depth=24, max_cells=8191):
        """Closed-cell strict surface sign or signed rate, AND engagement.

        Opposite-sign engaged midpoints witness failure of this predicate, not
        all-time failure. Clipping boundaries use the raw surface; never ask for
        impossible strict clipped depth<0 or >1. Uncertainty stays unresolved.
        """
        if (type(finger) is not int or not 0 <= finger < 5 or
                type(pitch) is not int or pitch not in self.keyboard or
                type(boundary) not in (int, float) or boundary not in (0, 1) or
                relation not in ('below', 'above', 'increasing', 'decreasing')):
            raise ValueError('known native digit/key, boundary 0 or 1, and relation required')
        if (type(max_depth) is not int or not 0 <= max_depth <= 40 or
                type(max_cells) is not int or max_cells < 1):
            raise ValueError('bounded positive subdivision budget required')
        if (len(controls) != 3+len(self.rig.lo) or any(len(row) != 6 for row in controls) or
                any(not(math.isfinite(float(x.a)) and math.isfinite(float(x.b)))
                    for row in controls for x in row)):
            raise ValueError('finite complete native quintic controls required')
        h = self.iv.mpf(duration)
        if not(math.isfinite(float(h.a)) and math.isfinite(float(h.b))) or h.a <= 0:
            raise ValueError('finite strictly positive physical duration required')
        is_rate = relation in ('increasing', 'decreasing')
        sign = 1 if relation in ('above', 'increasing') else -1

        def enclosure(c, dt, midpoint=False):
            if is_rate:
                pair = self.rate_bounds(c, finger, pitch, boundary, dt, midpoint=midpoint)
                if pair is None or pair[2] is None:
                    return None
                pad, value, root_rate = pair
            else:
                pad = self.pad(self.midpoint(c), finger) if midpoint else self.enclose(c, finger)
                value, root_rate = self.signed_depth(pad, pitch, boundary), None
            return pad, value, root_rate

        def bounds(x):
            return [math.nextafter(float(x.a), -math.inf),
                    math.nextafter(float(x.b), math.inf)]

        def active(pair):
            return pair is not None and self.engaged(pair[0], pitch)

        stack, leaves, evaluated = [(controls, h, 0., 1., 0)], [], 0
        while stack:
            c, dt, lo, hi, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='cell_budget'))
                continue
            evaluated += 1
            pair = enclosure(c, dt)
            if active(pair) and (sign*pair[1]).a > 0:
                leaf = dict(start=lo, end=hi, status='certified',
                            reason='engaged_raw_boundary_'+relation)
                leaf['surface_rate_m_per_s' if is_rate else 'surface_m'] = bounds(pair[1])
                if is_rate:
                    leaf['raw_depth_rate_at_roots_per_s'] = bounds(pair[2])
                leaves.append(leaf)
                continue
            point = enclosure(c, dt, midpoint=True)
            if active(point) and (sign*point[1]).b < 0:
                leaves.append(dict(start=lo, end=hi, status='witnessed_violation',
                    reason='opposite_raw_boundary_'+relation, witness_fraction=(lo+hi)/2,
                    witness_value=bounds(point[1])))
            elif depth >= max_depth:
                leaves.append(dict(start=lo, end=hi, status='unresolved',
                                   reason='depth_budget_engagement_or_support_pole'))
            else:
                left, right = self.split(c)
                mid = (lo+hi)/2
                stack.extend([(right, dt/2, mid, hi, depth+1),
                              (left, dt/2, lo, mid, depth+1)])
        leaves.sort(key=lambda x: x['start'])
        return dict(status=_status(leaves), evaluated_cells=evaluated, cells=leaves,
                    finger=finger, pitch=pitch, boundary=boundary, relation=relation,
                    scope='engaged raw clipping-boundary surface ONLY; not action or safety')


def _prepare(g, candidate, source, finger):
    import numpy as np
    ts = np.asarray(candidate['times'], float)
    q, v, a = [np.asarray(candidate[k], float) for k in
               ('coordinates', 'velocities', 'accelerations')]
    n = len(g.limits.lower)
    if (ts.ndim != 1 or len(ts) < 2 or not np.isfinite(ts).all() or
            not np.all(np.diff(ts) > 0) or
            any(x.shape != (len(ts), n) or not np.isfinite(x).all() for x in (q, v, a))):
        raise ValueError('finite ordered complete binary64-normalized knot jets required')
    if (type(source) is not int or type(finger) is not int or not 0 <= finger < 5 or
            source not in g.by_id or
            [source, finger] not in [list(r) for r in candidate['roles']]):
        raise ValueError('declared known source/digit required')
    if (any(row[:3].tobytes() != q[0, :3].tobytes() for row in q) or
            np.any(v[:, :3] != 0) or np.any(a[:, :3] != 0)):
        raise ValueError('bit-identical fixed wrist and zero wrist jets required')
    return ts, q, v, a


def _pieces(g, data, finger, pitch, boundary, ranges, max_depth, max_cells):
    ts, q, v, a = data
    ci, parts = KeyBoundaryIntervals(g.rig, g.rotation, g.keyboard), []
    for i in range(len(ts)-1):
        B = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(ts[i+1]-ts[i]))
        for start, end, relation in ranges:
            lo, hi = max(float(ts[i]), start), min(float(ts[i+1]), end)
            if lo < hi:
                net = ci.restrict_time(B, float(ts[i]), float(ts[i+1]), lo, hi)
                grade = ci.classify_boundary(net, finger, pitch, boundary, relation,
                    ci.s(hi)-ci.s(lo), max_depth=max_depth, max_cells=max_cells)
                parts.append(dict(segment=i, start=lo, end=hi, **grade))
    if not parts:
        raise ValueError('nonempty original-segment coverage required')
    return parts


def boundary_window(g, candidate, source, finger, boundary, relation, window, *,
                    max_depth=24, max_cells=8191):
    """Explicit closed surface query, e.g. boundary=1/below excludes saturation."""
    data = _prepare(g, candidate, source, finger)
    ts = data[0]
    if (len(window) != 2 or not all(math.isfinite(t) for t in window) or
            not ts[0] <= window[0] < window[1] <= ts[-1]):
        raise ValueError('nonempty closed window inside candidate required')
    pitch = g.by_id[source].pitch
    parts = _pieces(g, data, finger, pitch, boundary, [(window[0], window[1], relation)],
                    max_depth, max_cells)
    return dict(schema='native-key-clipping-boundary-window/v1', status=_status(parts),
        source=source, finger=finger, pitch=pitch, boundary=boundary, relation=relation,
        window=list(window), parts=parts, evaluated_cells=sum(p['evaluated_cells'] for p in parts),
        leaves=sum(len(p['cells']) for p in parts), performance_accepted=False,
        mechanical_keybed_safety_certified=False)


def boundary_event(g, candidate, source, finger, boundary, bracket, *,
                   direction='increasing', max_depth=24, max_cells=8191):
    """Unique raw boundary crossing over the ENTIRE saved candidate horizon.

    Prefix/suffix strict opposite signs plus strict bracket rate prove existence,
    confinement and uniqueness. Shared knot positions give continuity; physical
    derivatives are piecewise one-sided at knots. A root inside a single ORIGINAL
    segment is transverse and thus clipped depth is continuous but not C1 there:
    one one-sided rate is zero, the other nonzero. At a bracket that crosses an
    original knot, do NOT claim the non-C1 theorem under frozen durations.
    """
    data = _prepare(g, candidate, source, finger)
    ts = data[0]
    if direction not in ('increasing', 'decreasing'):
        raise ValueError('known crossing direction required')
    if (len(bracket) != 2 or not all(math.isfinite(t) for t in bracket) or
            not ts[0] < bracket[0] < bracket[1] < ts[-1]):
        raise ValueError('nonempty interior boundary bracket required')
    prefix, suffix = ('below', 'above') if direction == 'increasing' else ('above', 'below')
    ranges = [(float(ts[0]), bracket[0], prefix),
              (bracket[0], bracket[1], direction),
              (bracket[1], float(ts[-1]), suffix)]
    pitch = g.by_id[source].pitch
    parts = _pieces(g, data, finger, pitch, boundary, ranges, max_depth, max_cells)
    good = _status(parts) == 'certified'
    rates = [l['raw_depth_rate_at_roots_per_s'] for p in parts if p['relation'] == direction
             for l in p['cells'] if l['status'] == 'certified']
    rate_parts = [p for p in parts if p['relation'] == direction]
    in_one_segment = (len(rate_parts) == 1 and
                      ts[rate_parts[0]['segment']] < bracket[0] < bracket[1] <
                      ts[rate_parts[0]['segment']+1])
    return dict(schema='native-key-clipping-boundary-event/v1', status=_status(parts),
        source=source, finger=finger, pitch=pitch, boundary=boundary, direction=direction,
        horizon=[float(ts[0]), float(ts[-1])], bracket=list(bracket), parts=parts,
        evaluated_cells=sum(p['evaluated_cells'] for p in parts),
        leaves=sum(len(p['cells']) for p in parts), root_uniqueness_certified=good,
        all_crossings_confined_to_bracket=good, at_least_one_crossing=good,
        raw_depth_rate_at_unique_root_per_s=([min(r[0] for r in rates), max(r[1] for r in rates)]
                                            if good else None),
        clipped_depth_continuous_at_unique_root=good,
        clipped_depth_not_C1_at_unique_root=bool(good and in_one_segment),
        derivative_claim_requires_original_segment_interior=True,
        footprint_acquisition_certified=False, physical_note_on_certified=False,
        native_roundoff_certified=False, full_safety_certified=False,
        performance_accepted=False)
