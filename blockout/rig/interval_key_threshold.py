"""Research-only continuous engaged-pad key-depth threshold grades.

The threshold is an explicit diagnostic parameter, NOT a hammer/action model.
Uses contact.on_key's footprint, not rig_qa's expanded 10-um footprint. All
interval arithmetic follows the frozen-binary64/exact-real nominal contract.
No production hooks, implicit onset tolerance, or musical acceptance.
"""
import math

from .interval_contact_mean import MeanContactIntervals
from .interval_depression import DepressionIntervals
from .interval_path import _status


class KeyThresholdIntervals(MeanContactIntervals):
    restrict_time = DepressionIntervals.restrict_time

    def engaged(self, pad, pitch):
        """Sufficient all-points native on_key, with strictly positive lever.

        Native x edges are closed, front is closed, rear is open. Adjacent black
        occluders have closed x edges and half-open y. Uncertain engagement is
        never certified and never itself a depth-violation witness.
        """
        x, y, _ = pad
        s, k = self.s, self.keyboard[pitch]
        r = s(k['w'])/2-s(k.get('gap', 0. if k['black'] else .0006))
        if not (x.a >= (s(k['x'])-r).b and x.b <= (s(k['x'])+r).a
                and y.a >= s(k['y0']).b and y.b < (s(k['y0'])+s(k['l'])).a):
            return False
        if not k['black']:
            for p in (pitch-1, pitch+1):
                b = self.keyboard.get(p)
                if b and b['black']:
                    outside = (x.b < (s(b['x'])-s(b['w'])/2).a or
                               x.a > (s(b['x'])+s(b['w'])/2).b or
                               y.b < s(b['y0']).a or
                               y.a >= (s(b['y0'])+s(b['l'])).b)
                    if not outside:
                        return False
        return True

    def signed_depth(self, pad, pitch, threshold):
        """Sign of clipped native depth minus threshold on an engaged pad.

        No division or finite pivot lever is invented. For 0<threshold<1,
        sign(top-z-threshold*travel*lever) equals sign(depth-threshold).
        """
        k, s = self.keyboard[pitch], self.s
        lever = (s(k['y0'])+s(k['l'])-pad[1])/s(k['l'])
        return s(k['top'])-pad[2]-s(threshold)*s(.010)*lever

    def classify(self, controls, finger, pitch, threshold, relation, *,
                 max_depth=24, max_cells=8191):
        """Strict below/above or engaged-only grade over a CLOSED interval.

        Equality and uncertain engagement remain unresolved. A rejected cell
        contains a rigorously opposite-sign midpoint, not all-time violation.
        """
        if type(finger) is not int or not 0 <= finger < 5 or type(pitch) is not int or pitch not in self.keyboard:
            raise ValueError('known native digit and key required')
        if (type(threshold) not in (int, float) or not math.isfinite(threshold)
                or not 0 < threshold < 1 or relation not in ('below', 'above', 'engaged')):
            raise ValueError('strict interior threshold and known relation required')
        if (type(max_depth) is not int or not 0 <= max_depth <= 40 or
                type(max_cells) is not int or max_cells < 1):
            raise ValueError('bounded positive cell budget required')
        if (len(controls) != 3+len(self.rig.lo) or any(len(row) != 6 for row in controls)
                or any(not (math.isfinite(float(x.a)) and math.isfinite(float(x.b)))
                       for row in controls for x in row)):
            raise ValueError('finite complete native quintic controls required')
        stack, leaves, evaluated = [(controls, 0., 1., 0)], [], 0
        while stack:
            c, lo, hi, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='cell_budget'))
                continue
            evaluated += 1
            pad = self.enclose(c, finger)
            f = self.signed_depth(pad, pitch, threshold)
            ok = (relation == 'engaged' or (relation == 'below' and f.b < 0)
                  or (relation == 'above' and f.a > 0))
            if self.engaged(pad, pitch) and ok:
                leaves.append(dict(start=lo, end=hi, status='certified', reason='engaged_'+relation))
                continue
            point = self.pad(self.midpoint(c), finger)
            fp = self.signed_depth(point, pitch, threshold)
            opposite = ((relation == 'below' and fp.a > 0) or
                        (relation == 'above' and fp.b < 0))
            if self.engaged(point, pitch) and opposite:
                leaves.append(dict(start=lo, end=hi, status='witnessed_violation',
                                   reason='opposite_threshold_sign', witness_fraction=(lo+hi)/2))
            elif depth >= max_depth:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='depth_budget'))
            else:
                left, right = self.split(c)
                mid = (lo+hi)/2
                stack.extend([(right, mid, hi, depth+1), (left, lo, mid, depth+1)])
        return dict(status=_status(leaves), evaluated_cells=evaluated,
                    cells=sorted(leaves, key=lambda x: x['start']), finger=finger,
                    pitch=pitch, threshold=threshold, relation=relation,
                    scope='continuous engaged native pad depth ONLY; not hammer or performance')


def threshold_event(g, candidate, source, finger, threshold, bracket, *,
                    max_depth=24, max_cells=8191):
    """Certify ALL crossings confined to a supplied nonzero time bracket.

    Whole prefix strictly below, whole suffix strictly above, entire bracket
    engaged: continuity implies at least one crossing inside and none outside.
    Does NOT claim root uniqueness inside the bracket or physical note-on.
    At least one pre-bracket and one post-bracket instant must be covered.
    """
    import numpy as np
    ts = np.asarray(candidate['times'], float)
    q, v, a = [np.asarray(candidate[k], float) for k in
               ('coordinates', 'velocities', 'accelerations')]
    n = len(g.limits.lower)
    if (ts.ndim != 1 or len(ts) < 2 or not np.isfinite(ts).all()
            or not np.all(np.diff(ts) > 0) or
            any(x.shape != (len(ts), n) or not np.isfinite(x).all() for x in (q, v, a))):
        raise ValueError('finite ordered complete knot jets required')
    if (type(source) is not int or source not in g.by_id or
            [source, finger] not in [list(r) for r in candidate['roles']]):
        raise ValueError('declared known source/digit required')
    if (any(row[:3].tobytes() != q[0,:3].tobytes() for row in q)
            or np.any(v[:,:3] != 0) or np.any(a[:,:3] != 0)):
        raise ValueError('bit-identical fixed wrist and zero wrist jets required')
    if (len(bracket) != 2 or not all(math.isfinite(t) for t in bracket)
            or not ts[0] < bracket[0] < bracket[1] < ts[-1]):
        raise ValueError('nonempty interior crossing bracket required')
    ci = KeyThresholdIntervals(g.rig, g.rotation, g.keyboard)
    p = g.by_id[source].pitch
    parts = []
    ranges = [(float(ts[0]), bracket[0], 'below'),
              (bracket[0], bracket[1], 'engaged'),
              (bracket[1], float(ts[-1]), 'above')]
    for i, h in enumerate(np.diff(ts)):
        B = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(h))
        for lo, hi, relation in ranges:
            lo, hi = max(lo, float(ts[i])), min(hi, float(ts[i+1]))
            if lo < hi:
                net = ci.restrict_time(B, float(ts[i]), float(ts[i+1]), lo, hi)
                grade = ci.classify(net, finger, p, threshold, relation,
                                   max_depth=max_depth, max_cells=max_cells)
                parts.append(dict(segment=i, start=lo, end=hi, **grade))
    status = _status(parts)
    return dict(schema='native-engaged-key-threshold-event/v1', status=status,
                source=source, finger=finger, pitch=p, threshold=threshold,
                bracket=list(bracket), parts=parts,
                evaluated_cells=sum(c['evaluated_cells'] for c in parts),
                all_crossings_confined_to_bracket=status == 'certified',
                at_least_one_crossing=status == 'certified', root_uniqueness_certified=False,
                physical_note_on_certified=False, performance_accepted=False,
                native_roundoff_certified=False)
