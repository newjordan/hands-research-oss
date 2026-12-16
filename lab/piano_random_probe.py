"""Configuration-matched draft probe with seeded, rotating pieces and windows.

This is a short-window experiment, NOT a replay of the 260--320 second minute:
physical warmup and all downstream stages run, but smoothing boundaries differ.
Keep its paired baseline/candidate on exactly the same window and controller.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import time

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['HAND_SCALE'] = '.7284'
os.environ.pop('PIANO_OVR', None)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout import feeling, midi, piano

PIECES = [
    'brahms_intermezzo_op118_no2.mid', 'burgmuller_op100_no2.mid',
    'chopin_nocturne_cs_minor_posth.mid', 'clair_de_lune.mid',
    'clementi_op36_no1_mvt1.mid', 'czerny_op840_no3.mid',
    'knights_suite.mid', 'KV331_3_RondoAllaTurca.mid',
    'rach_prelude_op3_no2.mid',
]


def configure_draft():
    """Same effective controller overrides as rough_piano_minute, not defaults."""
    piano.RIG_W = {**piano.RIG_W, 'iters': 4}
    piano.FINGER_ITERS = 6
    piano.EASE_ITERS = 0
    piano.FREE_CONTROL = True
    piano.FINGER_CONTINUITY = True
    piano.SOLVED_FREE_CARRY = True
    piano.WRIST_CARRY = True


def duty_wrist_control(original):
    """Diagnostic ablation: condition lateral placement on actual IK duties.

    Does not erase score holds absent from the controller's single-key digits;
    those remain failures under the independent original-note evaluator.
    """
    def reference(hand, name, times, fallback=None):
        result = original(hand, name, times, fallback)
        if result is None:
            return result
        result = result.copy()
        from blockout.rig.skeleton import hand_scale
        scale = hand_scale() / (17.7 / 24.3)
        model = piano._wrist_model()
        for i, time_ in enumerate(times):
            j = int(np.searchsorted(hand['_probe_times'], time_))
            positions, weights = [], []
            for finger, assignment in enumerate(hand['act'][j]):
                gain = float(hand['activation'][j][finger])
                if assignment is None or gain <= 0.:
                    continue
                pitch = assignment[0]
                key = f'{name}{finger}.{"black" if piano.is_black(pitch) else "white"}'
                offset = model['offset'].get(key) or model['offset'][f'{name}{finger}.white']
                positions.append(piano.key_x(pitch) + offset['median'][0] * scale)
                weights.append(gain)
            if weights:
                result[i, 0] = np.average(positions, weights=weights)
        return result
    return reference


class StageTrace:
    """Observe actual solves without adding optimization or changing inputs."""
    def __init__(self):
        self.original = piano._solve_frame
        self.records = []
        self.phase = None
        self.last_j = None
        self.pass_index = 0

    def __call__(self, hands, j, targets, est_depth, prev, **kwargs):
        phase = 'whole_hand' if kwargs.get('roots') is None else (
            'finger_refine' if kwargs.get('forearms') is None else 'final')
        if phase != self.phase or (self.last_j is not None and j < self.last_j):
            self.pass_index += 1
        self.phase, self.last_j = phase, j
        solved = self.original(hands, j, targets, est_depth, prev, **kwargs)
        for name, H in hands.items():
            x, rr, rp, pts, pressing, pads, ref_pos, miss = solved[name]
            assigned = [None if a is None else int(a[0]) for a in H['act'][j]]
            self.records.append(dict(stage=phase, pass_index=self.pass_index, j=j,
                hand=name, assigned=assigned, activation=np.asarray(H['activation'][j]).tolist(),
                targets=np.asarray(targets[name]).tolist(), pads=np.asarray(pads).tolist(),
                target_error_mm=(1000*np.linalg.norm(np.asarray(pads)-targets[name], axis=1)).tolist(),
                x=np.asarray(x).tolist(), rotation=np.asarray(rr).tolist(),
                root=np.asarray(rp).tolist(), reference=np.asarray(ref_pos).tolist(),
                planned_root=np.asarray(piano._plan_root(H, name, j)[1]).tolist()))
        return solved

    def __enter__(self):
        piano._solve_frame = self
        return self

    def __exit__(self, *args):
        piano._solve_frame = self.original


def load_piece(src):
    notes = midi.read(str(src))
    beats, downbeats = midi.beats(str(src), 1.)
    options = dict(beats=beats, downbeats=downbeats)
    feel = src.with_suffix('.feeling.json')
    if feel.exists():
        chart = feeling.Chart(str(feel), downbeats)
        notes, clock = feeling.perform(notes, chart, 0)
        options = dict(beats=[float(clock(x)) for x in beats],
            downbeats=[float(clock(x)) for x in downbeats],
            schedule=[(float(clock(x)), h) for x, h in chart.heads],
            energy_fn=lambda t: float(np.clip(1.4*chart.at('strength', np.interp(t, clock.tp, clock.ts)), 0, 1)))
    return notes, options


def main(argv=None, *, experiment=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--seed', type=int, default=None)
    ap.add_argument('--n', type=int, default=3)
    ap.add_argument('--piece', choices=PIECES, action='append')
    ap.add_argument('--dur', type=float, default=4.)
    ap.add_argument('--start', type=float, default=None, help='default: seeded random scored window')
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--trace', action='store_true')
    ap.add_argument('--planned-wrist-control', action='store_true',
                    help='diagnostic only: substitute pre-model placement; retain model prior')
    ap.add_argument('--duty-wrist-control', action='store_true',
                    help='diagnostic only: current IK duties condition lateral wrist reference')
    args = ap.parse_args(argv)
    if args.dur <= 0 or not np.isfinite(args.dur) or args.n < 1:
        ap.error('positive finite duration and piece count required')
    if args.start is not None and (args.start < 0 or not np.isfinite(args.start)):
        ap.error('start must be finite and nonnegative')
    if args.planned_wrist_control and args.duty_wrist_control:
        ap.error('choose exactly one isolated wrist-reference intervention')
    if experiment and (args.planned_wrist_control or args.duty_wrist_control):
        ap.error('do not combine a phase experiment with wrist-reference interventions')
    if args.out.exists():
        ap.error('refusing to overwrite prior evidence')
    if any(args.out.parent.glob(args.out.stem + '.*.anim.json')):
        ap.error('refusing to overwrite prior animation evidence')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    pins = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (Path(__file__), ROOT/'blockout/piano.py', ROOT/'blockout/rig/hand.py')}
    seed = args.seed if args.seed is not None else time.time_ns()
    rng = random.Random(seed)
    picks = args.piece or rng.sample(PIECES, min(args.n, len(PIECES)))
    configure_draft()
    if args.planned_wrist_control:
        piano._learned_wrist = lambda H, name, ts, fallback=None: fallback.copy()
    if args.duty_wrist_control:
        piano._learned_wrist = duty_wrist_control(piano._learned_wrist)
    rows = []
    for index, name in enumerate(picks):
        src = ROOT / 'examples/piano' / name
        notes, options = load_piece(src)
        start = args.start
        if start is None:
            # Pick a scored onset, not a hard-coded time or a silent tail.
            onsets = sorted({n.start for n in notes if n.start <= max(x.end for x in notes)-args.dur})
            start = rng.choice(onsets) if onsets else 0.
        identity = hashlib.sha256(json.dumps([[n.start, n.end, n.pitch, n.velocity, n.track]
                                             for n in notes]).encode()).hexdigest()
        score = piano.compile_score(notes, preserve_source_holds=True)
        plan = piano.prepare_plan(compiled_score=score, fps=24, start=start,
                                  dur=args.dur, physical_warmup=True, **options)
        if args.duty_wrist_control:
            for hand in plan.hands.values():
                hand['_probe_times'] = plan.times
        tick = time.monotonic()
        print('PROBE_STARTED', name, start, args.dur, flush=True)
        trace = StageTrace()
        if args.trace:
            with trace:
                anim = piano.solve_plan(plan)
        else:
            anim = piano.solve_plan(plan)
        qa = anim.get('qa') or {}
        row = dict(piece=name, seed=seed, start=start, duration=args.dur,
            intervention=('planned-reference' if args.planned_wrist_control else
                          'current-duty-lateral-reference' if args.duty_wrist_control else 'none'),
            source_files_sha256=pins,
            source_note_sha256=identity, physical_warmup=True, controller=piano._plan_settings(),
            seconds=round(time.monotonic()-tick, 1), qa=qa,
            penetration=qa.get('penetrating_over_1mm'), max_pen_mm=qa.get('max_penetration_mm'),
            reach_miss=qa.get('reach', {}).get('miss_over_3mm'),
            reach_frames=qa.get('reach', {}).get('pressing_frames'),
            max_reach_mm=qa.get('reach', {}).get('max_miss_mm'),
            crossed=qa.get('order', {}).get('crossed_pairs'),
            overlap_frames=qa.get('hands', {}).get('overlap_frames_over_3mm'),
            accepted=anim.get('performance_accepted', False))
        if experiment:
            row.update(experiment, accepted=False)
        stem = args.out.with_suffix('')
        stem.parent.mkdir(parents=True, exist_ok=True)
        prefix = Path(str(stem)+f'.{index}')
        Path(str(prefix)+'.anim.json').write_text(json.dumps(anim))
        if args.trace:
            Path(str(prefix)+'.trace.json').write_text(json.dumps(dict(
                start=start, fps=24, internal_start=float(plan.times[0]), records=trace.records)))
        rows.append(row)
        report = dict(seed=seed, picks=picks, rows=rows,
            status='complete' if index + 1 == len(picks) else 'partial',
            scope='paired short-window draft experiment, not original minute replay')
        if experiment:
            report.update(experiment)
        # A partial candidate report must already identify the intervention.
        # First publication cannot clobber old evidence; later snapshots replace
        # only the report created by this run, without truncating on write errors.
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', dir=args.out.parent,
                prefix=args.out.name + '.', suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            try:
                json.dump(report, stream, indent=1)
                stream.write('\n')
                stream.flush()
                os.fsync(stream.fileno())
            except BaseException:
                temporary.unlink()
                raise
        try:
            if index == 0:
                os.link(temporary, args.out)
            else:
                os.replace(temporary, args.out)
        finally:
            temporary.unlink(missing_ok=True)
        print('PROBE', json.dumps(row), flush=True)


if __name__ == '__main__':
    main()
