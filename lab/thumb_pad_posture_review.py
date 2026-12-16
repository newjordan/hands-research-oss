"""Re-solve the exact rejected four-second passage, not a rescaled pose replay."""
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['HAND_SCALE'] = '.7284'
os.environ.pop('PIANO_OVR', None)

from blockout import midi, piano
from blockout.rig.playing_posture import audit_playing_posture
from lab.normal_hand_delivery import render_delivery, save, sha


def main():
    output = ROOT / 'artifacts/realism/thumb_pad_posture_review'
    output.mkdir(parents=True, exist_ok=False)
    baseline = ROOT / 'artifacts/realism/chopin_calibrated_excerpt_20261013/excerpt.anim.json'
    source = ROOT / 'examples/piano/knights_suite.mid'
    before = audit_playing_posture(json.loads(baseline.read_text()))
    save(output / 'BASELINE_POSTURE.json', before)
    save(output / 'PROTOCOL.json', dict(start=280., duration=4., fps=24, hand_scale=.7284,
        source_sha256=sha(source), baseline_sha256=sha(baseline),
        same_source_window=True, same_keyboard=True, same_hand_size=True,
        original_note_holds=True, physical_warmup=True, audio=None,
        changes=['bounded planned wrist, no optimized wrist roll',
                 'thumb fleshy-half effector, full collision envelope unchanged',
                 'active thumb pad direction objective and actuation rejection'],
        code_sha256={p: sha(ROOT / p) for p in ('blockout/piano.py', 'blockout/rig/ik.py',
                     'blockout/rig/hand.py', 'blockout/rig/playing_posture.py')},
        full_suite_paused=True, performance_accepted=False))
    (output / 'BRIEF.md').write_text('''# Reject wrist-roll / thumbnail playing
## Goal
Normal-size hands, modest wrist attitude, fleshy thumb side on keys; no nail-down reach workaround.
## Assets / delivery
Same source MIDI 280–284 seconds as rejected preview, both native .7284 hands, 24 fps, silent review.
## Layout
Unchanged keyboard and normal-size overhead framing; no pose resizing or archive inserts.
## Timeline
Two seconds physical warmup then four seconds visible. No interpolation of repaired endpoints.
## Review
Independent FK posture check, native QA and actual Blender frames. Failed contact stays a miss.
Wrist/thumb-direction success is not collision/score/naturalness approval; full suite stays paused.
''')
    print('REJECTED_BASELINE', json.dumps({k: v for k, v in before.items() if k != 'failures'}), flush=True)
    start = time.monotonic()
    score = piano.compile_score(midi.read(str(source)), preserve_source_holds=True)
    plan = piano.prepare_plan(compiled_score=score, fps=24, start=280., dur=4., physical_warmup=True)
    animation = piano.solve_plan(plan)
    path = output / 'candidate.anim.json'
    save(path, animation)
    after = audit_playing_posture(animation)
    save(output / 'POSTURE.json', after)
    save(output / 'RESULT.json', dict(elapsed_seconds=time.monotonic() - start,
        baseline=before, candidate=after, native_qa=animation.get('qa'),
        animation_sha256=sha(path), performance_accepted=False, full_suite_paused=True))
    print('CANDIDATE_POSTURE', json.dumps({k: v for k, v in after.items() if k != 'failures'}), flush=True)
    # The ordinary delivery gate rejects wrist/nail failures. Do not publish or
    # start the whole suite without visual and motion review of this passage.
    render_delivery(path, output)


if __name__ == '__main__':
    main()
