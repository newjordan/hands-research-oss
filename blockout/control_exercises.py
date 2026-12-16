"""Small original hand-control probes, not transcriptions or anatomy ground truth.

Keep exercise duties distinct from fingering chosen by the controller. A different
allocation may play the notes but does not establish the requested digit-control
test. Historical training material motivates the tasks, never forced lift angles.
"""
import math

from .midi import Note


KINDS = ('single_release', 'five_finger', 'hold_low_move', 'hold_high_move',
         'white_black', 'scale_transfer', 'wrist_relocation')


def exercise(kind, side='R', bpm=60.):
    """Return generated source notes and independently declared target duties."""
    if kind not in KINDS or side not in ('L', 'R'):
        raise ValueError('Known exercise and L/R hand required')
    if not math.isfinite(bpm) or not 20. <= bpm <= 120.:
        raise ValueError('Finite diagnostic tempo in 20..120 bpm required')
    beat = 60. / bpm
    base = 60 if side == 'R' else 48
    fingers = [1, 2, 3, 4, 5] if side == 'R' else [5, 4, 3, 2, 1]
    events = []

    def add(start, duration, pitch, finger, role='moving'):
        events.append(dict(start_beat=start, end_beat=start+duration,
                           pitch=base+pitch, suggested_finger=finger, role=role))

    if kind == 'single_release':
        for i in range(6):
            add(.5+i*.5, .25, 4, 3)
        target = 'Same-key press, release and free-key recovery; no other held digits.'
    elif kind in ('five_finger', 'white_black'):
        pitches = [0, 2, 4, 5, 7] if kind == 'five_finger' else [0, 1, 3, 5, 7]
        order = list(range(5)) + list(range(3, -1, -1))
        for i, digit in enumerate(order):
            add(.5+i*.5, .5, pitches[digit], fingers[digit])
        target = ('Sequential five-finger control without thumb transfer.' if kind == 'five_finger'
                  else 'Alternating finite white/black key-top contacts; no exaggerated finger lift.')
    elif kind in ('hold_low_move', 'hold_high_move'):
        low = kind == 'hold_low_move'
        add(.5, 3., 0 if low else 7, fingers[0 if low else 4], 'held')
        for i in range(5):
            add(1.+i*.5, .25, 2 if low else 5, fingers[1 if low else 3])
        target = 'Keep one outer key down while the neighboring digit presses and releases.'
    elif kind == 'scale_transfer':
        pitches = [0, 2, 4, 5, 7, 9, 11, 12]
        digits = ([1, 2, 3, 1, 2, 3, 4, 5] if side == 'R' else [5, 4, 3, 2, 1, 3, 2, 1])
        sequence = list(zip(pitches, digits)) + list(zip(pitches, digits))[-2::-1]
        for i, (pitch, finger) in enumerate(sequence):
            add(.5+i*.5, .5, pitch, finger)
        target = ('Smooth arm/hand transport with conventional scale fingering. Thumb passage '
                  'is a coordinated maneuver, not permission for skin interpenetration.')
    else:
        # Two comfortable local groups separated by silence: translation, not a
        # held octave reach or a geometrically scripted wrist trajectory.
        for group, shift in enumerate((0, 2)):
            for i, pitch in enumerate((0, 2, 4, 5, 7)):
                add(.5+group*3.5+i*.5, .35, pitch+shift, fingers[i])
        target = 'Transport the wrist/arm between two local five-key groups during the explicit rest.'

    events.sort(key=lambda e: (e['start_beat'], e['pitch']))
    notes = [Note(e['start_beat']*beat, e['end_beat']*beat, e['pitch'], 64,
                  1 if side == 'R' else 2) for e in events]
    for i, event in enumerate(events):
        event.update(source_id=i, start=notes[i].start, end=notes[i].end)
    return dict(schema='piano-hand-control-probe/v1', id=f'{side}_{kind}', kind=kind,
                hand=side, bpm=float(bpm), events=events, notes=notes,
                target=target, duration=max(n.end for n in notes)+.5*beat,
                origin='Original diagnostic patterns; no historical score transcription.',
                required_hand_scale=.7284, desired_fingering_is_not_forced=True,
                clinical_or_comfort_validation=False)


def compile_exercise(probe):
    """Use the existing strict physical-key plan; never trim exercise holds."""
    from . import piano
    from .key_actions import propose_key_plan
    notes = probe['notes']
    receipt = dict(records=[dict(input_id=i, output_id=i,
        input_note=[n.start, n.end, n.pitch, n.velocity, n.track],
        output_note=[n.start, n.end, n.pitch, n.velocity, n.track]) for i, n in enumerate(notes)])
    channels = {i: 0 if probe['hand'] == 'R' else 1 for i in range(len(notes))}
    plan = propose_key_plan(notes, receipt, channels)
    score = piano.compile_score(notes, key_action_plan=plan)
    other = 'L' if probe['hand'] == 'R' else 'R'
    reassigned = [n._score_event_id for row in score.hands[other]['fing'] for n, _ in row]
    actual = {n._score_event_id: f+1 for row in score.hands[probe['hand']]['fing'] for n, f in row}
    differences = [dict(source_id=e['source_id'], pitch=e['pitch'], expected=e['suggested_finger'],
                        actual=actual.get(e['source_id'])) for e in probe['events']
                   if actual.get(e['source_id']) != e['suggested_finger']]
    return score, dict(schema='piano-control-allocation/v1',
        strict_source_holds=True, suggested_fingering_matches=not differences,
        requested_hand_matches=not reassigned, reassigned_source_ids=sorted(set(reassigned)),
        fingering_differences=differences, key_action_plan=plan,
        input_note_count=len(notes), clinical_or_comfort_validation=False,
        performance_accepted=False)
