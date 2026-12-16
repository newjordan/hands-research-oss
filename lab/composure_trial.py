"""Matched, complete-controller composure trial; diagnostic motion only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--free', action='store_true')
    parser.add_argument('--wrist', action='store_true')
    parser.add_argument('--formation', action='store_true', help='Carry working fingertips instead of returning home')
    parser.add_argument('--solved-carry', action='store_true', help='Use previous achieved idle digit FK at the current wrist')
    parser.add_argument('--fixed-wrist-carry', action='store_true', help='Only apply achieved carry in the fixed-wrist second-pass digit solve')
    parser.add_argument('--contact-first-carry', action='store_true', help='Solve planned assigned pads first, then lock those digits during idle carry (extra solve budget)')
    parser.add_argument('--unlocked-contact-control', action='store_true', help='Retain both solve stages but allow the secondary stage to move assigned digits')
    parser.add_argument('--compact', action='store_true', help='Prefer one hand for compact key sets')
    parser.add_argument('--ordered', action='store_true')
    parser.add_argument('--full-score', action='store_true', help='Compile ownership and fingering once for the full score')
    parser.add_argument('--source-holds', action='store_true', help='Opt-in unshortened original holds; requires --full-score; conflicts remain failures')
    parser.add_argument('--hand-scale', type=float, default=.7284)
    parser.add_argument('--start', type=float, default=247.)
    parser.add_argument('--seconds', type=float, default=6.)
    parser.add_argument('--midi', type=Path, default=ROOT / 'examples/piano/knights_suite.mid')
    parser.add_argument('--feeling', type=Path, help='Optional matching performance chart; omit to preserve raw MIDI when no sibling chart exists')
    args = parser.parse_args()
    for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
        os.environ[key] = '1'
    if not 0 < args.hand_scale <= 2:
        parser.error('Hand scale must be finite and in (0, 2]')
    if args.compact and not args.ordered:
        parser.error('--compact requires --ordered')
    if args.solved_carry and not args.formation:
        parser.error('--solved-carry requires --formation')
    if args.fixed_wrist_carry and not args.solved_carry:
        parser.error('--fixed-wrist-carry requires --solved-carry')
    if args.contact_first_carry and not args.fixed_wrist_carry:
        parser.error('--contact-first-carry requires --fixed-wrist-carry')
    if args.unlocked_contact_control and not args.contact_first_carry:
        parser.error('--unlocked-contact-control requires --contact-first-carry')
    if args.source_holds and not args.full_score:
        parser.error('--source-holds requires --full-score; never infer original gates from a cropped solve')
    os.environ['HAND_SCALE'] = str(args.hand_scale)
    overrides = dict(PRESS_AXES=[20., 1., 20.], PRESS_AXES_BLACK=[20., 20., 20.],
        REPAIR_ITERS=2, PRESS_OVERSHOOT=.003, REACH_SPLIT=True,
        FREE_CONTROL=args.free, WRIST_CARRY=args.wrist, NO_HAND_CROSS=args.ordered,
        FINGER_CONTINUITY=args.formation, COMPACT_HANDS=args.compact,
        SOLVED_FREE_CARRY=args.solved_carry, SOLVED_CARRY_FIXED_WRIST=args.fixed_wrist_carry,
        CONTACT_FIRST_CARRY=args.contact_first_carry, CONTACT_LOCK_ASSIGNED=not args.unlocked_contact_control)
    os.environ['PIANO_OVR'] = json.dumps(overrides)
    from blockout import midi, feeling, piano
    source = args.midi.resolve()
    if not source.is_file() or not source.is_relative_to(ROOT):
        parser.error('--midi must be an existing file inside the repository')
    feeling_file = args.feeling.resolve() if args.feeling else source.with_suffix('.feeling.json')
    if args.feeling and (not feeling_file.is_file() or not feeling_file.is_relative_to(ROOT)):
        parser.error('--feeling must be an existing matching chart inside the repository')
    if not feeling_file.is_file():
        feeling_file = None
    code = list((ROOT / 'blockout').rglob('*.py')) + [ROOT / 'lab/composure_trial.py', source]
    if feeling_file:
        code.append(feeling_file)
    fingerprints = {str(p.relative_to(ROOT)): sha(p) for p in code}
    notes = midi.read(source)
    beats, downbeats = midi.beats(source, 1.)
    chart = feeling.Chart(str(feeling_file), downbeats) if feeling_file else None
    if chart:
        notes, timing = feeling.perform(notes, chart, 0)
    else:
        timing = lambda t: t  # Raw MIDI timing/duration/velocity remain intact.
    original = [[n.start, n.end, n.pitch, n.velocity, n.track] for n in notes]
    schedule = [(float(timing(t)), head) for t, head in chart.heads] if chart else []
    import numpy as np
    energy = (lambda t: float(np.clip(1.4 * chart.at('strength', np.interp(t, timing.tp, timing.ts)), 0, 1))) if chart else None
    began = time.monotonic()
    kwargs = dict(fps=24, start=args.start, dur=args.seconds, speed=1.,
        beats=[float(timing(b)) for b in beats], downbeats=[float(timing(b)) for b in downbeats],
        schedule=schedule, energy_fn=energy, seed=0)
    if args.full_score:
        score = piano.compile_score(notes, preserve_source_holds=args.source_holds)
        plan = piano.prepare_plan(compiled_score=score, **kwargs)
    else:
        plan = piano.prepare_plan(notes, **kwargs)
    visible = plan.first_visible
    def path_stats(H):
        result = {}
        for key in ('TIP', 'Tf'):
            values = H[key][visible:]
            delta = np.diff(values, axis=0)
            result[key] = dict(middle_vertical_path_mm=float(np.sum(np.abs(delta[:, 2, 2])) * 1000),
                all_finger_vertical_path_mm=float(np.sum(np.abs(delta[:, :, 2])) * 1000),
                middle_total_path_mm=float(np.sum(np.linalg.norm(delta[:, 2], axis=1)) * 1000),
                middle_height_range_mm=float(np.ptp(values[:, 2, 2]) * 1000),
                scope='Planned/sprung absolute targets, not solved skin, energy or human motion')
        return result
    target_motion = {side: path_stats(H) for side, H in plan.hands.items()}
    animation = piano.solve_plan(plan)
    assert animation['hand_scale'] == args.hand_scale
    assert len(animation['frames']) == round(24 * args.seconds)
    assert original == [[n.start, n.end, n.pitch, n.velocity, n.track] for n in notes]
    assert all(sha(ROOT / path) == value for path, value in fingerprints.items())
    animation['geometry'] = dict(key_shape='notched', scope='identical renderer and independent audit')
    animation['experiment_provenance'] = dict(schema='piano-composure-factorial/v1',
        overrides=overrides, input_sha256=fingerprints,
        source_midi=str(source.relative_to(ROOT)),
        performance_chart=None if feeling_file is None else str(feeling_file.relative_to(ROOT)),
        source_timing='raw MIDI unchanged' if chart is None else 'declared seeded performance chart',
        original_score_unchanged=True, code_unchanged_during_run=True,
        candidate_exported=False, diagnostic_motion_exported=True, full_performance_accepted=False,
        seconds=time.monotonic() - began, target_motion=target_motion,
        whole_score_compiled=args.full_score,
        hypothesis='Primary planned solve then exact assigned-digit locking prevents secondary idle carry trading away primary contact; additional solver budget is explicit.'
              if args.contact_first_carry else 'Wrist-transported achieved free-digit FK reduces solved local motion without changing assigned targets.'
              if args.solved_carry else 'Carried working formation and compact ownership reduce unnecessary reset motion without losing music.'
            if args.formation or args.compact else 'Restrained FK rest digits and wrist-carried isolated reach improve composure without lost notes.')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(animation) + '\n')
    notes_file = args.output.with_suffix('.notes.json')
    notes_file.write_text(json.dumps(original) + '\n')
    print(json.dumps(dict(animation=str(args.output), animation_sha256=sha(args.output),
        notes_sha256=sha(notes_file), frames=len(animation['frames']), seconds=time.monotonic() - began,
        qa=animation['qa'], overrides=overrides)), flush=True)


if __name__ == '__main__':
    main()
