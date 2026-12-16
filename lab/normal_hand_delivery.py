"""Normal-size-only piano delivery. Never recycle oversized archive video.

Preview replays already solved .7284 poses; full-suite mode solves the performed
score once with physical warmup. Audio is the original performed-score WAV,
not video inserts. Size approval does not imply contact/naturalness approval.
"""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SCALE = .7284
FULL_DURATION = 393.75
FPS = 24


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def save(path, data):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, indent=2) + '\n')
    os.replace(tmp, path)


def require_normal_animation(animation):
    """Native size and wrist/thumb-posture contract, not whole-playing acceptance."""
    from blockout.rig.skeleton import HAND_MODEL_ID
    if animation.get('hand_model_id') != HAND_MODEL_ID:
        raise ValueError('Retired/unidentified long-finger animation; a fresh solve is required')
    scale = animation.get('hand_scale')
    if isinstance(scale, bool) or scale is None or not math.isclose(float(scale), SCALE, abs_tol=1e-9, rel_tol=0):
        raise ValueError('Normal-size delivery requires native .7284 poses; regenerate oversized/untagged animation')
    fps = animation.get('fps', 0)
    if not math.isfinite(fps) or fps <= 0 or not animation.get('frames'):
        raise ValueError('A nonempty timed animation is required')
    if any(set(f.get('hands', {})) != {'L', 'R'} for f in animation['frames']):
        raise ValueError('Both normally sized hands are required in every frame')
    from blockout.rig.playing_posture import audit_playing_posture
    posture = audit_playing_posture(animation)
    if not posture['passed']:
        raise ValueError(f"Playing posture rejected: {posture['wrist_violations']} wrist violations, "
                         f"{posture['nail_side_thumb_frames']} nail-side thumb frames")
    return animation


def review_camera(animation):
    """Change view only. Same bones, roots, skin, keys, timing and scale."""
    require_normal_animation(animation)
    result = copy.deepcopy(animation)
    # A fixed overhead orthographic camera exposes the key/hand size ratio.
    # No proximity magnification and no hand-following zoom.
    keyboard = result['keyboard']
    xs = [float(k['x']) for k in keyboard]
    centre = (min(xs) + max(xs)) / 2
    for frame in result['frames']:
        frame['cam'] = dict(pos=[centre, -.02, 2.0], look=[centre, -.02, 0.],
                            up=[0, 1, 0], lens=65, hide_head=True, hide_body=True)
    result['review_camera'] = dict(fixed=True, projection='orthographic',
        geometry_unchanged=True, scope='Hand size review, not playing acceptance')
    return result


def environment():
    return {**os.environ, 'HAND_SCALE': str(SCALE), 'OPENBLAS_NUM_THREADS': '1',
            'OMP_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1', 'LP_NUM_THREADS': '2',
            'LIBGL_ALWAYS_SOFTWARE': '1', 'MESA_SHADER_CACHE_DISABLE': 'true'}


def render_delivery(animation_path, output, audio=None):
    animation = json.loads(Path(animation_path).read_text())
    camera = review_camera(animation)
    output.mkdir(parents=True, exist_ok=True)
    cam_path = output / 'camera.anim.json'
    save(cam_path, camera)
    renders = output / 'renders'
    keyboard_width = max(k['x'] for k in camera['keyboard']) - min(k['x'] for k in camera['keyboard']) + .16
    # ortho-size is horizontal extent at this landscape aspect ratio.
    cmd = ['/usr/bin/blender', '-b', '--factory-startup', '-t', '2', '--python-exit-code', '1',
           '-P', 'blockout/blender_piano.py', '--', str(cam_path), str(renders),
           '--res', '1280x480', '--view', 'edit', '--projection', 'ortho',
           '--ortho-size', str(keyboard_width), '--hide', 'body']
    with (output / 'render.log').open('w') as log:
        subprocess.run(cmd, cwd=ROOT, env=environment(), stdout=log, stderr=subprocess.STDOUT, check=True)
    duration = len(camera['frames']) / camera['fps']
    movie = output / 'NORMAL_HANDS.mp4'
    cmd = ['ffmpeg', '-v', 'error', '-nostdin', '-n', '-framerate', str(camera['fps']),
           '-i', str(renders / 'f_%05d.png')]
    if audio:
        cmd += ['-i', str(audio), '-map', '0:v:0', '-map', '1:a:0',
                '-af', 'apad', '-c:a', 'aac', '-b:a', '192k']
    else:
        cmd += ['-an']
    cmd += ['-t', str(duration), '-c:v', 'libx264', '-threads', '2', '-crf', '19',
            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(movie)]
    subprocess.run(cmd, check=True)
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-count_frames',
        '-show_streams', '-show_format', '-of', 'json', str(movie)]))
    video = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    assert int(video['nb_read_frames']) == len(camera['frames'])
    assert (video['width'], video['height']) == (1280, 480)
    assert abs(float(probe['format']['duration']) - duration) < .1
    decoded = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(movie), '-f', 'null', '-'], capture_output=True, text=True)
    if decoded.returncode or decoded.stderr:
        raise ValueError('Export decode failed: ' + decoded.stderr)
    receipt = dict(status='verified_size_delivery', hand_scale=SCALE,
        source_sha256=sha(animation_path), camera_sha256=sha(cam_path), video_sha256=sha(movie),
        frames=len(camera['frames']), duration_seconds=duration, ffprobe=probe,
        full_decode_errors=0, archive_video_frames=0, geometry_resized=False,
        audio_sha256=sha(audio) if audio else None, performance_accepted=False,
        scope='Normal-size native geometry; clipping/contact/naturalness remain separate unresolved work')
    from blockout.rig.playing_posture import audit_playing_posture
    receipt['playing_posture'] = audit_playing_posture(animation)
    save(output / 'RECEIPT.json', receipt)
    print('NORMAL_SIZE_VIDEO_VERIFIED', movie, flush=True)
    return movie


def publish_delivery(output):
    """Current showcase accepts only the hashed, native-size delivery above."""
    receipt = json.loads((output / 'RECEIPT.json').read_text())
    movie = output / 'NORMAL_HANDS.mp4'
    if (receipt['hand_scale'] != SCALE or receipt['archive_video_frames'] != 0
            or receipt['geometry_resized'] or receipt['full_decode_errors'] != 0
            or not receipt.get('playing_posture', {}).get('passed')
            or receipt['video_sha256'] != sha(movie)):
        raise ValueError('Only verified native-size video can be the current showcase')
    # A size/posture diagnostic must not become the current performance just
    # because it decoded. These are necessary rejection checks, not sufficient
    # proof of actual-skin clearance or naturalness.
    animation_path = output / 'camera.anim.json'
    if sha(animation_path) != receipt['camera_sha256']:
        raise ValueError('Reviewed source animation changed before publication')
    animation = json.loads(animation_path.read_text())
    require_normal_animation(animation)
    qa = animation.get('qa', {})
    if (qa.get('penetrating_over_1mm') != 0
            or qa.get('reach', {}).get('miss_over_3mm') != 0
            or qa.get('order', {}).get('crossed_pairs') != 0
            or qa.get('order', {}).get('over_splayed') != 0):
        raise ValueError('Playing still rejected: missing/failed clipping, key-reach or finger-order QA')
    # Numerical pads/native QA cannot certify a different rendered surface.
    # Diagnostic candidates explicitly opt OUT of acceptance; decoding and a
    # level wrist must never override that verdict.
    if not receipt.get('performance_accepted') or not animation.get('performance_accepted'):
        raise ValueError('Playing still rejected: actual-skin/contact and natural-motion acceptance is absent')
    web = ROOT.parent / 'results/band_site/web'
    manifest = web / 'manifest.json'
    history = web / 'manifest_history'
    history.mkdir(exist_ok=True)
    shutil.copy2(manifest, history / ('before_normal_hands_' + sha(manifest)[:16] + '.json'))
    suffix = 'suite' if receipt['duration_seconds'] > 390 else 'preview'
    name = 'rig_normal_hands_' + suffix
    shutil.copy2(movie, web / 'media' / (name + '.mp4'))
    shutil.copy2(output / 'RECEIPT.json', web / 'media' / (name + '_receipt.json'))
    data = json.loads(manifest.read_text())
    section = next(s for s in data['sections'] if s['id'] == 'rig-realism')
    section['title'] = 'Normal-size piano hands'
    section['intro'] = ('Native hand anatomy: 17.7 cm wrist-to-middle-fingertip chain, against unchanged '
        '23.5 mm white keys. No oversized archive inserts and no post-solve resizing. '
        'Hand size corrected; contact and natural movement are not yet accepted.')
    section['items'] = [dict(kind='video', wide=True, src='media/' + name + '.mp4',
        title='Normal-size hands — ' + ('full suite' if suffix == 'suite' else '4-second size preview, silent'),
        note=('Fixed overhead view. Both hands use the same .7284 skeleton and skin scale. '
              + ('Full continuous solve with matching performed-score audio. ' if suffix == 'suite'
                 else 'Short posture/size review only; this is not the complete performance. ')
              + 'Clipping/contact/naturalness remain unresolved. '
              + '<a href="media/' + name + '_receipt.json">Size and video receipt</a>.'))]
    data['updated'] = 'Normal-size native hands; oversized archive removed from current piano showcase'
    data['status'] = [s for s in data.get('status', [])
                      if not any(x in s.lower() for x in ('local-gain', 'same-skin', 'rig update', 'new chopin hand research'))]
    data['status'].insert(0, 'Piano hand size corrected in the current preview. '
        + ('Full normal-size suite now rendered; movement acceptance still pending.' if suffix == 'suite'
           else 'Short size/posture review only; full-suite and natural-playing acceptance remain pending.'))
    save(manifest, data)
    subprocess.run([sys.executable, str(ROOT.parent / 'mv_tools/band_site.py'), str(web)], check=True)
    print('NORMAL_SIZE_CURRENT_SHOWCASE_UPDATED', flush=True)


def solve_full_suite(output):
    # Set before importing the controller: it caches scale-dependent anatomy.
    os.environ.update(environment())
    os.environ.pop('PIANO_OVR', None)
    sys.path.insert(0, str(ROOT))
    import numpy as np
    from blockout import feeling, midi, piano
    from blockout.rig.skeleton import Skeleton
    source = ROOT / 'examples/piano/knights_suite.mid'
    chart_path = source.with_suffix('.feeling.json')
    archive = ROOT / 'artifacts/realism/performance_source_v19'
    beats, downbeats = midi.beats(str(source), 1.)
    chart = feeling.Chart(str(chart_path), downbeats)
    notes, clock = feeling.perform(midi.read(str(source)), chart, 0)
    ledger = [[n.start, n.end, n.pitch, n.velocity, n.track] for n in notes]
    # Preserve the exact performed timing of the soundtrack, not raw MIDI time.
    original_ledger = json.loads((archive / 'notes.json').read_text())
    if ledger != original_ledger:
        raise ValueError('Performed note ledger differs from soundtrack; do not mux mismatched audio')
    dimensions = {}
    for side in 'LR':
        sk = Skeleton(side)
        length = np.linalg.norm(sk.h0['finger3-1'] - sk.h0['wrist']) + sum(sk.L[f'finger3-{i}'] for i in (1, 2, 3))
        assert sk.scale == SCALE and .16 < length < .20
        dimensions[side] = dict(wrist_middle_chain_mm=1000 * length, scale=sk.scale)
    save(output / 'PROTOCOL.json', dict(hand_scale=SCALE, fps=FPS, duration_seconds=FULL_DURATION,
        dimensions=dimensions, midi_sha256=sha(source), feeling_sha256=sha(chart_path),
        source_audio_sha256=sha(archive / 'ks.wav'), source_notes_sha256=sha(archive / 'notes.json'),
        same_performed_note_ledger=True, physical_warmup=True, continuous_solve=True,
        archive_video_frames=0, performance_accepted=False))
    save(output / 'notes.json', ledger)
    started = time.monotonic()
    print('NORMAL_SIZE_FULL_SUITE_SOLVE_STARTED; one continuous history, 9450 visible frames', flush=True)
    score = piano.compile_score(notes, preserve_source_holds=True)
    plan = piano.prepare_plan(compiled_score=score, fps=FPS, start=0., dur=FULL_DURATION,
        physical_warmup=True, beats=[float(clock(x)) for x in beats],
        downbeats=[float(clock(x)) for x in downbeats],
        schedule=[(float(clock(x)), h) for x, h in chart.heads],
        energy_fn=lambda t: float(np.clip(1.4 * chart.at('strength', np.interp(t, clock.tp, clock.ts)), 0, 1)))
    animation = piano.solve_plan(plan)
    path = output / 'suite.anim.json'
    save(path, animation)
    from blockout.rig.playing_posture import audit_playing_posture
    save(output / 'POSTURE.json', audit_playing_posture(animation))
    require_normal_animation(animation)
    save(output / 'SOLVE.json', dict(status='generated', elapsed_seconds=time.monotonic() - started,
        frames=len(animation['frames']), hand_scale=SCALE, animation_sha256=sha(path),
        native_qa=animation.get('qa'), performance_accepted=False))
    print('NORMAL_SIZE_FULL_SUITE_SOLVED', flush=True)
    return render_delivery(path, output, archive / 'ks.wav')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--preview-source', type=Path)
    group.add_argument('--full-suite', action='store_true')
    parser.add_argument('--publish', action='store_true', help='Update the local current showcase only after delivery verification')
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=False)
    (output / 'BRIEF.md').write_text('''# Normal hands, not a camera trick
## Goal
Replace oversized archive hands with native .7284 anatomy against unchanged 23.5 mm keys.
## Delivery / assets
1280x480 H.264, native frame clock. Full suite uses the performed-score WAV and matching note ledger.
Preview is silent: size review, not an audio-sync claim.
## Layout
Fixed overhead orthographic camera, full keyboard, both hands. No captions covering fingers.
Vertical crop excludes the separate unfinished elbow/forearm mesh seam; hand/key size stays unchanged.
## Timeline
No research prologue, no giant-hand archive inserts, no pose-rescaling or stitched solver windows.
## Implementation / review
Skeleton and skinned geometry use the same .7284 size. Size/AV checks are not contact or naturalness approval.
Repair: oversized archive mixed into latest reviews; replace the delivery source, preserve keyboard and timing.
''')
    if args.full_suite:
        solve_full_suite(output)
    else:
        render_delivery(args.preview_source.resolve(), output)
    if args.publish:
        publish_delivery(output)


if __name__ == '__main__':
    main()
