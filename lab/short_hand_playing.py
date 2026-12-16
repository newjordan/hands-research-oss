"""Fresh short-finger musical passage, exact performed score/audio, no archive motion.

Saves diagnostics even when posture/contact fail. Only locally reviewed candidates
may update the showcase; this runner never promotes a solve because it exited.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
os.environ.pop('PIANO_OVR', None)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
from blockout import feeling, midi, piano
from blockout.rig.playing_posture import audit_playing_posture
from blockout.rig.skeleton import HAND_MODEL_ID
from lab.normal_hand_delivery import save, sha


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--start', type=float, default=280.)
    p.add_argument('--duration', type=float, default=4.)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--profile', choices=('baseline', 'carried', 'pedal'), default='baseline')
    p.add_argument('--key-plan', type=Path, help='Validated revised gates; pedal profile only')
    args = p.parse_args()
    if args.key_plan is not None and args.profile != 'pedal':
        p.error('--key-plan requires --profile pedal')
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=False)
    if args.profile in ('carried', 'pedal'):
        # Arm translation remains available. Rest/preparation fingers stay near
        # their achieved curled formation, rather than old world-space spread.
        piano.FREE_CONTROL = True
        piano.FINGER_CONTINUITY = True
        piano.SOLVED_FREE_CARRY = True
        piano.WRIST_CARRY = True
    if args.profile == 'pedal':
        # Simultaneous held keys, including the thumb, have strict order. Free
        # curled fingers do not need their old world-space spread targets.
        piano.STRICT_HELD_ORDER = True
        piano.NATIVE_FREE_REST = True
        piano.SOLVED_CARRY_FIXED_WRIST = True
        piano.WRIST_MODEL = False
        piano.RIG_W = {**piano.RIG_W, 'free': .02}
    source = ROOT / 'examples/piano/knights_suite.mid'
    archive = ROOT / 'artifacts/realism/performance_source_v19'
    beats, downbeats = midi.beats(str(source), 1.)
    chart = feeling.Chart(str(source.with_suffix('.feeling.json')), downbeats)
    timing_receipt = {}
    notes, clock = feeling.perform(midi.read(str(source)), chart, 0, timing_receipt=timing_receipt)
    ledger = [[n.start, n.end, n.pitch, n.velocity, n.track] for n in notes]
    if ledger != json.loads((archive / 'notes.json').read_text()):
        raise ValueError('Performed note clock does not match the soundtrack')
    assets = ROOT / 'blockout/hand_model'
    pins = {str(path.relative_to(ROOT)): sha(path) for path in
            [source, source.with_suffix('.feeling.json'), archive / 'ks.wav']
            + [assets / name for name in ('mpfb_hands.blend', 'skeleton.json', 'skin_bind.npz', 'mpfb_hands.json')]
            + [ROOT / 'blockout/piano.py', ROOT / 'blockout/rig/hand.py', ROOT / 'blockout/rig/ik.py']}
    if args.key_plan is not None:
        pins[str(args.key_plan.resolve().relative_to(ROOT))] = sha(args.key_plan)
    save(output / 'PROTOCOL.json', dict(hand_model_id=HAND_MODEL_ID, hand_scale=.7284,
        fps=24, start=args.start, duration=args.duration, same_performed_notes_and_audio=True,
        continuous_solve=True, physical_warmup=True, source_holds_retained=args.profile!='pedal',
        source_sound_ledger_retained=True, physical_releases_are_hypotheses=args.profile=='pedal',
        input_sha256=pins, profile=args.profile, performance_accepted=False))
    save(output / 'notes.json', ledger)
    (output / 'BRIEF.md').write_text('''# New-model musical passage
## Goal
Expressive, physically credible piano playing on the actual shortened-finger hand.
## Assets / delivery
Original performed Knights Suite MIDI and exactly matching WAV; .7284 short-fingers-v1 skeleton and mesh.
## Layout
Both hands, keyboard and arm approach visible. Review low-oblique and overhead without scale distortion.
## Timeline
24 fps native continuous solve with two seconds physical warmup. No independent pose splices, old motion or note deletion.
## Review
Exported FK posture, native contact/reach/order, actual skin/instrument/self/interhand samples, moving visual review and full AV decode.
Failed score contact stays a failure. Proxy/posture-only passes never imply perfect playing.
''')
    tick = time.monotonic()
    key_plan = None
    if args.profile == 'pedal':
        from blockout.key_actions import BinaryPedalTimeline, propose_pedal_gates
        raw = json.loads((ROOT/'artifacts/realism/key_action_recovered_pedal.json').read_text())
        pedal = BinaryPedalTimeline([(r['performed_time'],r['raw']['value']) for r in raw['events']
            if r['performed_time'] is not None], *raw['domain'], raw['initial_value'])
        # Channel identity is checked against every original note-on, not guessed
        # from the track split or assigned hands.
        tracks, _, _ = midi._parse(source)
        channels = [(status&15) for track in tracks for _,status,data in track
                    if isinstance(status,int) and status&240==144 and data[1]>0]
        if len(channels)!=len(notes) or set(channels)!={0}:
            raise ValueError('Recovered pedal hypothesis requires verified source channel zero')
        key_plan = propose_pedal_gates(notes,timing_receipt,{i:0 for i in range(len(notes))},pedal)
        if args.key_plan is not None:
            key_plan = json.loads(args.key_plan.read_text())
            from blockout.key_actions import physical_notes
            physical_notes(notes, key_plan)  # source digest and capture evidence
        save(output/'KEY_PLAN.json', key_plan)
    score = piano.compile_score(notes, key_action_plan=key_plan, preserve_source_holds=True)
    conflicts = piano.held_contact_conflicts(score.hands)
    visible_conflicts = [r for r in conflicts if r['start']<args.start+args.duration and r['end']>args.start]
    save(output/'PLANNING.json', dict(all_conflicts=len(conflicts),visible_conflicts=visible_conflicts,
        visible_contact_intervals_feasible=not visible_conflicts,
        hand_search={s:h['fingering_search'] for s,h in score.hands.items()},
        source_ledger=score.action_ledger['summary'],performance_accepted=False))
    print('SHORT_HAND_PLANNING',json.dumps(dict(profile=args.profile,
        visible_conflicts=len(visible_conflicts),all_conflicts=len(conflicts))),flush=True)
    plan = piano.prepare_plan(compiled_score=score, fps=24, start=args.start, dur=args.duration,
        physical_warmup=True, beats=[float(clock(x)) for x in beats],
        downbeats=[float(clock(x)) for x in downbeats],
        schedule=[(float(clock(x)), h) for x, h in chart.heads],
        energy_fn=lambda t: float(np.clip(1.4*chart.at('strength', np.interp(t, clock.tp, clock.ts)), 0, 1)))
    save(output / 'PLAN.json', dict(settings=plan.settings, hand_counts={s:len(h['fing'])
        for s,h in plan.hands.items()}, visible_frames=int(round(args.duration*24))))
    print('SHORT_HAND_PLAYING_SOLVE_STARTED', args.start, args.duration, HAND_MODEL_ID, flush=True)
    animation = piano.solve_plan(plan)
    if any(sha(ROOT / path) != digest for path, digest in pins.items()):
        raise ValueError('Geometry, controller or source changed during solve; discard result')
    save(output / 'performance.anim.json', animation)
    posture = audit_playing_posture(animation)
    save(output / 'POSTURE.json', posture)
    qa = animation.get('qa', {})
    result = dict(status='measured_not_accepted', elapsed_seconds=time.monotonic()-tick,
        animation_sha256=sha(output / 'performance.anim.json'), hand_model_id=HAND_MODEL_ID,
        posture=posture, native_qa=qa, performance_accepted=False)
    save(output / 'RESULT.json', result)
    print('SHORT_HAND_NATIVE_RESULT', json.dumps(dict(seconds=result['elapsed_seconds'],
        posture_pass=posture['passed'], wrist_violations=posture['wrist_violations'],
        thumb_invalid=posture['nail_side_thumb_frames'],
        penetrating=qa.get('penetrating_over_1mm'), reach=qa.get('reach'), order=qa.get('order'))), flush=True)


if __name__ == '__main__':
    main()
