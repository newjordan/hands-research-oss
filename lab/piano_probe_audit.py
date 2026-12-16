"""Independent short-window contacts, including incoming score holds.

The existing onset evaluator intentionally scopes holds to scored onsets. This
additional audit includes all score notes overlapping the visible probe, using
its exact 2 mm pad contact and .5 key-depth criteria; no cropped hold is success.
It is sampled pad geometry, not a continuous mesh/naturalness certificate.
"""
import argparse
import json
from pathlib import Path

from lab.piano_random_probe import ROOT, load_piece
from blockout.rig_qa import analyze, pad_on_key, key_surface


def incoming_holds(animation, notes):
    assignment = {}
    for side, slices in animation['fingering'].items():
        for row in slices:
            for time, pitch, finger in row:
                assignment.setdefault((round(time, 3), int(pitch)), []).append((side, int(finger)))
    keyboard = {int(k['pitch']): k for k in animation['keyboard']}
    total = contact = missing = conflicting_frames = 0
    incoming_total = incoming_contact = 0
    for frame in animation['frames']:
        time = animation['start'] + frame['t']
        occupied = {}
        for note in notes:
            a, b, pitch = note.start, note.end, note.pitch
            hold_start = a + min(.080, max(b-a, 0.) * .25)
            hold_end = b - min(.040, max(b-a, 0.) * .10)
            if not hold_start <= time <= hold_end or pitch not in keyboard:
                continue
            assigned = assignment.get((round(a, 3), pitch), [])
            total += 1
            incoming = a < animation['start']
            incoming_total += incoming
            missing += not bool(assigned)
            valid = False
            for side, finger in assigned:
                occupied.setdefault((side, finger), set()).add(pitch)
                hand = frame['hands'].get(side)
                if hand is None:
                    continue
                pad = hand['pads'][finger]
                depth = frame['keys'].get(str(pitch), 0.)
                key = keyboard[pitch]
                valid |= (pad_on_key(pad, key, keyboard) and
                          abs(pad[2] - key_surface(key, pad[1], depth)) <= .002 and depth >= .5)
            contact += valid
            incoming_contact += bool(valid and incoming)
        conflicting_frames += any(len(pitches) > 1 for pitches in occupied.values())
    return dict(score_hold_frames=total, contact_frames=int(contact),
                contact_fraction=contact/total if total else None,
                incoming_hold_frames=incoming_total, incoming_contact_frames=int(incoming_contact),
                unassigned_hold_frames=missing,
                frames_with_incompatible_same_finger_holds=int(conflicting_frames),
                scope='All original score holds overlapping visible frames, 2mm pad geometry; not exact skin')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('probe', type=Path, nargs='+')
    args = parser.parse_args()
    for path in args.probe:
        data = json.loads(path.read_text())
        for index, row in enumerate(data['rows']):
            stem = path.with_suffix('')
            animation = json.loads(Path(str(stem) + f'.{index}.anim.json').read_text())
            notes, _ = load_piece(ROOT/'examples/piano'/row['piece'])
            result = analyze(animation, notes, start=row['start'], duration=row['duration'])
            result['overlapping_score_holds'] = incoming_holds(animation, notes)
            Path(str(stem) + f'.{index}.audit.json').write_text(json.dumps(result, indent=1))
            print(path.stem, row['piece'], json.dumps(dict(
                onsets=[result['notes']['onset_physical_contact'],result['notes']['count']],
                firm=[result['controller_phase']['firm_contact_frames'],
                      result['controller_phase']['firm_assigned_finger_frames']],
                holds=result['overlapping_score_holds'])))


if __name__ == '__main__':
    main()
