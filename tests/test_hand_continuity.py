"""Necessary through-motion conditions, not a new performance-admission path."""
import importlib
import importlib.util
import unittest

import numpy as np

from blockout.rig.hand_potential import BudgetExceeded, Duty, Layer, Limits, State


class ContinuityTests(unittest.TestCase):
    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('blockout.rig.hand_continuity'),
                             'through-motion diagnostic is missing')
        return importlib.import_module('blockout.rig.hand_continuity')

    def layers(self, *rows, times=None):
        times = range(len(rows)) if times is None else times
        return tuple(Layer(float(t), tuple(State(str(k), (float(q),)) for k, q in enumerate(row)))
                     for t, row in zip(times, rows))

    def classify(self, layers, duties=(), limits=None, unary=None, **kwargs):
        limits = limits or Limits((-10.,), (10.,), (10.,), (1.,))
        unary = unary if unary is not None else tuple(np.zeros(len(l.states)) for l in layers)
        return self.api().classify_continuity(layers, duties, limits, unary, **kwargs)

    def test_constant_through_velocity_does_not_require_anchor_stops(self):
        result = self.classify(self.layers((0.,), (1.,), (2.,)),
                               limits=Limits((-10.,), (10.,), (1.1,), (.01,)))
        self.assertEqual(result['centres'][0]['acceleration_possible_triples'], 1)
        self.assertEqual(result['centres'][0]['minimum_acceleration_ratio'], 0.)
        self.assertIsNone(result['first_disconnected_layer'])
        self.assertFalse(result['performance_accepted'])
        self.assertFalse(result['sufficient_for_motion'])

    def test_speed_connected_reversal_can_be_impossible_for_every_smoother(self):
        result = self.classify(self.layers((0.,), (1.,), (0.,)))
        centre = result['centres'][0]
        self.assertEqual(centre['speed_possible_triples'], 1)
        self.assertEqual(centre['acceleration_possible_triples'], 0)
        self.assertEqual(centre['minimum_acceleration_ratio'], 2.)
        self.assertEqual(result['first_disconnected_layer'], 2)
        self.assertEqual(centre['classification'], 'acceleration_disconnected')

    def test_nonuniform_clock_bound_is_sharp_for_constant_acceleration(self):
        # q=t^2/2, a=1; nonuniform intervals .25 and 1.75 seconds.
        result = self.classify(self.layers((0.,), (.03125,), (2.,), times=(0., .25, 2.)))
        centre = result['centres'][0]
        self.assertAlmostEqual(centre['minimum_acceleration_ratio'], 1.)
        self.assertEqual(centre['acceleration_possible_triples'], 1)

    def test_static_mask_and_held_ownership_cannot_be_bought_by_good_grades(self):
        duty = Duty(9, 60, 0., 4.)
        layers = tuple(Layer(float(i), (State('good', (float(i),), ((9, 0),)),
                                       State('switch', (float(i),), ((9, 1),))))
                       for i in range(3))
        result = self.classify(layers, (duty,), unary=(np.array([0., np.inf]),
                    np.array([np.inf, 0.]), np.zeros(2)))
        self.assertEqual(result['boundaries'][0]['speed_possible_pairs'], 0)
        self.assertEqual(result['first_disconnected_layer'], 1)

    def test_local_best_triples_need_not_form_a_connected_path(self):
        # Locally legal triples choose different middle states at layer 2.
        result = self.classify(self.layers((0.,), (0.,), (0., 2.), (4.,)),
                               limits=Limits((-10.,), (10.,), (10.,), (2.,)))
        self.assertTrue(all(c['acceleration_possible_triples'] for c in result['centres']))
        # Here a legal sequence does exist at a=2; tighten to separate local paths.
        result = self.classify(self.layers((0.,), (0.,), (0., 2.), (4.,)),
                               limits=Limits((-10.,), (10.,), (10.,), (.5,)))
        self.assertTrue(all(c['acceleration_possible_triples'] for c in result['centres']))
        self.assertEqual(result['first_disconnected_layer'], 3)

    def test_euclidean_wrist_acceleration_not_just_component_limits(self):
        layers = tuple(Layer(float(i), (State('s', q),)) for i, q in enumerate(
            ((0., 0., 0.), (1., 1., 0.), (0., 0., 0.))))
        result = self.classify(layers, limits=Limits((-10.,)*3, (10.,)*3, (10.,)*3,
                                                   (10.,)*3, 10., 2.))
        self.assertAlmostEqual(result['centres'][0]['minimum_acceleration_ratio'], np.sqrt(2.))
        self.assertEqual(result['centres'][0]['best_triple']['metric'], 'Euclidean wrist acceleration')

    def test_empty_layers_and_pair_only_graphs_are_explicit(self):
        result = self.classify(self.layers((0.,), (), (1.,)))
        self.assertEqual(result['first_disconnected_layer'], 1)
        self.assertEqual(result['centres'][0]['classification'], 'speed_disconnected')
        self.assertIsNone(result['centres'][0]['minimum_acceleration_ratio'])
        self.assertEqual(self.classify(self.layers((0.,),))['centres'], [])

    def test_budget_rejects_before_triple_work_without_pruning(self):
        with self.assertRaises(BudgetExceeded):
            self.classify(self.layers((0., 0.), (0., 0.), (0., 0.)), max_triples=7)

    def test_invalid_clock_mask_coverage_and_limits_fail_closed(self):
        layers = self.layers((0.,), (1.,), (2.,))
        for unary in ((np.array([np.nan]), np.zeros(1), np.zeros(1)),
                      (np.zeros(2), np.zeros(1), np.zeros(1))):
            with self.assertRaises(ValueError):
                self.classify(layers, unary=unary)
        with self.assertRaises(ValueError):
            self.classify(self.layers((0.,), (1.,), times=(1., 1.)))
        with self.assertRaises(ValueError):
            self.classify(layers, limits=Limits((-10.,), (10.,), (10.,), (0.,)))
        with self.assertRaises(ValueError):
            self.classify(layers, (Duty(0, 60, .5, 1.5),))


if __name__ == '__main__':
    unittest.main()
