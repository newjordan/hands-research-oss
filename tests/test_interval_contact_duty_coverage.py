"""Contact duty coverage is a precondition, independent of FK or cell budgets."""
import unittest

from lab.piano_interval_contact_trial import held_sources_for_segment


class HeldDutyCoverageTests(unittest.TestCase):
    @staticmethod
    def data(records, roles=None):
        return ({'selected_source_ids': [r['source_id'] for r in records],
                 'source_records': records},
                {'roles': roles if roles is not None else
                 [[r['source_id'], i] for i, r in enumerate(records)]})

    @staticmethod
    def duty(sid, start, end):
        return {'source_id': sid, 'start': start, 'end': end}

    def test_short_hold_away_from_midpoint_must_not_be_omitted(self):
        proto, patch = self.data([self.duty(1, 0., 1.), self.duty(2, .1, .2)])
        with self.assertRaisesRegex(ValueError, 'split at duty edges'):
            held_sources_for_segment(proto, patch, 0., 1.)

    def test_short_hold_after_midpoint_must_not_be_omitted(self):
        proto, patch = self.data([self.duty(1, 0., 1.), self.duty(2, .8, .9)])
        with self.assertRaisesRegex(ValueError, 'split at duty edges'):
            held_sources_for_segment(proto, patch, 0., 1.)

    def test_partial_midpoint_hold_is_rejected(self):
        proto, patch = self.data([self.duty(1, .2, .8)])
        with self.assertRaisesRegex(ValueError, 'split at duty edges'):
            held_sources_for_segment(proto, patch, 0., 1.)

    def test_missing_selected_role_is_rejected_even_off_midpoint(self):
        proto, patch = self.data([self.duty(1, 0., 1.), self.duty(2, .1, .2)], [[1, 0]])
        with self.assertRaisesRegex(ValueError, 'missing selected source'):
            held_sources_for_segment(proto, patch, 0., 1.)

    def test_aligned_adjacent_duties_use_positive_length_overlap(self):
        records = [self.duty(1, 0., .2), self.duty(2, .2, 1.)]
        proto, patch = self.data(records)
        self.assertEqual(held_sources_for_segment(proto, patch, 0., .2), [(records[0], 0)])
        self.assertEqual(held_sources_for_segment(proto, patch, .2, 1.), [(records[1], 1)])

    def test_simultaneous_full_segment_holds_are_all_returned(self):
        records = [self.duty(1, -.1, 1.1), self.duty(2, 0., 1.)]
        proto, patch = self.data(records)
        self.assertEqual(held_sources_for_segment(proto, patch, 0., 1.),
                         [(records[0], 0), (records[1], 1)])

    def test_duplicate_role_is_rejected(self):
        proto, patch = self.data([self.duty(1, 0., 1.)], [[1, 0], [1, 1]])
        with self.assertRaisesRegex(ValueError, 'duplicate role'):
            held_sources_for_segment(proto, patch, 0., 1.)

    def test_empty_held_segment_is_not_a_certificate(self):
        proto, patch = self.data([self.duty(1, 2., 3.)])
        with self.assertRaisesRegex(ValueError, 'no held source'):
            held_sources_for_segment(proto, patch, 0., 1.)


if __name__ == '__main__':
    unittest.main()
