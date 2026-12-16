"""Re-solve, never post-rotate, the exact rejected four-second piano passage.

The operator rejects outward palm roll. Only the wrist-roll contract changes;
source notes, key tops, scale, yaw/pitch controls and source holds stay intact.
"""
import copy
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['HAND_SCALE'] = '.7284'
os.environ.pop('PIANO_OVR', None)

from blockout import midi, piano
from blockout.rig.playing_posture import audit_playing_posture
from lab.native_joint_path_trial import publish, sha

OUT = ROOT / 'artifacts/realism/palm_inward_repair_20261014_v2'
BASE = ROOT / 'artifacts/realism/thumb_pad_posture_review/candidate.anim.json'
SOURCE = ROOT / 'examples/piano/knights_suite.mid'


def main():
    OUT.mkdir(parents=True, exist_ok=False)
    baseline = json.loads(BASE.read_text())
    publish(OUT / 'PROTOCOL.json', dict(schema='palm-inward-repair/v1', status='reported',
        start=baseline['start'], seconds=4., fps=24, hand_scale=.7284,
        baseline_sha256=sha(BASE), midi_sha256=sha(SOURCE),
        code_sha256={p: sha(ROOT / p) for p in ('blockout/piano.py',
                     'blockout/rig/playing_posture.py', 'lab/palm_inward_repair.py')},
        change='Replace symmetric +/-8deg roll with -3..0deg outward-signed roll, before all IK passes.',
        preserve=['MIDI holds/owners/clock', 'normal-size skeleton and skin', 'key tops',
                  'yaw/pitch controls', 'full collision envelope', 'two-second physical warmup'],
        performance_accepted=False, publish_showcase=False))
    (OUT / 'BRIEF.md').write_text('''# No outward palm flip
## Goal
Repair the operator-rejected outward wrist roll, not invent an expressive roll gesture.
Level-to-small-inward hands. Reach notes by arm translation and finger articulation.
## Delivery/assets
Exact 280–284s MIDI passage; both .7284 hands; 96 visible frames at 24fps.
Baseline: thumb_pad_posture_review/candidate.anim.json, NOT giant archive poses.
Silent, matched front-oblique and overhead actual Blender comparisons.
## Layout
Same geometry, lens and camera for both versions; no pose scaling or mesh warping.
## Timeline
Two-second physical warmup followed by four uninterrupted source seconds.
No looping, time dilation, repaired-endpoint splice, or post-solve hand rotation.
## Implementation/review
Change signed planned roll before IK, then re-solve every digit and key contact.
Independent FK checks must reject outward roll on L and R at any yaw.
Review original saved window, maximal old outward roll, bass64/66, thumb onset,
and entry/exit frames. Actual-skin and source-duty failures remain exposed.
This is a roll repair diagnostic, NOT full-performance naturalness acceptance.
''')
    publish(OUT / 'BASELINE_POSTURE.json', audit_playing_posture(baseline))
    tic = time.monotonic()
    score = piano.compile_score(midi.read(str(SOURCE)), preserve_source_holds=True)
    plan = piano.prepare_plan(compiled_score=score, fps=24, start=280., dur=4., physical_warmup=True)
    # Compare serialized values to the saved JSON baseline: Python schedule
    # tuples otherwise differ from their identical JSON list representation.
    animation = json.loads(json.dumps(piano.solve_plan(plan)))
    path = OUT / 'candidate.anim.json'
    publish(path, animation)  # retain diagnostic output even if an invariant fails
    # An exact source comparison, rather than self-reported success from stale QA.
    fixed = ('start', 'speed', 'fps', 'hand_scale', 'keyboard', 'key_action_ledger',
             'scheduled_note_events', 'fingering', 'schedule', 'physical_key_plan')
    invariants = {k: animation.get(k) == baseline.get(k) for k in fixed}
    invariants['frame_times'] = [f['t'] for f in animation['frames']] == [f['t'] for f in baseline['frames']]
    invariants['assigned_keys'] = all(a['hands'][s]['assigned_keys'] == b['hands'][s]['assigned_keys']
        for a, b in zip(animation['frames'], baseline['frames']) for s in ('L', 'R'))
    publish(OUT / 'INVARIANTS.json', dict(status='reported', source_invariants=invariants,
        animation_sha256=sha(path), performance_accepted=False))
    if not all(invariants.values()):
        raise ValueError('Not a matched source/size/ownership comparison: ' + repr(invariants))
    posture = audit_playing_posture(animation)
    publish(OUT / 'POSTURE.json', posture)
    publish(OUT / 'RESULT.json', dict(schema='palm-inward-repair-result/v1', status='reported',
        elapsed_seconds=time.monotonic()-tic, source_invariants=invariants,
        baseline_posture=audit_playing_posture(baseline), candidate_posture=posture,
        baseline_native_qa=baseline.get('qa'), candidate_native_qa=animation.get('qa'),
        animation_sha256=sha(path), performance_accepted=False,
        scope='Signed-roll contract and native QA only. Both-hand actual mesh/source-duty and visual checks separate.'))
    print('PALM_INWARD_CANDIDATE', json.dumps({k:v for k,v in posture.items() if k!='failures'}), flush=True)


if __name__ == '__main__':
    main()
