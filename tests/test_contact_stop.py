"""Exact necessary-stop semantics and flat-contact polynomial identities."""
from fractions import Fraction as F
import math
import unittest

from blockout.rig.contact_stop import flat_contact_map, stop_window


class ContactStopTests(unittest.TestCase):
    def test_distinct_coordinate_braking_and_restart_obstructions_combine(self):
        r = stop_window(0., 1., [0.7, 0.], [0., 0.6], [1., 1.], [0., 1.])
        self.assertEqual(r['status'], 'certified_infeasible')
        self.assertEqual((r['left_limiter'], r['right_limiter']), (0, 1))
        self.assertLess(F(r['necessary_slack_s']['exact']), 0)

    def test_fixed_event_bracket_excludes_otherwise_possible_stop(self):
        self.assertEqual(stop_window(0., 1., [0.5], [0.], [1.], [0.1, 0.2])['status'], 'certified_infeasible')
        self.assertEqual(stop_window(0., 1., [0.5], [0.], [1.], [0., 1.])['status'], 'unresolved')

    def test_equality_and_zero_endpoints_never_certify_feasibility(self):
        for left, right, bracket in [(0.5, 0.5, [0., 1.]), (0., 0., [0., 1.]),
                                      (0.5, 0., [0.5, 0.5])]:
            r = stop_window(0., 1., [left], [right], [1.], bracket)
            self.assertEqual(r['status'], 'unresolved')
            self.assertFalse(r['feasible_motion_certified'])
            self.assertFalse(r['performance_accepted'])

    def test_binary64_constants_not_decimal_rounded(self):
        x = math.nextafter(0.5, math.inf)
        r = stop_window(0., 1., [x], [0.5], [1.], [0., 1.])
        self.assertEqual(F(r['necessary_slack_s']['exact']), F(0.5)-F(x))
        self.assertEqual(r['status'], 'certified_infeasible')

    def test_bad_inputs_rejected(self):
        args = (0., 1., [0.], [0.], [1.], [0., 1.])
        for index, bad in [(0, True), (1, math.inf), (1, 0.), (2, []),
                           (3, [0., 0.]), (4, [0.]), (4, [-1.]),
                           (5, [0.8, 0.2]), (5, [-0.1, 1.]), (5, [0.])]:
            changed = list(args); changed[index] = bad
            with self.assertRaises(ValueError):
                stop_window(*changed)
        with self.assertRaises(ValueError):
            stop_window(*args, coordinates=[True])

    def test_flat_map_exact_endpoint_and_contact_jets(self):
        for x in (F(-1), F(1)):
            y, v, a, _ = flat_contact_map(x)
            self.assertEqual((y, v, a), (x, 1, 0))
        self.assertEqual(flat_contact_map(F(0)), (0, 0, 0, 18))
        for bad in (1.01, math.nan, True):
            with self.assertRaises(ValueError):
                flat_contact_map(bad)

    def test_flat_map_positive_rate_identity(self):
        # Polynomial identity gives f'=x^2*[7*(x^2-15/14)^2+27/28].
        # Positive except x=0, hence strictly monotone (not a sample proof).
        for x in (F(-1), F(-1, 2), F(0), F(1, 3), F(1)):
            v = flat_contact_map(x)[1]
            self.assertEqual(v, x*x*(7*(x*x-F(15, 14))**2+F(27, 28)))
            self.assertEqual(v > 0, x != 0)


if __name__ == '__main__':
    unittest.main()
