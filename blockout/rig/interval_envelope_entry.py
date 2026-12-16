"""Research-only sampled-section acquisition, separate from pad acquisition.

Extends UpperKeyIntervals' frozen-binary64/exact-real model, not full skin or
physical piano contact. Explicit policies prevent silently applying the new
permission to a left-side temporal cell. No production defaults are changed.
"""
import math

from .interval_upper import UpperKeyIntervals


class EnvelopeEntryIntervals(UpperKeyIntervals):
    def validate_policy(self, allowed):
        if (len(allowed) != 5 or any(p is not None and p not in self.keyboard for p in allowed)
                or len([p for p in allowed if p is not None]) != len(set(p for p in allowed if p is not None))):
            raise ValueError('five distinct known pitches or None required')
        return tuple(allowed)

    def states(self, box, finger, *, allowed, tolerance):
        """Native section residuals for an EXPLICIT, temporally constant policy.

        signed_penetration is surface-low BEFORE give and clamping. It is not
        the actual residual when give applies, and not whole-skin penetration.
        The ordinary and bed residuals remain separate obligations.
        """
        allowed = self.validate_policy(allowed)
        if type(finger) is not int or not 0 <= finger < 5:
            raise ValueError('native digit required')
        if not math.isfinite(tolerance) or tolerance < 0:
            raise ValueError('finite nonnegative tolerance required')
        if (len(box) != 3+len(self.rig.lo) or any(
                not (math.isfinite(float(x.a)) and math.isfinite(float(x.b))) for x in box)):
            raise ValueError('complete finite native coordinate box required')
        depths, ownership = self.moving_keys(box, allowed)
        result = {}
        for section in self.sections(box, finger):
            bone, u, c, low, w = section
            probes = [self.surface(c[0]+self.s(dx)*self.s(.8)*w,
                                   c[1]+self.s(dy)*self.s(.8)*w, depths)
                      for dx, dy in ((0., 0.), (.8, 0.), (-.8, 0.), (0., .8), (0., -.8))]
            top = self.iv.mpf([max(z.a for z in probes), max(z.b for z in probes)])
            give = self.give(finger, bone, u, c, w, allowed[finger], ownership[finger])
            result[f'bone{bone}:u{u:g}'] = dict(
                low=low, top=top, signed_penetration=top-low, give=give,
                margin=self.section_margin(finger, section, tolerance, depths, allowed, ownership))
        return result

    @staticmethod
    def sign_bracket(left, right):
        """Existence ONLY, conditional on continuity over caller's bracket.

        No tolerance inflation, no uniqueness or first-contact claim. Endpoint
        enclosures containing zero stay unresolved; reversing signs fails.
        """
        if left.b < 0 and right.a > 0:
            return 'crossing_exists_if_continuous'
        if left.a > 0 or right.b < 0:
            return 'witnessed_wrong_endpoint_sign'
        return 'unresolved'

    def constant_policy_grade(self, controls, finger, tolerance, *, allowed,
                              start, end, joins=(), max_depth=18, max_cells=8191):
        """Reject empty windows and interior policy/curve joins, never bridge them.

        Controls must already be exact restrictions to [start,end]. Endpoint
        policy is explicit; a left-policy closure at a permission edge is NOT
        the actual closed-boundary policy. Caller owns that temporal assignment.
        """
        if (not all(math.isfinite(t) for t in (start, end)) or end <= start
                or any(not math.isfinite(t) or start < t < end for t in joins)):
            raise ValueError('nonempty finite single-policy single-curve window required')
        self.validate_policy(allowed)
        return self.classify(controls, finger, tolerance, allowed=allowed,
                             max_depth=max_depth, max_cells=max_cells)
