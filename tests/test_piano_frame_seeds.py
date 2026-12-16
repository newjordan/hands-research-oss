"""Same-frame numerical seeds must not replace physical motion history."""
from contextlib import ExitStack
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from blockout import piano


class FrameSeedTest(TestCase):
    def run_frame(self, use_prior=True, use_warm=False):
        rigs = {side: piano._rig(side) for side in ('R', 'L')}
        roots = {side: np.r_[[.15 if side == 'R' else -.15, .1, .15], np.zeros(3)]
                 for side in rigs}
        previous = {side: np.r_[roots[side], rig.q_rest] for side, rig in rigs.items()}
        prior = {side: value + np.r_[np.zeros(6), np.full(len(value)-6, .02)]
                 for side, value in previous.items()}
        warm = {side: value + np.r_[np.zeros(6), np.full(len(value)-6, .03)]
                for side, value in previous.items()}
        snapshots = {key: {s: v.copy() for s, v in group.items()}
                     for key, group in [('previous', previous), ('prior', prior), ('warm', warm)]}
        calls = {side: [] for side in rigs}
        hands = {side: dict(act=[[None]*5], dt=1/24) for side in rigs}
        refs = {side: (np.eye(3), root[:3]) for side, root in roots.items()}
        targets = {side: np.zeros((5, 3)) for side in rigs}

        def spy(side):
            def solve(rotation, initial, targets, weights, **kwargs):
                calls[side].append((initial.copy(), kwargs['W']['motion_last'], kwargs['last']))
                result = initial.copy()
                result[6] += .01
                return result
            return solve

        with ExitStack() as stack:
            for name, value in dict(NO_HAND_CROSS=False, FREE_FOLLOW=False,
                    FINGER_CONTINUITY=False, FREE_CONTROL=False, CONTROL_PHASES=False,
                    FINGER_SPLIT=True, CONTACT_FIRST_CARRY=False, WRIST_SO3_HISTORY=False).items():
                stack.enter_context(patch.object(piano, name, value))
            stack.enter_context(patch.object(piano, '_key_env', return_value=None))
            stack.enter_context(patch.object(piano, '_hand_blobs', return_value=None))
            for side, rig in rigs.items():
                stack.enter_context(patch.object(rig, 'solve_fingers', side_effect=spy(side)))
            piano._solve_frame(hands, 0, targets, {}, previous, roots=roots, refs=refs,
                               qprior=prior if use_prior else None,
                               warm=warm if use_warm else None)

        for side in rigs:
            self.assertEqual(len(calls[side]), 2)
            expected_first = warm[side] if use_warm else prior[side] if use_prior else previous[side]
            np.testing.assert_array_equal(calls[side][0][0], expected_first)
            expected_second = expected_first.copy()
            expected_second[6] += .01
            np.testing.assert_array_equal(calls[side][1][0], expected_second)
            for initial, physical, regularizer in calls[side]:
                self.assertIs(physical, previous[side])
                self.assertIs(regularizer, prior[side] if use_prior else previous[side])
                np.testing.assert_array_equal(initial[:6], roots[side])
        for key, group in [('previous', previous), ('prior', prior), ('warm', warm)]:
            for side in rigs:
                np.testing.assert_array_equal(group[side], snapshots[key][side])

    def test_qprior_only_seeds_first_sweep(self):
        self.run_frame()

    def test_explicit_warm_start_precedes_qprior(self):
        self.run_frame(use_warm=True)

    def test_no_prior_still_reuses_same_frame_solution(self):
        self.run_frame(use_prior=False)
