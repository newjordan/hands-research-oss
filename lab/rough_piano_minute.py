"""Fresh 60-second native short-hand rough render; never performance acceptance.

One continuous draft solve uses the original performed soundtrack's clock.
No old render, static diagnostic, loop, time stretch or local repair splice.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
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
from blockout.rig.skeleton import HAND_MODEL_ID
from blockout.rig.pose_io import require_current_hand_model
from blockout.rig.playing_posture import audit_playing_posture
from lab.normal_hand_delivery import environment, save, sha


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--start', type=float, default=260.)
    args = p.parse_args()
    if not np.isfinite(args.start) or args.start < 0 or args.start + 60 > 393.75:
        p.error('The minute must fit inside the original performed soundtrack')
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = ROOT / 'examples/piano/knights_suite.mid'
    archive = ROOT / 'artifacts/realism/performance_source_v19'
    pins = {str(f.relative_to(ROOT)): sha(f) for f in
            (source, source.with_suffix('.feeling.json'), archive / 'notes.json', archive / 'ks.wav',
             Path(__file__), ROOT / 'blockout/piano.py', ROOT / 'blockout/blender_piano.py',
             ROOT / 'blockout/rig/hand.py', ROOT / 'blockout/rig/ik.py',
             ROOT / 'blockout/hand_model/skeleton.json', ROOT / 'blockout/hand_model/mpfb_hands.blend',
             ROOT / 'blockout/hand_model/skin_bind.npz')}
    (out / 'BRIEF.md').write_text('''# Fresh one-minute piano rough
## Goal
A new one-minute review render of the current short-finger piano rig. Not perfect-play acceptance.
## Delivery / assets
60 seconds, H.264 1280x720 at 24 fps, matching original performed piano audio. Native .7284 short-fingers-v1 hands, unchanged keyboard, newly solved motion. No archive frames.
## Layout
Fixed elevated overhead perspective view, both hands and keyboard, small rough-preview label clear of playing fingers.
## Timeline
One continuous 24 fps solve with physical warmup; original source seconds 260–320 by default. No repeated snippets, slow motion, boundary holds or pose splices. The subsecond local transport trial is not stretched into this minute.
## Implementation / review
Draft solver budget: 4 whole-hand iterations, 6 finger iterations, zero ragdoll ease passes. Preserve collision weights, anatomical limits, clock and score. Source note holds retained. Fingertip/key, crossing, clipping and naturalness failures remain explicitly unaccepted. Inspect sampled renders, export fps/frame count/duration, audio and full decode. No production promotion or public publishing.
''')
    beats, downbeats = midi.beats(str(source), 1.)
    chart = feeling.Chart(str(source.with_suffix('.feeling.json')), downbeats)
    notes, clock = feeling.perform(midi.read(str(source)), chart, 0)
    ledger = [[n.start, n.end, n.pitch, n.velocity, n.track] for n in notes]
    if ledger != json.loads((archive / 'notes.json').read_text()):
        raise ValueError('Performed clock does not match source audio')
    save(out / 'notes.json', ledger)
    # Draft quality is explicit; do not pretend decreased solve effort fixes
    # the outstanding skin/contact/naturalness acceptance problem.
    piano.RIG_W = {**piano.RIG_W, 'iters': 4}
    piano.FINGER_ITERS = 6
    piano.EASE_ITERS = 0
    piano.FREE_CONTROL = True
    piano.FINGER_CONTINUITY = True
    piano.SOLVED_FREE_CARRY = True
    piano.WRIST_CARRY = True
    save(out / 'PROTOCOL.json', dict(status='started', input_sha256=pins,
         source_start_seconds=args.start, duration_seconds=60, fps=24,
         hand_model_id=HAND_MODEL_ID, hand_scale=.7284, whole_hand_iterations=4,
         finger_iterations=6, ease_passes=0, continuous_solve=True,
         original_performed_notes=True, original_source_holds_retained=True,
         physical_warmup=True, archive_video_frames=0, performance_accepted=False))
    print('FRESH_MINUTE_SOLVE_STARTED', args.start, '60s, 1440 visible frames', flush=True)
    tick = time.monotonic()
    score = piano.compile_score(notes, preserve_source_holds=True)
    plan = piano.prepare_plan(compiled_score=score, fps=24, start=args.start, dur=60.,
         physical_warmup=True, beats=[float(clock(x)) for x in beats],
         downbeats=[float(clock(x)) for x in downbeats],
         schedule=[(float(clock(x)), h) for x, h in chart.heads],
         energy_fn=lambda t: float(np.clip(1.4*chart.at('strength', np.interp(t, clock.tp, clock.ts)), 0, 1)))
    animation = piano.solve_plan(plan)
    require_current_hand_model(animation)
    if len(animation['frames']) != 1440 or animation['fps'] != 24:
        raise ValueError('Exactly 1440 native frames required')
    times = np.array([f['t'] for f in animation['frames']])
    if not np.allclose(times, np.arange(1440)/24., rtol=0, atol=1e-9):
        raise ValueError('Source clock mismatch')
    if animation['hand_scale'] != .7284:
        raise ValueError('No resized hands allowed')
    save(out / 'performance.anim.json', animation)
    posture = audit_playing_posture(animation)
    save(out / 'SOLVE.json', dict(status='measured_not_accepted',
         seconds=time.monotonic()-tick, native_qa=animation.get('qa'), posture=posture,
         animation_sha256=sha(out / 'performance.anim.json'), performance_accepted=False))
    print('FRESH_MINUTE_SOLVED', time.monotonic()-tick, flush=True)
    # Rendering camera only; failed poses remain failed diagnostic poses.
    xs = [k['x'] for k in animation['keyboard']]
    centre = (min(xs)+max(xs))/2
    for f in animation['frames']:
        f['cam'] = dict(pos=[centre, -.36, 1.8], look=[centre, .06, 0.],
                        up=[0, 1, 0], lens=42, hide_head=True, hide_body=True)
    animation.update(diagnostic_only=True, performance_accepted=False)
    save(out / 'camera.anim.json', animation)
    renders = out / 'frames'
    cmd = ['/usr/bin/blender', '-b', '--factory-startup', '-t', '2', '--python-exit-code', '1',
           '-P', 'blockout/blender_piano.py', '--', str(out / 'camera.anim.json'), str(renders),
           '--res', '1280x720', '--view', 'edit', '--hands', 'mpfb', '--hide', 'body']
    with (out / 'render.log').open('w') as log:
        subprocess.run(cmd, cwd=ROOT, env=environment(), stdout=log, stderr=subprocess.STDOUT, check=True)
    actual = sorted(renders.glob('f_*.png'))
    if [f.name for f in actual] != [f'f_{i:05d}.png' for i in range(1440)]:
        raise ValueError('Missing, extra or duplicated render frame')
    print('FRESH_MINUTE_1440_BLENDER_FRAMES_RENDERED', flush=True)
    movie = out / 'PIANO_ROUGH_60S.mp4'
    vf = ("drawbox=x=12:y=12:w=390:h=30:color=black@0.65:t=fill,"
          "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
          "text='PIANO ROUGH | playing defects unresolved':x=20:y=19:fontsize=15:fontcolor=white")
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-n', '-framerate', '24',
         '-i', str(renders / 'f_%05d.png'), '-ss', str(args.start), '-i', str(archive / 'ks.wav'),
         '-map', '0:v:0', '-map', '1:a:0', '-vf', vf, '-t', '60',
         '-c:v', 'libx264', '-threads', '2', '-preset', 'veryfast', '-crf', '20',
         '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
         '-movflags', '+faststart', str(movie)], check=True)
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-count_frames',
         '-show_streams', '-show_format', '-of', 'json', str(movie)]))
    video = next(s for s in probe['streams'] if s['codec_type']=='video')
    audio = next(s for s in probe['streams'] if s['codec_type']=='audio')
    if (video['codec_name'],video['width'],video['height'],video['avg_frame_rate'],int(video['nb_read_frames'])) != ('h264',1280,720,'24/1',1440):
        raise ValueError('Export format/frame count mismatch')
    if abs(float(probe['format']['duration'])-60.) > .05 or abs(float(audio['duration'])-60.) > .05:
        raise ValueError('Movie/audio duration mismatch')
    decoded = subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],capture_output=True,text=True)
    if decoded.returncode or decoded.stderr:
        raise ValueError('Full decode failed: '+decoded.stderr)
    for name, digest in pins.items():
        if sha(ROOT / name) != digest:
            raise ValueError('Changed source during render: '+name)
    save(out / 'RECEIPT.json', dict(status='rough_render_export_verified', input_sha256=pins,
         camera_sha256=sha(out / 'camera.anim.json'), video_sha256=sha(movie),
         fps=24, frames=1440, duration_seconds=60, ffprobe=probe, full_decode_errors=0,
         native_hand_scale=.7284, hand_model_id=HAND_MODEL_ID, source_audio_start=args.start,
         audio_from_original_performed_score=True, archive_video_frames=0, loops=0,
         playback_speed=1, local_transport_extended=False, naturalness_validated=False,
         continuous_clearance_validated=False, performance_accepted=False, rig_promoted=False))
    print('FRESH_PIANO_ROUGH_60S_EXPORT_PASS', movie, flush=True)


if __name__ == '__main__':
    main()
