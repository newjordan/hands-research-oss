import unittest

import numpy as np

from blockout.rig.native_joint_path import difference_matrix, repair_native_angles


class NativeJointPathTests(unittest.TestCase):
    def setUp(self):
        self.times = np.arange(12)/24.
        self.values = np.array([0., 0., 0., .1, -.1, .3, -.1, .2, .1, 0., 0., 0.])[:, None]
        self.pins = np.zeros_like(self.values, dtype=bool)
        self.pins[:3] = self.pins[-3:] = True

    def solve(self, **overrides):
        args = dict(deviation_rad=.25, jerk_weight=25., speed_rad_s=12.)
        args.update(overrides)
        return repair_native_angles(self.times, self.values, [-.4], [.4], self.pins, **args)

    def test_repair_reduces_total_jerk_and_retains_exact_source_joins(self):
        candidate, report = self.solve()
        self.assertTrue(np.array_equal(candidate[self.pins], self.values[self.pins]))
        self.assertLess(report['candidate_jerk_energy_rad2_frame6'], report['source_jerk_energy_rad2_frame6'])
        self.assertLessEqual(np.max(abs(candidate-self.values)), .25+1e-8)
        self.assertLessEqual(np.max(abs(np.diff(candidate, axis=0)))*24., 12.+1e-8)
        self.assertFalse(report['continuous_time_certified'])
        self.assertFalse(report['contact_certified'])

    def test_all_pinned_is_exact_control(self):
        self.pins[:] = True
        candidate, _ = self.solve()
        np.testing.assert_array_equal(candidate, self.values)

    def test_zero_jerk_weight_is_identity(self):
        candidate, _ = self.solve(jerk_weight=0.)
        np.testing.assert_array_equal(candidate, self.values)

    def test_channels_and_unchanged_clock_are_not_optional(self):
        self.times[5] += .001
        with self.assertRaises(ValueError):
            self.solve()

    def test_invalid_pin_mask_fails_closed(self):
        self.pins = self.pins.astype(int)
        with self.assertRaises(ValueError):
            self.solve()

    def test_infeasible_rate_is_not_silently_relaxed(self):
        with self.assertRaises(ValueError):
            self.solve(speed_rad_s=.1)

    def test_difference_orientation_matches_native_forward_differences(self):
        for order in (1, 2, 3):
            np.testing.assert_allclose(difference_matrix(12, order)@self.values,
                                       np.diff(self.values, n=order, axis=0), atol=1e-14)


if __name__ == '__main__':
    unittest.main()
