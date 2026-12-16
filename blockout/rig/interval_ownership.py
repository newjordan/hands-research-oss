"""Continuous exposed-key ownership, matching contact.on_key's spatial policy.

Opt-in exact-real proxy grade, NOT actuation/force/audio or full-hand acceptance.
In particular a thumb still needs the production controller's orientation gate.
Uses ContactIntervals' outward FK and Bernstein subdivision, but NOT its QA
10-um allowance or its different open/closed occlusion edges.
"""
import math
from dataclasses import asdict

from .interval_contact import Cell, ContactIntervals


class OwnershipIntervals(ContactIntervals):
    def ownership_predicates(self, pad, pitch):
        """Return (margin, strict) obligations and (outside, inside) occlusions.

        strict=True means >0, not >=0. Keeping this bit is essential at the
        open rear edge and at the CLOSED x edges of black-key occluders.
        Constants are frozen binary64 inputs followed by interval arithmetic.
        """
        key = self.keyboard[pitch]
        x, y, _ = pad
        s = self.s
        radius = s(key['w'])/2-s(key.get('gap', 0. if key['black'] else .0006))
        margins = {
            'x_left': (x-(s(key['x'])-radius), False),
            'x_right': (s(key['x'])+radius-x, False),
            'y_front': (y-s(key['y0']), False),
            'y_rear': (s(key['y0'])+s(key['l'])-y, True),
        }
        occlusions = []
        if not key['black']:
            # The production policy inspects adjacent MIDI keys, not all blacks.
            for p in (pitch-1, pitch+1):
                other = self.keyboard.get(p)
                if not other or not other['black']:
                    continue
                xf = x-(s(other['x'])-s(other['w'])/2)
                xr = s(other['x'])+s(other['w'])/2-x
                yf = y-s(other['y0'])
                yr = s(other['y0'])+s(other['l'])-y
                outside = xf.b < 0 or xr.b < 0 or yf.b < 0 or yr.b <= 0
                inside = xf.a >= 0 and xr.a >= 0 and yf.a >= 0 and yr.a > 0
                occlusions.append((bool(outside), bool(inside)))
        return margins, occlusions

    @staticmethod
    def _safe(value, strict):
        return value.a > 0 if strict else value.a >= 0

    @staticmethod
    def _failed(value, strict):
        return value.b <= 0 if strict else value.b < 0

    def classify(self, controls, finger, pitch, *, max_depth=18, max_cells=8191):
        if (type(max_depth) is not int or not 0 <= max_depth <= 40
                or type(max_cells) is not int or max_cells < 1):
            raise ValueError('positive cell budget and depth in [0,40] required')
        if type(finger) is not int or not 0 <= finger < 5 or pitch not in self.keyboard:
            raise ValueError('known digit and key required')
        if len(controls) != 3+len(self.rig.lo) or any(len(row) != 6 for row in controls):
            raise ValueError('complete quintic native coordinates required')
        if any(not (math.isfinite(float(x.a)) and math.isfinite(float(x.b)))
               for row in controls for x in row):
            raise ValueError('finite interval controls required')
        stack = [(controls, 0., 1., 0)]
        leaves, evaluated = [], 0
        while stack:
            c, lo, hi, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(Cell(lo, hi, 'unresolved', 'cell_budget'))
                continue
            evaluated += 1
            margins, occlusions = self.ownership_predicates(self.pad(self.box(c), finger), pitch)
            if (all(self._safe(v, strict) for v, strict in margins.values())
                    and all(out for out, _ in occlusions)):
                lower = math.nextafter(min(float(v.a) for v, _ in margins.values()), -math.inf)
                leaves.append(Cell(lo, hi, 'certified', 'strict_spatial_ownership', lower))
                continue
            pm, po = self.ownership_predicates(self.pad(self.midpoint(c), finger), pitch)
            failures = [name for name, (v, strict) in pm.items() if self._failed(v, strict)]
            if any(inside for _, inside in po):
                failures.append('black_key_occlusion')
            if failures:
                leaves.append(Cell(lo, hi, 'witnessed_violation', ','.join(failures)))
            elif depth >= max_depth:
                leaves.append(Cell(lo, hi, 'unresolved', 'depth_budget'))
            else:
                left, right = self.split(c)
                mid = (lo+hi)/2
                stack.extend([(right, mid, hi, depth+1), (left, lo, mid, depth+1)])
        leaves.sort(key=lambda c: c.start)
        fractions = {status: sum(c.end-c.start for c in leaves if c.status == status)
                     for status in ('certified', 'witnessed_violation', 'unresolved')}
        status = ('witnessed_violation' if fractions['witnessed_violation'] else
                  'unresolved' if fractions['unresolved'] else 'certified')
        return dict(status=status, evaluated_cells=evaluated, partition_fraction=fractions,
                    cells=[asdict(c) for c in leaves],
                    scope='contact.on_key spatial ownership ONLY; not thumb orientation or actuation')
