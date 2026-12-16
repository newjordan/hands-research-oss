"""Exhaustive sampled source-duty span bound, independent of IK/fingering.

This is a necessary-condition diagnostic under the current model, NOT an
anatomical impossibility proof for real pianists and NOT a policy for shortening
notes. Score timings and duties are never changed. Input MIDI note-offs remain
physical duties; CC64 is reported as context, not used to silently release keys.
"""
import argparse
from collections import defaultdict
from dataclasses import asdict
import hashlib
import itertools
import json
from pathlib import Path

from blockout import piano
from blockout.midi import control_changes
from lab.piano_random_probe import load_piece


def partition_bound(pitches, key_x, max_keys=5):
    """Enumerate ALL partitions, including crossed/interleaved hand ownership."""
    pitches = sorted(set(pitches))
    if len(pitches) > max_keys * 2:
        return None, None
    best, best_partition = float('inf'), None
    for k in range(max(0, len(pitches)-max_keys), min(max_keys, len(pitches))+1):
        for left in itertools.combinations(pitches, k):
            right = [p for p in pitches if p not in left]
            span = lambda ps: abs(key_x(max(ps))-key_x(min(ps))) if ps else 0.
            cost = max(span(left), span(right))
            if cost < best:
                best, best_partition = cost, [list(left), right]
    return best, best_partition


def inspect(animation, notes, max_span):
    assigned = defaultdict(list)
    for side, slices in animation['fingering'].items():
        for group in slices:
            for start, pitch, finger in group:
                assigned[(round(start, 3), int(pitch))].append((side, int(finger)))
    records, infeasible, conflicting = [], 0, 0
    for i, frame in enumerate(animation['frames']):
        time = animation['start'] + frame['t']
        # Same interior-of-duty tolerance as the existing incoming-hold audit.
        active = [(sid, n) for sid, n in enumerate(notes)
                  if n.start+min(.08, (n.end-n.start)*.25) <= time
                  <= n.end-min(.04, (n.end-n.start)*.1)]
        bound, partition = partition_bound([n.pitch for _, n in active], piano.key_x)
        impossible = bound is None or bound > max_span + 1e-10
        infeasible += int(impossible)
        occupancy = defaultdict(list)
        for sid, n in active:
            for slot in assigned[(round(n.start, 3), n.pitch)]:
                occupancy[slot].append(dict(source_id=sid, pitch=n.pitch, start=n.start, end=n.end))
        conflicts = [dict(side=s, finger=f, duties=rows) for (s, f), rows in occupancy.items()
                     if len(set(r['pitch'] for r in rows)) > 1]
        conflicting += bool(conflicts)
        records.append(dict(frame=i, time=time, pitches=sorted(set(n.pitch for _, n in active)),
            event_ids=[sid for sid, n in active], best_possible_max_hand_span_mm=None if bound is None else bound*1000,
            best_partition=partition, infeasible_under_model=impossible, assigned_finger_conflicts=conflicts))
    return dict(audited_frames=len(records), infeasible_all_ownerships_frames=infeasible,
                conflicting_current_finger_frames=conflicting, records=records)


def inspect_intervals(notes, start, end, max_span):
    """Exact event sweep of interior duties; no sampling between breakpoints.

    These are necessary conditions only. Time-varying ownership and unlimited
    hand transport are allowed by this relaxation, so infeasibility is useful,
    but feasibility does not prove a playable plan. Do not alter note durations.
    """
    if end < start:
        raise ValueError('Reversed audit interval')
    duties = [(sid, n, n.start+min(.08, (n.end-n.start)*.25),
               n.end-min(.04, (n.end-n.start)*.1)) for sid, n in enumerate(notes)]
    breaks = sorted({start, end} | {max(start, min(end, t))
                    for _, _, a, b in duties for t in (a, b)})
    records, total = [], 0.
    for a, b in zip(breaks, breaks[1:]):
        if b <= a:
            continue
        time = (a+b)*.5
        active = [(sid, n) for sid, n, lo, hi in duties if lo < time < hi]
        bound, partition = partition_bound([n.pitch for _, n in active], piano.key_x)
        if bound is None or bound > max_span+1e-10:
            total += b-a
            records.append(dict(start=a, end=b, duration=b-a,
                pitches=sorted(set(n.pitch for _, n in active)), event_ids=[sid for sid, _ in active],
                best_possible_max_hand_span_mm=None if bound is None else bound*1000,
                best_partition=partition))
    return dict(scope='All open event intervals; same interior-duty tolerance as sampled audit',
                start=start, end=end, elementary_intervals=max(0, len(breaks)-1),
                infeasible_intervals=len(records), infeasible_duration_s=total, records=records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--animation', type=Path, required=True)
    parser.add_argument('--midi', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    animation = json.loads(args.animation.read_text())
    notes, _ = load_piece(args.midi)
    source = [(n.start, n.end, n.pitch, n.velocity, n.track) for n in notes]
    result = inspect(animation, notes, piano.HAND_SPAN)
    assert source == [(n.start, n.end, n.pitch, n.velocity, n.track) for n in notes]
    end = animation['start'] + animation['frames'][-1]['t'] if animation['frames'] else animation['start']
    result['clip_event_sweep'] = inspect_intervals(notes, animation['start'], end, piano.HAND_SPAN)
    result['full_score_event_sweep'] = inspect_intervals(notes, 0., max((n.end for n in notes), default=0.), piano.HAND_SPAN)
    pedal = control_changes(str(args.midi), 64)
    context = [asdict(e) for e in pedal if animation['start']-2 <= e.time <= end]
    result.update(status='reported', hand_span_mm=piano.HAND_SPAN*1000,
        scope='Sampled original MIDI duties; <=5 distinct keys/hand; all two-hand partitions. Model necessary condition, not full anatomical feasibility.',
        midi=str(args.midi), animation=str(args.animation), source_notes_unchanged=True,
        cc64_events_near_window=context, all_cc64_events=len(pedal),
        input_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.midi, args.animation)},
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        naturalness_validated=False, performance_accepted=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print('DUTY_BOUND_REPORTED', result['infeasible_all_ownerships_frames'], '/', result['audited_frames'],
          'all-ownership infeasible frames;', result['conflicting_current_finger_frames'], 'current-finger conflict frames')


if __name__ == '__main__':
    main()
