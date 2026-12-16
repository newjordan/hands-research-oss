"""Update the existing whole-suite rough cut and an openable Blender review timeline.

This assembles saved Blender renders, not a new physical solve. Rejected trials
remain labelled; a one-pose repair is shown as a still, never invented motion.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/realism'
REPORT = ROOT / 'lab/realism_results/full_suite_progress_20261011.json'
FPS = 12
RESOLUTION = (768, 432)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_previous(path):
    """Keep the previous result once, under its actual content identity."""
    if path.exists():
        saved = ART / 'full_suite_progress_history' / (path.stem + '_' + sha(path)[:16] + path.suffix)
        saved.parent.mkdir(exist_ok=True)
        if not saved.exists():
            shutil.copy2(path, saved)
        return str(saved)
    return None


def blender_timeline(spec_path, destination):
    """Executed by Blender's own Python; external media paths are relative."""
    import bpy
    spec = json.loads(Path(spec_path).read_text())
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x, scene.render.resolution_y = spec['resolution']
    scene.render.resolution_percentage = 100
    scene.render.fps = spec['fps']
    scene.render.fps_base = 1.0
    scene.render.use_sequencer = True
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'
    scene.frame_start, scene.frame_end = 1, spec['frames']
    editor = scene.sequence_editor_create()
    for strip in list(editor.sequences):
        editor.sequences.remove(strip)

    def picture(name, path, channel, start, length, still=False):
        if still:
            strip = editor.sequences.new_image(name, str(path), channel, start)
        else:
            strip = editor.sequences.new_movie(name, str(path), channel, start)
        strip.frame_final_duration = length
        element = strip.elements[0]
        factor = min(spec['resolution'][0] / element.orig_width,
                     spec['resolution'][1] / element.orig_height)
        strip.transform.scale_x = strip.transform.scale_y = factor
        strip.blend_type = 'REPLACE'
        strip['evidence_scope'] = 'Saved diagnostic; not physical performance acceptance'
        return strip

    picture('Archive performance — earlier controller', spec['archive'], 1, 1, spec['frames'])
    sound = editor.sequences.new_sound('Original unchanged suite soundtrack', spec['audio'], 2, 1)
    sound.frame_final_duration = spec['frames']
    for index, item in enumerate(spec['inserts']):
        frame = item['first_frame'] + 1
        picture(item['name'], item['path'], item['channel'], frame,
                item['frames'], item['kind'] == 'still')
        banner = editor.sequences.new_image(item['title'], item['banner'],
                                            item['channel'] + 5, frame)
        banner.frame_final_duration = item['frames']
        banner.blend_type = 'ALPHA_OVER'
        banner['performed_start_seconds'] = item['source_time']
        banner['static_diagnostic'] = item['kind'] == 'still'
    scene['review_scope'] = spec['scope']
    scene['full_performance_accepted'] = False
    scene['original_audio_sha256'] = spec['audio_sha256']
    scene.timeline_markers.clear()
    for item in spec['inserts']:
        scene.timeline_markers.new(item['name'], frame=item['first_frame'] + 1)
    scene.frame_set(1)
    for screen in bpy.data.screens:
        if screen.areas:
            area = max(screen.areas, key=lambda a: a.width * a.height)
            area.type = 'SEQUENCE_EDITOR'
            # Background Blender can retain the old active space until reopen.
            for space in area.spaces:
                if space.type == 'SEQUENCE_EDITOR':
                    space.view_type = 'SEQUENCER_PREVIEW'
    destination = Path(destination).resolve()
    bpy.ops.wm.save_as_mainfile(filepath=str(destination))
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(destination))
    print('BLENDER_TIMELINE_SAVED', destination)


def verify_blender(path, spec):
    frames = [round(248 * FPS) + 1, spec['inserts'][-2]['first_frame'] + 1,
              spec['inserts'][-1]['first_frame'] + 13]
    frames += [i['first_frame'] + 13 for i in spec['inserts'] if i['key'] == 'finger_formation']
    evidence = ART / 'full_suite_progress_blender_checks'
    evidence.mkdir(exist_ok=True)
    code = (
        'import bpy,os; s=bpy.context.scene; '
        f'assert (s.render.resolution_x,s.render.resolution_y,s.render.fps,s.frame_end)==({RESOLUTION[0]},{RESOLUTION[1]},{FPS},{spec["frames"]}); '
        'assert s.render.use_sequencer and not s["full_performance_accepted"]; '
        f'assert len(s.sequence_editor.sequences_all)=={2 + 2 * len(spec["inserts"])}; '
        'assert all(os.path.exists(bpy.path.abspath(x.filepath if x.type == "MOVIE" else x.sound.filepath)) for x in s.sequence_editor.sequences_all if x.type in ("MOVIE","SOUND")); '
        f'frames={frames!r}; out={str(evidence)!r}; '
        '\nfor f in frames:\n'
        ' s.frame_set(f); s.render.filepath=os.path.join(out,"frame_%05d.png"%f); bpy.ops.render.render(write_still=True)\n'
        'print("BLENDER_REOPEN_AND_PREVIEW_PASS")'
    )
    subprocess.run(['/usr/bin/blender', '-b', str(path), '-t', '2', '--python-exit-code', '1', '--python-expr', code],
                   check=True, env=render_environment())
    from PIL import Image
    for frame in frames:
        with Image.open(evidence / f'frame_{frame:05d}.png') as image:
            image.verify()
    return {'reopened': True, 'preview_frames': frames,
            'preview_directory': str(evidence), 'external_media_paths': 'relative'}


def render_environment():
    return {**os.environ, 'LP_NUM_THREADS': '2', 'LIBGL_ALWAYS_SOFTWARE': '1',
            'MESA_SHADER_CACHE_DISABLE': 'true', 'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1'}


def make_banner(item, directory):
    from PIL import Image, ImageDraw, ImageFont
    width, height = RESOLUTION
    image = Image.new('RGBA', RESOLUTION, (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
    draw.rectangle((0, 0, width, 30), fill=(0, 0, 0, 255))
    draw.rectangle((0, height - 30, width, height), fill=(0, 0, 0, 255))
    draw.text((8, 5), item['title'], fill='white', font=font)
    draw.text((8, height - 25), item['warning'], fill='#ffdd85', font=font)
    if item['key'] == 'finger_formation':
        # The three-panel source becomes only 144 px tall in this review cut.
        # Replace tiny embedded labels with readable, inset review headings.
        y = (height - width * 288 // 1536) // 2
        panel_font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
        draw.rectangle((0, y, width, y + 23), fill=(0, 0, 0, 255))
        for index, label in enumerate(['Current reset', 'Carry formation (trial)', 'Compact (REJECTED)']):
            x = index * width / 3 + (width / 3 - draw.textlength(label, font=panel_font)) / 2
            draw.text((x, y + 3), label, fill='white', font=panel_font)
    output = directory / (item['key'] + '_label.png')
    image.save(output)
    item['banner'] = str(output)


def main():
    archive_path = ROOT / 'lab/realism_results/full_suite_preview_20261011.json'
    order_path = ROOT / 'lab/realism_results/hand_order_20261011.json'
    initialization_path = ROOT / 'lab/realism_results/skin_initialization_20261012.json'
    archive = json.loads(archive_path.read_text())
    order = json.loads(order_path.read_text())
    initialization = json.loads(initialization_path.read_text())
    source = ART / 'full_suite_archive_preview.mp4'
    audio = ART / 'performance_source_v19/ks.wav'
    assert archive['status'] == 'verified' and sha(source) == archive['video_sha256']
    assert order['minute']['metrics']['order']['passed']
    assert initialization['second_phase']['complete_seeded']['independently_verified_local_right_hand']
    duration = archive['original_audio_duration_seconds']
    total_frames = math.ceil(duration * FPS)
    definitions = [
        ('ordered', 'Ordered wrist minute', ART / 'hand_order_minute.mp4', 239.9, 60., 'movie', 3,
         'Wrist-order minute | sampled root order only', 'Skin, musical support and seven solver joins remain unfinished'),
        ('composure', 'Curled fingers and wrist carry trial', ART / 'composure_comparison.mp4', 247., 6., 'movie', 4,
         'Composure comparison | saved trials, not adopted', 'Gathered fingers improve locally; missed attacks and skin failures remain'),
        ('orientation', 'Four wrist-orientation trials', ART / 'orientation_comparison.mp4', 282.9, 4., 'movie', 4,
         'Wrist orientation comparison | all trials unaccepted', 'Smoother rotation does not establish feasible skin or correct holds'),
        ('skin_static', 'STATIC 316.9s — local right-hand repair',
         ART / 'skin_diagonal_coverage/complete_seeded/render/f_00000.png', 316.9, 2., 'still', 4,
         'STATIC 316.9s | staged RIGHT-hand repair, not motion',
         'Right local gate passes; LEFT hand fails. This still is held for review.'),
        ('physical_keys', 'Three physical key-hold trials', ART / 'physical_key_comparison.mp4', 318.9, 4., 'movie', 4,
         'Key holds | Current / Conservative / Conditional trials',
         'Original audio unchanged. Skin/music fail; conditional releases unvalidated'),
    ]
    formation_path = ROOT / 'lab/realism_results/finger_formation_20261012.json'
    formation = json.loads(formation_path.read_text()) if formation_path.exists() else None
    if formation is not None:
        assert formation['status'] == 'complete' and formation['render']['status'] == 'verified'
        assert sha(Path(formation['render']['video'])) == formation['render']['video_sha256']
        definitions.insert(0, ('finger_formation', 'Debussy carried-finger formation comparison',
            Path(formation['render']['video']), 48.9, 3.5, 'movie', 4,
            'Debussy 48.9s | Reset / Carry / Compact REJECTED',
            'Carry retains 9/9 attacks. Compact loses one; actual skin still fails.'))
    inserts = []
    labels = ART / 'full_suite_progress_labels'
    labels.mkdir(exist_ok=True)
    for key, name, path, time, length, kind, channel, title, warning in definitions:
        first = math.ceil(time * FPS - 1e-9)
        item = dict(key=key, name=name, path=str(path), source_time=time,
                    first_frame=first, frames=round(length * FPS), kind=kind,
                    channel=channel, title=title, warning=warning,
                    source_sha256=sha(path), frame_grid_start=first / FPS)
        make_banner(item, labels)
        inserts.append(item)
    # Match rendered assets to their existing frozen evidence, not mere filenames.
    checks = [(ART / 'hand_order_minute.mp4', order['render']['video_sha256'])]
    for stem in ['composure', 'orientation', 'physical_keys']:
        report = json.loads((ROOT / f'lab/realism_results/{stem}_20261011.json').read_text())
        video = ART / {'composure': 'composure_comparison.mp4', 'orientation': 'orientation_comparison.mp4',
                       'physical_keys': 'physical_key_comparison.mp4'}[stem]
        render = report['render']
        expected = render.get('video_sha256')
        if expected:
            checks.append((video, expected))
    assert all(sha(p) == expected for p, expected in checks)
    inputs = [source, audio, archive_path, order_path, initialization_path, Path(__file__)]
    inputs += [Path(i['path']) for i in inserts]
    inputs += [ROOT / f'lab/realism_results/{n}_20261011.json' for n in ['composure', 'orientation', 'physical_keys']]
    if formation is not None:
        inputs.append(formation_path)
    fingerprints = {str(p): sha(p) for p in inputs}
    video = ART / 'full_suite_progress_preview.mp4'
    blend = ART / 'full_suite_progress_preview.blend'
    previous = {p.name: save_previous(p) for p in [video, REPORT, blend]}
    spec = dict(schema='whole-suite-blender-review/v1', fps=FPS, frames=total_frames,
                resolution=list(RESOLUTION), duration_seconds=total_frames / FPS,
                archive=str(source), audio=str(audio), audio_sha256=sha(audio), inserts=inserts,
                scope='Saved Blender-render review edit; not an accepted continuous physical solve.')
    spec_path = ART / 'full_suite_progress_timeline.json'
    spec_path.write_text(json.dumps(spec, indent=2) + '\n')
    command = ['ffmpeg', '-y', '-v', 'warning', '-i', str(source), '-i', str(audio)]
    for item in inserts:
        if item['kind'] == 'still':
            command += ['-loop', '1', '-framerate', str(FPS)]
        command += ['-i', item['path']]
    for item in inserts:
        command += ['-loop', '1', '-framerate', str(FPS), '-i', item['banner']]
    width, height = RESOLUTION
    filters = [f'[0:v]fps={FPS},scale={width}:{height},setsar=1,format=yuv420p[base0]']
    for index, item in enumerate(inserts):
        start = item['frame_grid_start']
        end = start + item['frames'] / FPS
        input_id = index + 2
        banner_id = len(inserts) + 2 + index
        filters += [f'[{input_id}:v]fps={FPS},trim=end_frame={item["frames"]},'
                    f'scale={width}:{height}:force_original_aspect_ratio=decrease,'
                    f'pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,format=yuv420p[clip{index}]',
                    f'[{banner_id}:v]format=rgba[banner{index}]',
                    f'[clip{index}][banner{index}]overlay=shortest=1,'
                    f'setpts=PTS-STARTPTS+{start}/TB[labelled{index}]',
                    f"[base{index}][labelled{index}]overlay=eof_action=pass:repeatlast=0:"
                    f"enable='gte(t,{start})*lt(t,{end})'[base{index+1}]"]
    command += ['-filter_complex_threads', '2', '-filter_complex', ';'.join(filters),
                '-map', f'[base{len(inserts)}]', '-map', '1:a', '-frames:v', str(total_frames),
                '-t', str(total_frames / FPS), '-c:v', 'libx264', '-preset', 'fast', '-crf', '24',
                '-threads', '4', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '96k',
                '-movflags', '+faststart', str(video)]
    subprocess.run(command, check=True)
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-count_frames', '-show_streams',
                                               '-show_format', '-of', 'json', str(video)]))
    stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    assert (stream['width'], stream['height'], int(stream['nb_read_frames'])) == (*RESOLUTION, total_frames)
    assert stream['avg_frame_rate'] == f'{FPS}/1'
    assert abs(float(stream['duration']) - duration) <= 1. / FPS + .001
    assert any(s['codec_type'] == 'audio' for s in probe['streams'])
    decode = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(video), '-f', 'null', '-'],
                            capture_output=True, text=True)
    assert decode.returncode == 0 and not decode.stderr
    subprocess.run(['/usr/bin/blender', '-b', '--factory-startup', '-t', '2', '--python-exit-code', '1', '-P', str(Path(__file__)),
                    '--', '--blender-timeline', str(spec_path), str(blend)],
                   check=True, env=render_environment())
    blender_check = verify_blender(blend, spec)
    assert all(sha(p) == expected for p, expected in fingerprints.items())
    report = dict(archive, schema='whole-suite-progress-preview/v2', status='verified',
                  video=str(video), video_sha256=sha(video), ffprobe=probe,
                  resolution=list(RESOLUTION), fps=FPS, duration_seconds=total_frames / FPS,
                  progress_cut_input_sha256=fingerprints, previous_outputs=previous,
                  blender_project=str(blend), blender_project_sha256=sha(blend),
                  blender_verification=blender_check, timeline_spec=str(spec_path),
                  review_inserts=inserts, updated_at=datetime.datetime.now().astimezone().isoformat(),
                  latest_controller_integrated='Review only: Debussy finger formation, ordered minute, composure, orientation, physical key-hold comparisons; static R repair at 316.9s.',
                  latest_checkpoint='7f74e80', full_performance_accepted=False,
                  original_audio_preserved=True, audio_reencoded_from_unchanged_source=True,
                  scope=spec['scope'])
    report['limitations'] = [
        'Earlier archive sections retain their original music/skin/form failures.',
        'Camera and controller cuts plus seven minute joins are not one continuous physical solve.',
        'Rejected comparison treatments are diagnostic displays, not production defaults.',
        'The 316.9s right-hand repair is one static pose held for two seconds; the left hand still fails.',
        'Source offsets, conditional releases, actual key/foot forces and soundtrack equivalence remain unvalidated.',
        'Full body/costume, positive/continuous clearance and drummer stress cases remain unaccepted.',
        'Blender file is an editable video-sequencer review timeline using relative external media, not a newly animated 3D rig.',
    ]
    report.pop('visual_review', None)
    REPORT.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ['status', 'video', 'blender_project', 'duration_seconds',
                                           'latest_controller_integrated', 'full_performance_accepted']}, indent=2))
    print('ROUGH_CUT_VERIFIER_PASS: full decode, timing, source hashes, Blender reopen and actual preview frames')


if __name__ == '__main__':
    if '--blender-timeline' in sys.argv:
        index = sys.argv.index('--blender-timeline')
        blender_timeline(sys.argv[index + 1], sys.argv[index + 2])
    else:
        main()
