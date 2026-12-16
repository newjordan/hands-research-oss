"""Opt-in all-time upper-key residual grade, with pose-inferred moving keys.

Frozen binary64 model constants / exact-real interval extension. Uses the QA
pad ownership and inferred depth policy of piano_context_preparation_audit,
NOT production actuation. One allowed pitch per digit per temporal cell only.
No full-skin, bed, self/interhand, force, sound or performance certificate.
"""
import math

from .interval_contact import ContactIntervals
from .interval_keybed import KeybedIntervals


class UpperKeyIntervals(KeybedIntervals):
    def __init__(self, rig, rotation, keyboard, piano, *, dps=30):
        ContactIntervals.__init__(self, rig, rotation, keyboard, dps=dps)
        if not piano.SOFT_ENV:
            raise ValueError('native soft environment required')
        self.piano = piano

    @staticmethod
    def conjunction(requirements):
        """(definitely true, possibly true); each obligation is >=0 or >0."""
        definite = all(v.a > 0 if strict else v.a >= 0 for v, strict in requirements)
        possible = all(v.b > 0 if strict else v.b >= 0 for v, strict in requirements)
        return definite, possible

    def qa_ownership(self, pad, pitch):
        k, s = self.keyboard[pitch], self.s
        x, y, _ = pad
        radius = s(k['w'])/2-s(k.get('gap', 0. if k['black'] else .0006))+s(.00001)
        definite, possible = self.conjunction([
            (radius-abs(x-s(k['x'])), False),
            (y-s(k['y0'])+s(.00001), False),
            (s(k['y0'])+s(k['l'])+s(.00001)-y, False)])
        if not k['black']:
            for other in self.keyboard.values():
                if not other['black']:
                    continue
                inside, maybe_inside = self.conjunction([
                    (y-s(other['y0']), False),
                    (s(other['y0'])+s(other['l'])-y, False),
                    (s(other['w'])/2-abs(x-s(other['x'])), True)])
                definite = definite and not maybe_inside
                possible = possible and not inside
        return definite, possible

    def moving_keys(self, box, allowed):
        """Enclose depth/pressing policy; uncertain ownership includes no press."""
        depths, ownership = {}, []
        for f, pitch in enumerate(allowed):
            if pitch is None:
                ownership.append((False, False))
                continue
            pad, k = self.pad(box, f), self.keyboard[pitch]
            definite, possible = self.qa_ownership(pad, pitch)
            ownership.append((definite, possible))
            if not possible:
                continue
            lever = self.clip((self.s(k['y0'])+self.s(k['l'])-pad[1])/self.s(k['l']), 0., 1.)
            # Audit key_surface uses travel=.010, not a guessed key front depth.
            travel = self.s(.010)*lever
            denom = self.iv.mpf([max(self.s(1e-9).a, travel.a),
                                 max(self.s(1e-9).b, travel.b)])
            depth = self.clip((self.s(k['top'])-pad[2])/denom, 0., 1.)
            if not definite:
                depth = self.hull([self.s(0), depth])
            depths[pitch] = self.hull([depths[pitch], depth]) if pitch in depths else depth
        # Duplicate allowed pitches are rejected by classify; no lost max branch.
        return depths, ownership

    def surface(self, x, y, depths):
        """All native white floor/clamp and black searchsorted branches."""
        p, s = self.piano, self.s
        xl = (x+s(p._MID_C))/s(p.WHITE_W)
        lever = self.positive(s(p.WHITE_L)-self.clip(y, 0., p.WHITE_L))/s(p.WHITE_L)
        whites, n = [], len(p._WHITES)
        for i in range(n):
            if i and xl.b < i or i < n-1 and xl.a > i+1:
                continue
            def white(j):
                return -depths.get(p._WHITES[j], s(0))*s(p.KEY_TRAVEL)*lever
            f = xl-i
            z0, zn, zp = white(i), white(min(i+1, n-1)), white(max(i-1, 0))
            whites.append(z0+(zn-z0)*self.sigmoid((f-1)*s(p.WHITE_W)/s(p.SOFT_EDGE))
                          +(zp-z0)*self.sigmoid(-f*s(p.WHITE_W)/s(p.SOFT_EDGE)))
        base = self.hull(whites)
        options = []
        for k in range(len(p._BLACK_X)+1):
            if k and x.b < s(p._BLACK_X[k-1]).a:
                continue
            if k < len(p._BLACK_X) and x.a > s(p._BLACK_X[k]).b:
                continue
            z = base
            for kk in (k-1, k):
                if 0 <= kk < len(p._BLACK_X):
                    weight = self.sigmoid((s(p.BLACK_W)/2-abs(s(p._BLACK_X[kk])-x))/s(p.SOFT_EDGE))
                    weight *= self.sigmoid((y-s(p.WHITE_L-p.BLACK_L))/s(p.SOFT_EDGE))
                    zb = s(p.BLACK_H)-depths.get(p._BLACKS[kk], s(0))*s(p.KEY_TRAVEL)*self.positive(s(p.WHITE_L)-y)/s(p.BLACK_L)
                    z += weight*self.positive(zb-z)
            z = s(p.RAIL_Z)+(z-s(p.RAIL_Z))*self.sigmoid(y/s(p.SOFT_EDGE))
            options.append(z+(s(p.FALLBOARD_Z)-z)*self.sigmoid((y-s(p.FALLBOARD_Y))/s(p.SOFT_EDGE)))
        return self.hull(options)

    def give(self, finger, bone, u, c, w, pitch, owner):
        s, p = self.s, self.piano
        if pitch is None or not owner[1] or not (bone == 2 and u >= .5 or finger == 0 and bone >= 1):
            return s(0)
        k = self.keyboard[pitch]
        definite, possible = self.conjunction([
            (s(k['w'])/2-s(k['gap'])-abs(c[0]-s(k['x']))-s(.8)*w, False),
            (c[1]-s(k['y0']), False), (s(k['y0'])+s(k['l'])-c[1], True)])
        if not k['black']:
            for pitch2 in (pitch-1, pitch+1):
                neighbor = self.keyboard.get(pitch2)
                if neighbor and neighbor['black']:
                    inside, maybe_inside = self.conjunction([
                        (c[1]-s(neighbor['y0']), False), (s(p.WHITE_L)-c[1], True),
                        (s(neighbor['w'])/2+s(.8)*w-abs(c[0]-s(neighbor['x'])), True)])
                    definite = definite and not maybe_inside
                    possible = possible and not inside
        amount = s(p.THUMB_PRESS_GIVE if finger == 0 and bone >= 1 else p.OWN_KEY_GIVE)
        return (amount if definite and owner[0] else
                self.hull([s(0), amount]) if possible else s(0))

    def section_margin(self, finger, section, tolerance, depths, allowed, ownership):
        bone, u, c, low, w = section
        s = self.s
        if low.a > s(.02).b:
            return s(tolerance)
        probes = [self.surface(c[0]+s(dx)*s(.8)*w, c[1]+s(dy)*s(.8)*w, depths)
                  for dx, dy in ((0., 0.), (.8, 0.), (-.8, 0.), (0., .8), (0., -.8))]
        top = self.iv.mpf([max(z.a for z in probes), max(z.b for z in probes)])
        margin = s(tolerance)-self.positive(top-low-self.give(
            finger, bone, u, c, w, allowed[finger], ownership[finger]))
        # Native low>20mm skips only this residual. Equality remains active.
        return self.hull([margin, s(tolerance)]) if low.b > s(.02).a else margin

    def margins(self, coordinate_box, finger, environment_tolerance):
        depths, ownership = self.moving_keys(coordinate_box, self.allowed)
        return {f'bone{i}:u{u:g}': self.section_margin(finger, (i, u, c, low, w),
                    environment_tolerance, depths, self.allowed, ownership)
                for i, u, c, low, w in self.sections(coordinate_box, finger)}

    def classify(self, controls, finger, environment_tolerance, *, allowed,
                 max_depth=18, max_cells=8191):
        if (len(allowed) != 5 or any(p is not None and p not in self.keyboard for p in allowed)
                or len([p for p in allowed if p is not None]) != len(set(p for p in allowed if p is not None))):
            raise ValueError('five known, distinct allowed pitches or None required')
        self.allowed = tuple(allowed)
        result = super().classify(controls, finger, environment_tolerance,
                                  max_depth=max_depth, max_cells=max_cells)
        for cell in result['cells']:
            cell['reason'] = cell['reason'].replace('keybed', 'upper_key')
            if 'failing_margins' in cell:
                cell['failing_margins'] = {name: [math.nextafter(v[0], -math.inf),
                    math.nextafter(v[1], math.inf)] for name, v in cell['failing_margins'].items()}
        return result
