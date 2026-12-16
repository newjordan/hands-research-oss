import unittest
from unittest.mock import patch

import numpy as np

from blockout import dynamics, piano
from blockout.midi import Note
from blockout.rig.composure import carried_pad_targets, quiet_pad_targets, relaxed_pads, solo_wrist_reference
from blockout.rig.hand import HandRig


class PianoComposureTests(unittest.TestCase):
    def test_solved_free_carry_transports_achieved_angles_in_both_hands(self):
        from blockout.rig.hand import rotvec
        for side in ('R', 'L'):
            rig = HandRig(side)
            rotation, position = rig.sk.rest_root()
            q = np.clip(rig.q_rest + .13, rig.lo, rig.hi)
            previous = np.r_[position, [.2, -.1, .3], q]
            saved = previous.copy()
            current_rotation = rotvec(np.array([.1, .2, -.12])) @ rotation
            current_position = position + [.03, -.02, .01]
            vector = np.r_[current_position, np.zeros(3), q]
            _, _, points = rig.points(vector, current_rotation)
            expected = np.asarray(rig.effectors(points, rig._rots))
            targets = expected + [.08, -.03, .04]
            assigned = [True, False, False, False, True]
            result = carried_pad_targets(rig, current_rotation, current_position,
                targets, assigned, np.ones(5), previous, lambda x, y, f: -1.)
            np.testing.assert_allclose(result[1:4], expected[1:4], atol=1e-12)
            np.testing.assert_array_equal(result[assigned], targets[assigned])
            np.testing.assert_array_equal(previous, saved)
            np.testing.assert_array_equal(targets, expected + [.08, -.03, .04])

    def test_solved_free_carry_blends_only_off_duty_and_keeps_preparation(self):
        rig = HandRig('R')
        rotation, position = rig.sk.rest_root()
        previous = np.r_[position, np.zeros(3), rig.q_rest]
        pads = relaxed_pads(rig, rotation, position)
        targets = pads + [.04, .02, .03]
        quiet = [0., .25, .5, .75, 1.]
        result = carried_pad_targets(rig, rotation, position, targets, [False] * 5,
            quiet, previous, lambda x, y, f: -1.)
        np.testing.assert_allclose(result, targets + np.asarray(quiet)[:, None] * (pads - targets))
        np.testing.assert_array_equal(result[0], targets[0])
        np.testing.assert_array_equal(carried_pad_targets(rig, rotation, position, targets,
            [False] * 5, quiet, None, lambda x, y, f: -1.), targets)

    def test_solved_free_carry_floor_is_explicit_and_bad_history_is_rejected(self):
        rig = HandRig('L')
        rotation, position = rig.sk.rest_root()
        previous = np.r_[position, np.zeros(3), rig.q_rest]
        pads = relaxed_pads(rig, rotation, position)
        result = carried_pad_targets(rig, rotation, position, pads, [False] * 5,
            np.ones(5), previous, lambda x, y, f: .7)
        self.assertTrue(np.all(result[:, 2] >= .703))
        for bad in (previous[:-1], previous * float('nan')):
            with self.assertRaises(ValueError):
                carried_pad_targets(rig, rotation, position, pads, [False] * 5,
                    np.ones(5), bad, lambda x, y, f: -1.)

    def test_solved_carry_reconciliation_uses_one_immutable_predecessor(self):
        import contextlib
        rigs = {side: HandRig(side) for side in ('R', 'L')}
        refs = {side: rig.sk.rest_root() for side, rig in rigs.items()}
        roots = {side: np.r_[ref[1], np.zeros(3)] for side, ref in refs.items()}
        previous = {side: np.r_[roots[side], np.clip(rig.q_rest + .1, rig.lo, rig.hi)]
                    for side, rig in rigs.items()}
        hands = {side: dict(act=[[None, (60, 0., 0.), None, None, None]],
            WF=np.ones((1, 5)), activation=np.array([[0., 1., 0., 0., 0.]]), dt=1./24.)
            for side in rigs}
        targets = {side: relaxed_pads(rig, *refs[side]) + [.02, .01, .03]
                   for side, rig in rigs.items()}
        captured = {side: [] for side in rigs}
        def solver(side):
            def run(rotation, vector, values, weights, **kwargs):
                captured[side].append(np.array(values))
                # A same-frame new solution must not become the carry history.
                result = vector.copy(); result[6:] += .02
                return result
            return run
        with contextlib.ExitStack() as stack:
            for flag, value in [('FINGER_CONTINUITY', True), ('SOLVED_FREE_CARRY', True),
                                ('FREE_FOLLOW', False), ('FREE_CONTROL', False),
                                ('SOLVED_CARRY_FIXED_WRIST', False),
                                ('NO_HAND_CROSS', False), ('WRIST_SO3_HISTORY', False),
                                ('FINGER_SPLIT', True)]:
                stack.enter_context(patch.object(piano, flag, value))
            stack.enter_context(patch.object(piano, '_rig', side_effect=lambda side: rigs[side]))
            stack.enter_context(patch.object(piano, '_key_env', return_value=None))
            stack.enter_context(patch.object(piano, '_hand_blobs', return_value=None))
            stack.enter_context(patch.object(piano, 'surface_under', return_value=-1.))
            for side, rig in rigs.items():
                stack.enter_context(patch.object(rig, 'solve_fingers', side_effect=solver(side)))
            piano._solve_frame(hands, 0, targets, {}, previous, roots=roots, refs=refs)
        for side in rigs:
            self.assertEqual(len(captured[side]), 2)
            np.testing.assert_array_equal(captured[side][0], captured[side][1])
            np.testing.assert_array_equal(captured[side][0][1], targets[side][1])

    def test_fixed_wrist_carry_does_not_change_first_pass_free_targets(self):
        import contextlib
        rigs = {side: HandRig(side) for side in ('R', 'L')}
        refs = {side: rig.sk.rest_root() for side, rig in rigs.items()}
        roots = {side: np.r_[ref[1], np.zeros(3)] for side, ref in refs.items()}
        previous = {side: np.r_[roots[side], np.clip(rig.q_rest + .15, rig.lo, rig.hi)]
                    for side, rig in rigs.items()}
        hands = {side: dict(act=[[None] * 5], WF=np.ones((1, 5)),
                            activation=np.zeros((1, 5)), dt=1./24.) for side in rigs}
        targets = {side: relaxed_pads(rig, *refs[side]) + [.05, .03, .04] for side, rig in rigs.items()}
        captured = {side: [] for side in rigs}
        def solver(side):
            def run(rotation, vector, values, weights, **kwargs):
                captured[side].append(np.array(values))
                return vector.copy()
            return run
        def whole_solver(side):
            def run(rotation, position, values, weights, **kwargs):
                captured[side].append(np.array(values))
                vector = kwargs['prev'].copy()
                rr, rp, points = rigs[side].points(vector, rotation)
                pads = rigs[side].effectors(points, rigs[side]._rots)
                return vector, (rr, rp, points, pads), [0.] * 5
            return run
        with contextlib.ExitStack() as stack:
            for flag, value in [('FINGER_CONTINUITY', True), ('SOLVED_FREE_CARRY', True),
                                ('SOLVED_CARRY_FIXED_WRIST', True), ('FREE_FOLLOW', False),
                                ('FREE_CONTROL', False), ('NO_HAND_CROSS', False),
                                ('WRIST_SO3_HISTORY', False), ('FINGER_SPLIT', True)]:
                stack.enter_context(patch.object(piano, flag, value))
            stack.enter_context(patch.object(piano, '_rig', side_effect=lambda side: rigs[side]))
            stack.enter_context(patch.object(piano, '_key_env', return_value=None))
            stack.enter_context(patch.object(piano, '_hand_blobs', return_value=None))
            stack.enter_context(patch.object(piano, 'surface_under', return_value=-1.))
            for side, rig in rigs.items():
                stack.enter_context(patch.object(rig, 'solve', side_effect=whole_solver(side)))
                stack.enter_context(patch.object(rig, 'solve_fingers', side_effect=solver(side)))
            piano._solve_frame(hands, 0, targets, {}, previous, refs=refs)
            for side in rigs:
                np.testing.assert_array_equal(captured[side][0], targets[side])
                np.testing.assert_array_equal(captured[side][1], targets[side])
            piano._solve_frame(hands, 0, targets, {}, previous, roots=roots, refs=refs)
            for side in rigs:
                self.assertFalse(np.array_equal(captured[side][2], targets[side]))

    def test_phrase_release_stays_over_its_key_instead_of_returning_home(self):
        event = [.0, .2, 64, 80, False, .3, 1.]
        radius = piano.TIP_R[2]
        contact = piano.contact(64, False, 2) + [0., 0., radius]
        home = contact + [.08, -.03, .05]
        with patch.object(piano, 'FINGER_CONTINUITY', True, create=True):
            released, depth = piano.finger_tip(.285, event, home, radius, 2)
            np.testing.assert_allclose(released[:2], contact[:2], atol=1e-10)
            self.assertLessEqual(released[2], contact[2] + .004 + 1e-10)
            self.assertAlmostEqual(depth, 0.)

    def test_phrase_downstroke_is_small_without_changing_the_held_note(self):
        event = [1., 1.5, 64, 127, False, 1., 1.]
        radius = piano.TIP_R[2]
        contact = piano.contact(64, False, 2) + [0., 0., radius]
        with patch.object(piano, 'FINGER_CONTINUITY', True, create=True):
            above, _ = piano.finger_tip(1. - piano.strike_time(1.), event, contact, radius, 2)
            held, depth = piano.finger_tip(1.2, event, contact, radius, 2)
        self.assertLessEqual(above[2] - contact[2], .004 + 1e-10)
        self.assertEqual(depth, 1.)
        np.testing.assert_allclose(held[:2], contact[:2], atol=1e-10)
        self.assertEqual(event, [1., 1.5, 64, 127, False, 1., 1.])

    def test_idle_middle_is_wrist_carried_and_assigned_targets_are_unchanged(self):
        rig = HandRig('R')
        rotation, position = rig.root_from_hand_frame(np.eye(3), np.array([0., 0., .15]))
        pads = relaxed_pads(rig, rotation, position)
        targets = pads + np.array([.03, .01, .02])
        pressing = [True, False, False, False, True]
        result = quiet_pad_targets(rig, rotation, position, targets, pressing, np.ones(5),
                                   lambda x, y, f: -1.)
        np.testing.assert_allclose(result[2], pads[2], atol=1e-12)
        np.testing.assert_array_equal(result[pressing], targets[pressing])
        shift = np.array([.04, -.02, .01])
        moved = quiet_pad_targets(rig, rotation, position + shift, targets + shift,
                                  pressing, np.ones(5), lambda x, y, f: -1.)
        np.testing.assert_allclose(moved - result, np.tile(shift, (5, 1)), atol=1e-12)
        np.testing.assert_array_equal(targets, pads + [.03, .01, .02])

    def test_free_preparation_is_bounded_and_instrument_floor_is_respected(self):
        rig = HandRig('L')
        rotation, position = rig.sk.rest_root()
        pads = relaxed_pads(rig, rotation, position)
        result = quiet_pad_targets(rig, rotation, position, pads + [.2, .1, .3],
                                  [False] * 5, np.zeros(5), lambda x, y, f: -1.)
        np.testing.assert_allclose(np.linalg.norm(result - pads, axis=1), .004)
        floor = quiet_pad_targets(rig, rotation, position, pads, [False] * 5,
                                 np.ones(5), lambda x, y, f: .7)
        self.assertTrue(np.all(floor[:, 2] >= .703))

    def test_solo_reach_translates_the_wrist_without_changing_finger_angles(self):
        for side in ('R', 'L'):
            rig = HandRig(side)
            rotation, position = rig.sk.rest_root()
            pads = relaxed_pads(rig, rotation, position)
            targets = pads.copy(); targets[2, 0] += .035
            keys = [None, None, 72, None, None]
            moved = solo_wrist_reference(rig, rotation, position, targets, keys, [0, 0, 1, 0, 0])
            self.assertAlmostEqual(moved[0] - position[0], .035)
            np.testing.assert_allclose(relaxed_pads(rig, rotation, moved)[2, 0], targets[2, 0])
            np.testing.assert_array_equal(solo_wrist_reference(rig, rotation, position, targets, keys,
                [0, 0, 1, 0, 0], other_score_note_held=True), position)
            keys[0] = 60
            np.testing.assert_array_equal(solo_wrist_reference(rig, rotation, position, targets, keys,
                [1, 0, 1, 0, 0]), position)

    def test_free_posture_gain_fades_in_both_whole_hand_and_finger_solves(self):
        rig = HandRig('R')
        rotation, position = rig.sk.rest_root()
        vector = np.concatenate([position, np.zeros(3), rig.q_rest])
        finger = 2; a, b = rig.sl[finger:finger + 2]
        vector[6 + a:6 + b] += .01
        base = dict(comfort=1., couple=0., root_pos=0., root_rot=0.,
                    smooth=0., self_collision=0., activation=np.zeros(5))
        for gain in (1., 16.):
            weights = {**base, 'comfort_free': [1., gain, gain, gain, gain]}
            full, _ = rig.residuals(vector, rotation, position, [None] * 5, [0.] * 5, None, None, weights)
            digit = rig.finger_residuals(finger, vector[6 + a:6 + b], vector, rotation,
                                        None, 0., None, weights, None)
            np.testing.assert_allclose(full[a:b], digit[:b - a])
        self.assertEqual(rig._comfort_gain(2, 1., {'comfort_free': 16.}), 1.)
        self.assertAlmostEqual(rig._comfort_gain(2, .5, {'comfort_free': 16.}) ** 2, 8.5)
        with self.assertRaises(ValueError):
            rig._comfort_gain(2, 0., {'comfort_free': float('nan')})

    def test_first_chord_release_does_not_free_a_still_held_note(self):
        a, b, c = Note(0., 1., 60, 90, 0), Note(0., .15, 64, 90, 0), Note(1.2, 1.4, 72, 90, 0)
        fingering = [[(a, 0), (b, 2)], [(c, 2)]]
        with patch.object(piano, 'WRIST_CARRY', True):
            positions, _ = piano.hand_track(fingering, 'R', np.array([.5, .9]), 0.)
        np.testing.assert_allclose(positions, piano._place([(60, 0)], False, 'R'))
        self.assertEqual(a.end, 1.)
        self.assertEqual(b.end, .15)

    def test_controlled_free_step_has_no_target_overshoot(self):
        target = np.r_[np.zeros(48), np.ones(96)]
        result = dynamics.filter_track(target, 24, *piano.SPRING_CONTROLLED_FREE)
        self.assertGreater(result[-1], .999)
        self.assertLessEqual(result.max(), 1. + 1e-10)
        self.assertTrue(np.all(np.diff(result) >= -1e-10))


if __name__ == '__main__':
    unittest.main()
