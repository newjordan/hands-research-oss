"""Contracts for the finite hand-state graph; no renderer or production mutations."""
import importlib
import importlib.util
import itertools
import unittest

import numpy as np


class HandPotentialTests(unittest.TestCase):
    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('blockout.rig.hand_potential'),
                             'bounded hand-state matrix implementation is missing')
        return importlib.import_module('blockout.rig.hand_potential')

    def state(self, name, q=0., assignments=(), comfort=0., naturalness=0.):
        m = self.api()
        return m.State(name, (q,), assignments, comfort, naturalness)

    def solve(self, layers, duties=(), **kwargs):
        m = self.api()
        limits = kwargs.pop('limits', m.Limits((-10.,), (10.,), (100.,), (1000.,)))
        return m.solve_matrix(layers, duties, limits, **kwargs)

    def test_lookahead_chooses_costlier_pose_to_avoid_future_dead_end(self):
        m = self.api()
        layers = (m.Layer(0., (self.state('greedy'), self.state('prepared', comfort=1.))),
                  m.Layer(1., (self.state('goal'),)))
        def edge(a, b, t, q, assignments):
            return ('blocked corridor',) if a.name == 'greedy' else ()
        result = self.solve(layers, transition_gate=edge)
        self.assertEqual(result.status, 'path_found')
        self.assertEqual(result.path, (1, 0))
        self.assertEqual(result.total_cost, 1.)
        self.assertFalse(result.continuous_geometry_certified)

    def test_dp_matches_exhaustive_enumeration(self):
        m = self.api()
        rng = np.random.default_rng(19)
        layers = tuple(m.Layer(float(i), tuple(self.state(f'{i}:{j}', float(rng.uniform(-1, 1)),
                    comfort=float(rng.random()), naturalness=float(rng.random())) for j in range(3)))
                    for i in range(4))
        result = self.solve(layers)
        costs = []
        for path in itertools.product(range(3), repeat=4):
            cost = sum(result.state_costs[i][j] for i, j in enumerate(path))
            cost += sum(result.transitions[i][a, b] for i, (a, b) in enumerate(zip(path, path[1:])))
            costs.append((cost, path))
        expected = min(costs)
        self.assertAlmostEqual(result.total_cost, expected[0])
        self.assertEqual(result.path, expected[1])

    def test_historical_hold_remains_owned_after_another_note_releases(self):
        m = self.api()
        duties = (m.Duty(0, 60, 0., 3.), m.Duty(1, 64, .5, 1.))
        layers = (m.Layer(0., (self.state('bass', assignments=((0, 0),)),)),
                  m.Layer(.5, (self.state('chord', assignments=((0, 0), (1, 2))),)),
                  m.Layer(1., (self.state('bad', assignments=((0, 2),)),
                               self.state('held', assignments=((0, 0),)))),
                  m.Layer(3., (self.state('released'),)))
        result = self.solve(layers, duties)
        self.assertEqual(result.path, (0, 0, 1, 0))
        self.assertTrue(np.isinf(result.transitions[1][0, 0]))

    def test_one_finger_cannot_hold_two_distinct_keys(self):
        m = self.api()
        duties = (m.Duty(0, 60, 0., 1.), m.Duty(1, 64, 0., 1.))
        result = self.solve((m.Layer(0., (self.state('bad', assignments=((0, 0), (1, 0))),)),), duties)
        self.assertEqual(result.status, 'no_path_within_candidates')
        self.assertEqual(result.path, ())
        self.assertIsNone(result.total_cost)
        self.assertIn('finger occupancy', result.rejections)

    def test_missing_duty_and_overlapping_reattack_are_not_silently_dropped(self):
        m = self.api()
        duties = (m.Duty(0, 60, 0., 2.), m.Duty(1, 60, 1., 3.))
        result = self.solve((m.Layer(1., (self.state('missing', assignments=((1, 1),)),
                                        self.state('reattack', assignments=((0, 1), (1, 1))))),), duties)
        self.assertEqual(result.status, 'no_path_within_candidates')
        self.assertIn('source duty coverage', result.rejections)
        self.assertIn('overlapping reattack', result.rejections)

    def test_exact_unison_can_share_one_key_without_losing_source_ids(self):
        m = self.api()
        duties = (m.Duty(0, 60, 0., 2.), m.Duty(1, 60, 0., 3.))
        result = self.solve((m.Layer(0., (self.state('shared', assignments=((0, 1), (1, 1))),)),), duties)
        self.assertEqual(result.status, 'path_found')

    def test_hard_gates_cannot_be_bought_with_zero_weights(self):
        m = self.api()
        layers = (m.Layer(0., (self.state('out of range', 11.),)),)
        result = self.solve(layers, weights=m.Weights(0., 0., 0.))
        self.assertEqual(result.status, 'no_path_within_candidates')
        self.assertIn('joint bounds', result.rejections)

    def test_quintic_peak_speed_not_average_speed_controls_admission(self):
        m = self.api()
        layers = (m.Layer(0., (self.state('a'),)), m.Layer(1., (self.state('b', 1.),)))
        result = self.solve(layers, limits=m.Limits((-2.,), (2.,), (1.5,), (100.,)))
        self.assertEqual(result.status, 'no_path_within_candidates')
        self.assertIn('speed limit', result.rejections)
        self.assertAlmostEqual(m.quintic(.5), .5)

    def test_quintic_acceleration_and_euclidean_wrist_limits(self):
        m = self.api()
        layers = (m.Layer(0., (self.state('a'),)), m.Layer(1., (self.state('b', 1.),)))
        result = self.solve(layers, limits=m.Limits((-2.,), (2.,), (10.,), (5.,)))
        self.assertIn('acceleration limit', result.rejections)
        layers = (m.Layer(0., (m.State('a', (0., 0., 0.)),)),
                  m.Layer(1., (m.State('b', (1., 1., 0.)),)))
        result = self.solve(layers, limits=m.Limits((-2.,)*3, (2.,)*3, (10.,)*3,
                             (100.,)*3, root_speed=2.))
        self.assertIn('wrist speed limit', result.rejections)

    def test_good_endpoints_do_not_override_failed_midpoint_hold(self):
        m = self.api()
        duties = (m.Duty(0, 60, 0., 2.),)
        layers = (m.Layer(0., (self.state('a', assignments=((0, 1),)),)),
                  m.Layer(1., (self.state('b', 1., assignments=((0, 1),)),)))
        seen = []
        def gate(a, b, time, pose, assignments):
            seen.append((time, assignments))
            return ('held contact lost',) if abs(time-.5) < 1e-10 else ()
        result = self.solve(layers, duties, transition_gate=gate, samples=5)
        self.assertEqual(result.status, 'no_path_within_candidates')
        self.assertIn((.5, ((0, 1),)), seen)
        self.assertIn('held contact lost', result.rejections)

    def test_duty_ending_at_right_boundary_is_checked_before_release(self):
        m = self.api()
        duty = m.Duty(0, 60, 0., 1.)
        layers = (m.Layer(0., (self.state('a', assignments=((0, 1),)),)),
                  m.Layer(1., (self.state('b'),)))
        seen = []
        def gate(a, b, time, pose, assignments):
            seen.append((time, assignments)); return ()
        result = self.solve(layers, (duty,), transition_gate=gate, samples=5)
        self.assertEqual(result.status, 'path_found')
        self.assertIn((.75, ((0, 1),)), seen)
        self.assertIn((1., ()), seen)

    def test_no_unsampled_note_boundaries_may_hide_short_notes(self):
        m = self.api()
        layers = (m.Layer(0., (self.state('a'),)), m.Layer(1., (self.state('b'),)))
        with self.assertRaisesRegex(ValueError, 'boundar'):
            self.solve(layers, (m.Duty(0, 60, .2, .3),))

    def test_resource_limits_reject_before_allocating_or_pruning(self):
        m = self.api()
        layers = tuple(m.Layer(float(i), tuple(self.state(str(j)) for j in range(3))) for i in range(3))
        with self.assertRaises(m.BudgetExceeded):
            self.solve(layers, budget=m.Budget(max_states_per_layer=2))
        with self.assertRaises(m.BudgetExceeded):
            self.solve(layers, budget=m.Budget(max_edges=17))
        with self.assertRaises(m.BudgetExceeded):
            self.solve(layers, budget=m.Budget(max_samples=4), samples=5)

    def test_invalid_numbers_clocks_identity_and_features_are_rejected(self):
        m = self.api()
        for value in (float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                self.solve((m.Layer(0., (self.state('bad', value),)),))
        with self.assertRaises(ValueError):
            self.solve((m.Layer(0., (self.state('negative', comfort=-1.),)),))
        with self.assertRaises(ValueError):
            self.solve((m.Layer(0., (self.state('a'),)), m.Layer(0., (self.state('b'),))))
        with self.assertRaises(ValueError):
            self.solve((m.Layer(0., (self.state('a'),)),), weights=m.Weights(float('nan'), 1., 1.))
        with self.assertRaises(ValueError):
            self.solve((m.Layer(0., (self.state('a'),)),), limits=m.Limits((-1.,), (1.,), (0.,), (1.,)))
        with self.assertRaises(ValueError):
            self.solve((m.Layer(0., (self.state('a'),)),), (m.Duty(0, 60, 0., 1.), m.Duty(0, 62, 1., 2.)))

    def test_ties_are_deterministic_and_empty_layer_is_explicit(self):
        m = self.api()
        layers = (m.Layer(0., (self.state('a'), self.state('b'))), m.Layer(1., (self.state('c'),)))
        self.assertEqual(self.solve(layers).path, (0, 0))
        result = self.solve((m.Layer(0., ()),))
        self.assertEqual(result.status, 'no_path_within_candidates')
        self.assertEqual(result.dead_layer, 0)

    def test_gate_contract_is_fail_closed(self):
        m = self.api()
        with self.assertRaises(ValueError):
            self.solve((m.Layer(0., (self.state('a'),)),), state_gate=lambda *args: float('nan'))

    def test_speed_bound_distinguishes_curve_failure_from_impossible_endpoints(self):
        m = self.api()
        layers = (m.Layer(0., (self.state('a'),)), m.Layer(1., (self.state('b', 1.),)))
        # A straight, through-moving curve could meet 1.5, but this rest quintic cannot.
        result = self.solve(layers, limits=m.Limits((-2.,), (2.,), (1.5,), (100.,)))
        self.assertEqual(result.status, 'no_path_within_candidates')
        self.assertAlmostEqual(result.reachability['minimum_uniform_speed_scale_lower_bound'], 2./3.)
        self.assertIsNone(result.reachability['first_speed_disconnected_layer'])
        # No interpolant can travel 1 unit in 1 second with a .5 speed bound.
        result = self.solve(layers, limits=m.Limits((-2.,), (2.,), (.5,), (100.,)))
        self.assertEqual(result.reachability['minimum_uniform_speed_scale_lower_bound'], 2.)
        self.assertEqual(result.reachability['first_speed_disconnected_layer'], 1)
        self.assertFalse(result.reachability['performance_accepted'])

    def test_speed_bound_path_is_global_not_minimum_of_unconnected_pairs(self):
        m = self.api()
        layers = (m.Layer(0., (self.state('a'),)),
                  m.Layer(1., (self.state('b', 0.), self.state('c', 4.))),
                  m.Layer(2., (self.state('d', 4.),)))
        result = self.solve(layers, limits=m.Limits((-10.,), (10.,), (1.,), (1000.,)))
        self.assertEqual([b['minimum_speed_ratio'] for b in result.reachability['boundaries']], [0., 0.])
        self.assertEqual(result.reachability['minimum_uniform_speed_scale_lower_bound'], 4.)
        self.assertEqual(result.reachability['first_speed_disconnected_layer'], 2)

    def test_speed_bound_retains_static_gates_and_held_ownership(self):
        m = self.api()
        duties = (m.Duty(0, 60, 0., 2.),)
        layers = (m.Layer(0., (self.state('a', assignments=((0, 0),)),)),
                  m.Layer(1., (self.state('swapped', assignments=((0, 1),)),
                               self.state('blocked', assignments=((0, 0),)))))
        result = self.solve(layers, duties,
                            state_gate=lambda layer, state, active: ('collision',) if state.name == 'blocked' else ())
        self.assertIsNone(result.reachability['minimum_uniform_speed_scale_lower_bound'])
        self.assertEqual(result.reachability['lower_bound_path'], ())
        self.assertEqual(result.reachability['boundaries'][0]['compatible_pairs'], 0)

    def test_speed_bound_uses_euclidean_root_and_handles_empty_layers(self):
        m = self.api()
        layers = (m.Layer(0., (m.State('a', (0., 0., 0.)),)),
                  m.Layer(1., (m.State('b', (1., 1., 0.)),)))
        result = self.solve(layers, limits=m.Limits((-2.,)*3, (2.,)*3, (10.,)*3,
                                                   (100.,)*3, root_speed=1.))
        self.assertAlmostEqual(result.reachability['minimum_uniform_speed_scale_lower_bound'], np.sqrt(2.))
        self.assertEqual(result.reachability['boundaries'][0]['best_pair']['metric'], 'Euclidean wrist speed')
        result = self.solve((m.Layer(0., ()), m.Layer(1., (self.state('a'),))))
        self.assertEqual(result.reachability['first_speed_disconnected_layer'], 0)
        self.assertIsNone(result.reachability['minimum_uniform_speed_scale_lower_bound'])


if __name__ == '__main__':
    unittest.main()
