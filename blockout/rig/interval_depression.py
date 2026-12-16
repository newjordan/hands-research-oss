"""Opt-in continuous *native QA pad* unintended-depression grade.

Matches NativeMatrix.geometry_reasons: a forbidden key fails iff rig_qa's
10-um exposed footprint owns the pad AND z < key_surface(depth=.5). This is
NOT production contact.on_key, full skin, force, audio, or musical admission.
Frozen binary64 constants/exact-real arithmetic, as in interval_contact.
Permissions must be constant on each classified cell; the caller handles time.
"""
import math

from .interval_contact import ContactIntervals


class DepressionIntervals(ContactIntervals):
    def restrict_time(self, controls, start, end, lo, hi):
        """Outward de Casteljau restriction; no rounded re-fit of knot jets.

        Time is the exact-real affine interpolation of saved binary64 times;
        Hermite duration is the separately frozen binary64 subtraction, as in
        other interval grades. Rational event fractions are interval enclosed.
        """
        if not all(math.isfinite(t) for t in (start, end, lo, hi)) or not start <= lo < hi <= end:
            raise ValueError('ordered subinterval inside parent required')
        def split_at(c, u):
            left, right = [], []
            for row in c:
                levels = [row]
                while len(levels[-1]) > 1:
                    levels.append([(1-u)*a+u*b for a, b in zip(levels[-1], levels[-1][1:])])
                left.append([level[0] for level in levels])
                right.append([level[-1] for level in levels[::-1]])
            return left, right
        c = controls
        if lo > start:
            _, c = split_at(c, (self.s(lo)-self.s(start))/(self.s(end)-self.s(start)))
        if hi < end:
            c, _ = split_at(c, (self.s(hi)-self.s(lo))/(self.s(end)-self.s(lo)))
        return c

    def key_state(self, pad, pitch):
        """Return safe / violation / unresolved for every point in a pad box.

        Footprint limits are CLOSED. White occluders have OPEN x and CLOSED y.
        Half-travel equality is safe, since native failure uses strict z < top.
        """
        s, key = self.s, self.keyboard[pitch]
        x, y, z = pad
        radius = s(key['w'])/2-s(key.get('gap', 0. if key['black'] else .0006))+s(.00001)
        footprint = (x-(s(key['x'])-radius), s(key['x'])+radius-x,
                     y-s(key['y0'])+s(.00001), s(key['y0'])+s(key['l'])+s(.00001)-y)
        if any(v.b < 0 for v in footprint):
            return 'safe'
        lever = (s(key['y0'])+s(key['l'])-y)/s(key['l'])
        lever = self.iv.mpf([max(s(0).a, min(s(1).a, lever.a)),
                             max(s(0).b, min(s(1).b, lever.b))])
        height = z-(s(key['top'])-s(.5)*s(.010)*lever)
        if height.a >= 0:
            return 'safe'
        all_outside = True
        if not key['black']:
            for other in self.keyboard.values():
                if not other['black']:
                    continue
                xl, xr = s(other['x'])-s(other['w'])/2, s(other['x'])+s(other['w'])/2
                yf, yr = s(other['y0']), s(other['y0'])+s(other['l'])
                inside = x.a > xl.b and x.b < xr.a and y.a >= yf.b and y.b <= yr.a
                if inside:
                    return 'safe'
                outside = x.b <= xl.a or x.a >= xr.b or y.b < yf.a or y.a > yr.b
                all_outside = all_outside and outside
        if all(v.a >= 0 for v in footprint) and all_outside and height.b < 0:
            return 'violation'
        return 'unresolved'

    def pad_state(self, pad, allowed):
        states = {p: self.key_state(pad, p) for p in self.keyboard if p not in allowed}
        failed = [p for p, state in states.items() if state == 'violation']
        return (all(state == 'safe' for state in states.values()), failed)

    def classify(self, controls, finger, allowed=(), *, max_depth=18, max_cells=8191):
        if type(finger) is not int or not 0 <= finger < 5:
            raise ValueError('native digit 0..4 required')
        allowed = frozenset(allowed)
        if not allowed <= self.keyboard.keys():
            raise ValueError('unknown permitted key')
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
            safe, _ = self.pad_state(self.pad(self.box(c), finger), allowed)
            if safe:
                leaves.append(dict(start=lo, end=hi, status='certified', reason='every_forbidden_key_safe'))
                continue
            _, failed = self.pad_state(self.pad(self.midpoint(c), finger), allowed)
            if failed:
                leaves.append(dict(start=lo, end=hi, status='witnessed_violation',
                    reason='forbidden_half_depression', witness_fraction=(lo+hi)/2, pitches=failed))
            elif depth >= max_depth:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='depth_budget'))
            else:
                left, right = self.split(c)
                mid = (lo+hi)/2
                stack.extend([(right, mid, hi, depth+1), (left, lo, mid, depth+1)])
        leaves.sort(key=lambda c: c['start'])
        fractions = {status: sum(c['end']-c['start'] for c in leaves if c['status'] == status)
                     for status in ('certified', 'witnessed_violation', 'unresolved')}
        status = ('witnessed_violation' if fractions['witnessed_violation'] else
                  'unresolved' if fractions['unresolved'] else 'certified')
        return dict(status=status, evaluated_cells=evaluated, partition_fraction=fractions,
                    cells=leaves, finger=finger, allowed=sorted(allowed),
                    scope='native QA pad unintended depression ONLY; not actuation or performance')


def permission_schedule(proto, patch, start, end):
    """Split at EVERY relevant attack/release permission edge, not midpoint-only.

    Output open interiors plus explicit boundary singleton permissions. Closed
    interval classification of interiors uses their (possibly smaller) allowed
    sets also at endpoints. That is conservative, not endpoint undercoverage.
    Source times +/- leads follow the frozen binary64 native comparisons.
    """
    if not math.isfinite(start) or not math.isfinite(end) or not start < end:
        raise ValueError('finite ordered segment required')
    spec = proto['spec']
    lead, tail = spec['attack_lead'], spec['release_tail']
    if not all(math.isfinite(v) and v >= 0 for v in (lead, tail)):
        raise ValueError('finite nonnegative permission windows required')
    roles = patch['roles']
    if len(dict(roles)) != len(roles):
        raise ValueError('duplicate role source')
    records = proto['source_records']
    by_id = {r['source_id']: r for r in records}
    if len(by_id) != len(records) or not set(dict(roles)) <= by_id.keys():
        raise ValueError('missing or duplicate source record')
    windows, edges = [], {float(start), float(end)}
    for sid, f in roles:
        if type(f) is not int or not 0 <= f < 5:
            raise ValueError('native digit 0..4 required')
        r = by_id[sid]
        if not all(math.isfinite(r[k]) for k in ('start', 'end')) or not r['start'] < r['end']:
            raise ValueError('invalid duty interval')
        lo, hi = r['start']-lead, r['end']+tail
        if not math.isfinite(lo) or not math.isfinite(hi):
            raise ValueError('nonfinite permission window')
        windows.append((lo, hi, f, r['pitch']))
        edges.update(t for t in (lo, hi) if start < t < end)
    edges = sorted(edges)
    def at(t):
        return [sorted({p for lo, hi, digit, p in windows if digit == f and lo <= t <= hi}) for f in range(5)]
    cells = [dict(start=a, end=b, allowed=[sorted({p for lo, hi, digit, p in windows
             if digit == f and lo <= a and b <= hi}) for f in range(5)])
             for a, b in zip(edges, edges[1:])]
    return dict(cells=cells, boundaries=[dict(time=t, allowed=at(t)) for t in edges])
