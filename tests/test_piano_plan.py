import copy
import unittest
from unittest.mock import patch

import numpy as np

from blockout import piano
from blockout.midi import Note
from blockout.performance_windows import export_window, rejoin_windows
from blockout.rig.hand import HandRig
from blockout.rig.hand_order import wrist_order_audit
from blockout.control_exercises import KINDS, exercise, compile_exercise


class PianoPlanTests(unittest.TestCase):
    def test_strict_slicing_never_delays_or_extends_original_attacks(self):
        notes = [Note(0., .4, 48, 80, 1), Note(.005, .4, 96, 90, 1),
                 Note(.07, .3, 72, 70, 1)]
        with patch.object(piano, 'SPLIT_WIDE', True), patch.object(piano, 'ROLL_STAGGER', True):
            groups = piano.slices(notes, hand='R', preserve_attacks=True)
        original = sorted((n.start, n.end, n.pitch) for n in notes)
        self.assertEqual(sorted((n.start, n.end, n.pitch) for row in groups for n in row), original)
        self.assertEqual([row[0].start for row in groups],
                         sorted(min(n.start for n in row) for row in groups))

    def test_strict_search_remembers_bass_after_intermediate_note_releases(self):
        notes = [Note(0.,2.,48,80,2),Note(.2,.3,55,80,2),Note(.6,1.4,57,80,2)]
        for i,n in enumerate(notes):
            n._score_event_id=i
        before = [(n.start,n.end,n.pitch) for n in notes]
        h = piano._hand_score(notes,'L',preserve_holds=True)
        self.assertTrue(h['fingering_search']['feasible'])
        self.assertFalse(h['fingering_search']['beam_pruned'])
        self.assertEqual(piano.held_contact_conflicts({'L':h}),[])
        assigned = {n.pitch:f for row in h['fing'] for n,f in row}
        self.assertGreater(assigned[48],assigned[55])
        self.assertGreater(assigned[48],assigned[57])
        self.assertEqual(before,[(n.start,n.end,n.pitch) for n in notes])

    def test_impossible_held_span_is_reported_without_cutting_source_gates(self):
        notes = [Note(0.,2.,44,80,2),Note(.5,1.5,60,80,2)]
        for i,n in enumerate(notes):
            n._score_event_id=i
        h = piano._hand_score(notes,'L',preserve_holds=True)
        self.assertFalse(h['fingering_search']['feasible'])
        self.assertTrue(h['fingering_search']['diagnostic_fallback'])
        self.assertFalse(h['fingering_search']['performance_accepted'])
        self.assertIn('hand span',piano.held_contact_conflicts({'L':h})[0]['reasons'])
        self.assertEqual([(r['start'],r['end']) for r in h['action_trace']['reach_release']],[(0.,2.),(.5,1.5)])

    def test_target_offsets_and_root_share_the_signed_roll_track(self):
        notes = [Note(0., 1., 60, 80, 1), Note(0., 1., 44, 80, 2)]
        with patch.object(piano, 'PLAYING_POSTURE', True):
            plan = piano.prepare_plan(notes, fps=12, dur=1.)
        for side, sign in (('L', -1), ('R', 1)):
            track = plan.hands[side]['Rf']
            self.assertTrue(np.all(sign * track <= 1e-12))
            self.assertTrue(np.all(sign * track >= -piano.PLAYING_ROLL_MAX-1e-12))
            self.assertTrue(np.array_equal(track, piano._playing_roll(track, side)))
        with patch.object(piano, 'PLAYING_POSTURE', False):
            self.assertEqual(piano._playing_roll(.7, 'R'), .7)

    def test_strict_held_thumb_order_does_not_use_scale_crossing_exemption(self):
        note = Note(0., 2., 39, 80, 2)
        held = [(39, 0, note)]
        self.assertEqual(piano._conflicts([(51, 1)], held, 'L'), 0)
        self.assertEqual(piano._conflicts([(51, 1)], held, 'L', strict_order=True), 1)
        self.assertEqual(piano._conflicts([(27, 1)], held, 'L', strict_order=True), 0)
        self.assertEqual(piano._conflicts([(51, 1)], [], 'L', strict_order=True), 0)
        # Repair chooses the order-compatible available assignment and NEVER
        # shortens the original gate to make a thumb-through pose appear valid.
        second = Note(.5, 1., 51, 80, 2)
        slices = [[note], [second]]
        candidates = [([([(39, 0)], 0., 0.)]),
                      [([(51, 1)], 0., 0.), ([(51, 0)], 1., 0.)]]
        # Neither alternative can fit a held thumb39: retain/report the conflict.
        with patch.object(piano, 'NO_HAND_CROSS', True), patch.object(piano, 'STRICT_HELD_ORDER', True):
            rows = piano._repair(slices, candidates, [0, 0], 'L', preserve_holds=True)
        self.assertEqual(rows[1][0][1], 1)
        self.assertEqual(note.end, 2.)
        # A held little finger has an order-compatible thumb alternative.
        candidates[0] = [([(39, 4)], 0., 0.)]
        candidates[1] = [([(51, 4)], 0., 0.), ([(51, 0)], 1., 0.)]
        with patch.object(piano, 'NO_HAND_CROSS', True), patch.object(piano, 'STRICT_HELD_ORDER', True):
            rows = piano._repair(slices, candidates, [0, 0], 'L', preserve_holds=True)
        self.assertEqual(rows[1][0][1], 0)
        self.assertEqual(note.end, 2.)

    def test_planned_attitude_removes_outward_roll_on_both_hands(self):
        from blockout.rig.pose_io import serialize_hand
        from blockout.rig.playing_posture import audit_playing_posture
        for yaw in (-.4, 0., .4):
            for drive in (-1.2, -.02, 0., .02, 1.2):
                hands = {}
                for side in ('L', 'R'):
                    rig = piano._rig(side)
                    plan = dict(Rf=[drive], Yf=[yaw], Cf=[[0., -.05, .08]],
                                WZf=[.01], TCH=[0.])
                    with patch.object(piano, 'PLAYING_POSTURE', True):
                        rot, pos = piano._plan_root(plan, side, 0)
                    q = np.r_[pos, np.zeros(3), rig.q_rest]
                    rr, rp, points = rig.points(q, rot)
                    pads = rig.effectors(points, rig._rots)
                    hands[side] = serialize_hand(rig, q, rr, rp, points, pads,
                                                [0.] * 5, [None] * 5, pos)
                audit = audit_playing_posture(dict(hand_scale=rig.sk.scale,
                    frames=[dict(t=0., hands=hands)]))
                self.assertTrue(audit['passed'], audit['failures'])
                self.assertEqual(audit['outward_roll_frames'], 0)
                self.assertLessEqual(audit['max_abs_roll_deg'], 3. + 1e-8)

    def test_posture_audit_rejects_old_outward_roll_despite_small_magnitude(self):
        from blockout.rig.pose_io import serialize_hand
        from blockout.rig.playing_posture import audit_playing_posture
        hands = {}
        for side, sign in (('L', -1), ('R', 1)):
            rig = piano._rig(side)
            rot, pos = rig.root_from_hand_frame(
                piano.hand_frame_from_plan(sign, sign * np.deg2rad(2.), .3, 0.),
                [0., -.05, .08])
            q = np.r_[pos, np.zeros(3), rig.q_rest]
            rr, rp, points = rig.points(q, rot)
            pads = rig.effectors(points, rig._rots)
            hands[side] = serialize_hand(rig, q, rr, rp, points, pads,
                                        [0.] * 5, [None] * 5, pos)
        animation = dict(hand_scale=rig.sk.scale, frames=[dict(t=0., hands=hands)])
        audit = audit_playing_posture(animation)
        self.assertFalse(audit['passed'])
        self.assertEqual(audit['outward_roll_frames'], 2)
        self.assertLess(audit['max_abs_roll_deg'], 3.)

    def test_control_probes_preserve_sources_holds_and_report_unforced_fingering(self):
        for side in ('L', 'R'):
            for kind in KINDS:
                probe = exercise(kind, side)
                before = copy.deepcopy([vars(n) for n in probe['notes']])
                score, receipt = compile_exercise(probe)
                self.assertEqual([vars(n) for n in probe['notes']], before)
                self.assertEqual(len(score.action_ledger['records']), len(probe['notes']))
                self.assertFalse(receipt['performance_accepted'])
                self.assertEqual(receipt['suggested_fingering_matches'], not receipt['fingering_differences'])
                for record, original in zip(score.action_ledger['records'], probe['notes']):
                    self.assertEqual(record['source']['start'], original.start)
                    self.assertEqual(record['source']['end'], original.end)
                    for stage in ('key_action_plan', 'finger_reuse', 'reach_release'):
                        self.assertTrue(record['stages'][stage])
                        self.assertTrue(all(row['end'] == original.end for row in record['stages'][stage]))

    def test_control_probe_invalid_conditions_and_tempo_scaling(self):
        for bpm in (np.nan, np.inf, 0., 121.):
            with self.assertRaises(ValueError):
                exercise('hold_low_move', bpm=bpm)
        with self.assertRaises(ValueError):
            exercise('song_fit')
        slow, fast = exercise('hold_low_move', 'L', 30.), exercise('hold_low_move', 'L', 60.)
        self.assertEqual([n.pitch for n in slow['notes']], [n.pitch for n in fast['notes']])
        self.assertEqual(slow['notes'][0].end, 2*fast['notes'][0].end)

    def notes(self):
        notes = [Note(0., 1.6, 48, 60, 2), Note(.6, 1.2, 60, 80, 1),
                 Note(1.3, 1.8, 64, 70, 1), Note(3., 3.5, 80, 90, 1)]
        notes[0].touch, notes[0].lift = .8, .4
        return notes

    def test_compiled_fingering_and_body_centre_survive_window_choice(self):
        notes = self.notes()
        original = copy.deepcopy([vars(n) for n in notes])
        score = piano.compile_score(notes)
        with patch.object(piano, 'fingering', side_effect=AssertionError('recompiled')):
            a = piano.prepare_plan(compiled_score=score, start=.6, dur=.3)
            b = piano.prepare_plan(compiled_score=score, start=3., dur=.3)
        self.assertEqual(a.centre_x, b.centre_x)
        for side in ('R', 'L'):
            self.assertEqual(a.hands[side]['fing'], b.hands[side]['fing'])
            self.assertEqual(a.hands[side]['ev'], b.hands[side]['ev'])
            self.assertEqual(a.hands[side]['score_notes'], b.hands[side]['score_notes'])
        a.hands['R']['ev'][0].append((999.,))
        self.assertNotEqual(a.hands['R']['ev'][0], score.hands['R']['ev'][0])
        self.assertEqual([vars(n) for n in notes], original)

    def test_timing_copy_retains_touch_and_original_releases(self):
        notes = self.notes()
        score = piano.compile_score(notes, speed=2.)
        self.assertEqual(score.notes[0].end, .8)
        self.assertEqual(score.notes[0].touch, .8)
        self.assertEqual(score.notes[0].lift, .4)
        self.assertEqual(notes[0].end, 1.6)

    def test_complete_score_handles_silence_and_reports_out_of_keyboard(self):
        score = piano.compile_score([Note(0., 1., 20, 80, 2)])
        plan = piano.prepare_plan(compiled_score=score, start=10., dur=.2)
        self.assertEqual(plan.outside_keyboard, [[0., 1., 20]])
        self.assertEqual(plan.hands['L']['score_notes'], [(0., 1., 20)])

    def test_changed_controller_is_rejected_before_physics(self):
        plan = piano.prepare_plan(self.notes(), start=.6, dur=.2)
        with patch.object(piano, 'FREE_CONTROL', not piano.FREE_CONTROL):
            with self.assertRaises(ValueError):
                piano.solve_plan(plan)
        self.assertFalse(plan.consumed)

    def test_physical_warmup_reaches_ik_and_is_trimmed_only_after_arm_solve(self):
        for warm in (False, True):
            with self.subTest(warm=warm):
                plan = piano.prepare_plan(self.notes(), fps=24, start=.6, dur=.25,
                                          complete_score=True, physical_warmup=warm)
                observed = {}
                def physics(hands, times, j0, count, start, *args):
                    observed['j0'] = j0
                    posed = {}
                    for side, x in [('R', .2), ('L', -.2)]:
                        hand = HandRig(side)
                        rotation, position = hand.sk.rest_root()
                        position = np.array([x, -.1, .03])
                        _, _, points = hand.points(np.r_[position, np.zeros(3), hand.q_rest], rotation)
                        posed[side] = dict(wrist=position.tolist(), fingers=np.asarray(points).tolist(),
                            elbow=(position+[0., -.25, .1]).tolist(), root={'pos': position.tolist()})
                    return [{'t': float(times[j]-start), 'keys': {}, 'hands': copy.deepcopy(posed)}
                            for j in range(j0, count)]
                def arms(frames, fps):
                    observed['arm_frames'] = len(frames)
                    return {}
                with patch.object(piano, 'HAND_MODEL', 'mpfb'):
                    plan.settings = piano._plan_settings()
                    with patch.object(piano, '_pass3_rig', side_effect=physics), \
                         patch.object(piano.performer, 'relax_arm_track', side_effect=arms), \
                         patch.object(piano, '_rig') as rig:
                        rig.return_value.sk.scale = 1.
                        result = piano.solve_plan(plan)
                self.assertEqual(observed['j0'], 0 if warm else 48)
                self.assertEqual(observed['arm_frames'], 54 if warm else 6)
                self.assertEqual(len(result['frames']), 6)
                self.assertAlmostEqual(result['frames'][0]['t'], 0.)
                self.assertEqual(len(result['warmup']['frames']), 48 if warm else 0)
                self.assertEqual(result['key_action_ledger'],plan.action_ledger)
                with self.assertRaises(ValueError):
                    piano.solve_plan(plan)

    def test_empty_warmup_is_unobserved_and_nan_cannot_pass_order_gate(self):
        self.assertIsNone(wrist_order_audit([], 24)['passed'])
        with self.assertRaises(ValueError):
            wrist_order_audit([{'hands': {'R': {'wrist': [np.nan, 0., 0.]},
                                        'L': {'wrist': [0., 0., 0.]}}}], 24)

    def test_render_partitions_rejoin_exactly_and_reject_modified_motion(self):
        animation = dict(start=282.9, fps=24, frames=[dict(t=i/24., keys={'60': .5+i*.01},
            hands={'R': {'root': {'pos': [i*.001, 0., 0.]}}}, body={'marker': i}) for i in range(96)])
        original = copy.deepcopy(animation)
        parts = [export_window(animation, 0, 48), export_window(animation, 48, 96)]
        self.assertEqual(rejoin_windows(parts)['frames'], original['frames'])
        self.assertEqual(animation, original)
        with self.assertRaises(ValueError):
            rejoin_windows(parts[::-1])
        with self.assertRaises(ValueError):
            rejoin_windows(parts[:1])
        parts[1]['frames'][0]['keys']['60'] = .999
        with self.assertRaises(ValueError):
            rejoin_windows(parts)


if __name__ == '__main__':
    unittest.main()
