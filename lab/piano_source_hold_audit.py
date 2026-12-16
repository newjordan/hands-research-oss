"""Measure the frozen minute's exact source-hold gates, without changing motion."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blockout.rig.hold_ownership import Hold, classify, minimum_reassignment_bound


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bound_name(path):
    path = Path(path).resolve()
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def write_new(path, value):
    with Path(path).open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'artifacts/realism/piano_rough_60s_20261015_strict/performance.anim.json')
    parser.add_argument('--notes', type=Path, default=ROOT / 'artifacts/realism/piano_rough_60s_20261015_strict/notes.json')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    source_path, notes_path = args.source.resolve(), args.notes.resolve()
    source_pin, notes_pin = sha(source_path), sha(notes_path)
    animation = json.loads(source_path.read_text())
    notes = json.loads(notes_path.read_text())
    records = animation['key_action_ledger']['records']
    if len(records) != len(notes):
        raise ValueError('source notes and ledger count disagree')
    # Bind every source id back to the immutable original input, not actions alone.
    for index, record in enumerate(records):
        n = record['source']
        if (n['source_id'] != index or
                [n[k] for k in ('start', 'end', 'pitch', 'velocity', 'track')] != notes[index]):
            raise ValueError('original note/source identity mismatch')
    holds = [Hold.from_record(row) for row in records]
    start = Fraction(animation['start'])
    # Explicit frozen source window, not rounded final-frame time.
    end = start + Fraction(len(animation['frames']), animation['fps'])
    grade = classify(holds, start, end)
    grade['minimum_reassignment'] = minimum_reassignment_bound(grade['conflict_edges'])
    frame_times = [Fraction(float(animation['start']) + frame['t']) for frame in animation['frames']]
    global_overloads = []
    per_hand_overloads = []
    global_excess, hand_excess = Fraction(0), Fraction(0)
    for index, cell in enumerate(grade['cells']):
        a, b = Fraction(cell['start']), Fraction(cell['end'])
        if cell['global_capacity_violation']:
            global_excess += (b-a) * (len(cell['global_distinct_keys'])-10)
            global_overloads.append(dict(cell_index=index, absolute_start=float(a),
                absolute_end=float(b), duration_ms=1000*float(b-a),
                keys=cell['global_distinct_keys'], source_ids=cell['active_source_ids'],
                visible_frame_indices=[i for i, t in enumerate(frame_times) if a <= t < b]))
        for witness in cell['capacity_violations']:
            hand_excess += (b-a) * (len(witness['pitches'])-5)
            per_hand_overloads.append(dict(cell_index=index, absolute_start=float(a),
                absolute_end=float(b), duration_ms=1000*float(b-a), **witness))
    grade.update(clip_start=str(start), clip_end=str(end),
        total_source_notes=len(holds), onset_notes_in_clip=sum(start <= h.start < end for h in holds),
        incoming_source_holds=sum(h.start < start < h.end for h in holds),
        global_capacity_witnesses=global_overloads, per_hand_capacity_witnesses=per_hand_overloads,
        global_minimum_unserved_key_seconds=str(global_excess),
        fixed_hand_minimum_unserved_key_seconds=str(hand_excess),
        input_sha256={bound_name(p): sha(p) for p in
            (source_path, notes_path, Path(__file__).resolve(), ROOT / 'blockout/rig/hold_ownership.py')},
        run_status='reported', rig_promoted=False, source_modified=False,
        bounds_scope='minimum changed source IDs is old-conflict vertex cover ONLY, not a feasible new fingering; capacity bounds allow arbitrary reassignments within declared policy',
        full_gate_status=('blocked_by_source_hold_capacity'
            if Fraction(grade['capacity_violation_seconds']) else
            'blocked_by_current_fingering' if Fraction(grade['conflict_seconds']) else
            'necessary_source_gate_clear_other_gates_unvalidated'))
    if sha(source_path) != source_pin or sha(notes_path) != notes_pin:
        raise ValueError('source drift during measurement')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_new(args.out, grade)
    summary = {k: grade[k] for k in ('status', 'source_notes', 'onset_notes_in_clip',
        'incoming_source_holds', 'max_distinct_keys_per_hand', 'max_global_distinct_keys')}
    summary.update(conflict_seconds=float(Fraction(grade['conflict_seconds'])),
        fixed_hand_overload_seconds=float(Fraction(grade['capacity_violation_seconds'])),
        global_overload_ms=1000*float(Fraction(grade['global_capacity_violation_seconds'])),
        minimum_changed_source_ids=grade['minimum_reassignment']['minimum_changed_source_ids'],
        exact_event_cells=len(grade['cells']), old_conflict_edges=len(grade['conflict_edges']),
        performance_accepted=False)
    print(json.dumps(summary, indent=2))
    print('SOURCE_HOLD_CAPACITY_MEASURED; ' + grade['full_gate_status'].upper())


if __name__ == '__main__':
    main()
