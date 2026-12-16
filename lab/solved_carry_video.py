"""Render evidence packaging: paired, unchanged solved poses with source audio."""
import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / 'artifacts/realism/solved_carry_20261012'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    sources = {mode: DIRECTORY / f'{mode}.anim.json' for mode in ('planned', 'achieved')}
    animation = {mode: json.loads(path.read_text()) for mode, path in sources.items()}
    assert all(a['fps'] == 24 and len(a['frames']) == 84 and a['start'] == 48.9 for a in animation.values())
    fingerprints = {str(path.relative_to(ROOT)): sha(path) for path in sources.values()}
    frames = {}
    for mode in sources:
        directory = DIRECTORY / f'{mode}_motion_frames'
        paths = sorted(directory.glob('f_*.png'))
        assert [p.name for p in paths] == [f'f_{i:05d}.png' for i in range(84)]
        assert 'done 84 frames' in (DIRECTORY / f'{mode}.motion_render.log').read_text()
        for path in paths:
            with Image.open(path) as im:
                im.load()
                assert im.size == (768, 432)
        frames[mode] = {str(p.relative_to(ROOT)): sha(p) for p in paths}
    audio = ROOT / 'artifacts/realism/performance_source_v19/ks.wav'
    audio_sha = sha(audio)
    renderer_sha = sha(ROOT / 'blockout/blender_piano.py')
    font = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    filter_graph = (
        f"[0:v]drawtext=fontfile={font}:text='Planned carry - matched baseline':x=14:y=12:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.7[l];"
        f"[1:v]drawtext=fontfile={font}:text='Achieved carry - experimental':x=14:y=12:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.7[r];"
        '[l][r]hstack=inputs=2,'
        f"drawtext=fontfile={font}:text='48.9-52.4 s | Held-key support regresses - NOT accepted':x=14:y=h-34:fontsize=21:fontcolor=0xffc57d:box=1:boxcolor=black@0.8[v]"
    )
    video = DIRECTORY / 'comparison.mp4'
    subprocess.run(['ffmpeg', '-y', '-v', 'warning', '-framerate', '24', '-i',
        str(DIRECTORY / 'planned_motion_frames/f_%05d.png'), '-framerate', '24', '-i',
        str(DIRECTORY / 'achieved_motion_frames/f_%05d.png'), '-ss', '48.9', '-i', str(audio),
        '-filter_complex', filter_graph, '-map', '[v]', '-map', '2:a:0', '-t', '3.5',
        '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-threads', '4', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', str(video)], check=True)
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-count_frames',
        '-show_streams', '-show_format', '-of', 'json', str(video)]))
    stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    assert stream['width'] == 1536 and stream['height'] == 432
    assert stream['nb_read_frames'] == '84' and stream['avg_frame_rate'] == '24/1'
    assert abs(float(stream['duration']) - 3.5) < .001
    assert any(s['codec_type'] == 'audio' for s in probe['streams'])
    decode = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(video), '-f', 'null', '-'],
                            capture_output=True, text=True)
    assert decode.returncode == 0 and not decode.stderr.strip()
    assert sha(audio) == audio_sha and sha(ROOT / 'blockout/blender_piano.py') == renderer_sha
    assert all(sha(ROOT / p) == expected for p, expected in fingerprints.items())
    receipt = dict(schema='paired-achieved-carry-video/v1', status='verified_encoding',
        video=str(video.relative_to(ROOT)), video_sha256=sha(video),
        source_animation_sha256=fingerprints, renderer_sha256=renderer_sha,
        frame_sha256=frames, unmodified_solved_pose_sequence=True,
        frame_count=84, fps=24, duration_seconds=3.5, resolution=[1536, 432],
        audio_source=str(audio.relative_to(ROOT)), audio_source_sha256=audio_sha,
        audio_start=48.9, audio_alignment_scope='Identical original source track excerpt by score time; no resynthesis, speed edit or selective mute',
        complete_decode_returncode=decode.returncode, complete_decode_stderr=decode.stderr,
        probe=probe, camera=dict(eye=[0, -1, 1], look=[-.04, .015, .02], lens=40),
        performance_accepted=False, default_adoption=False,
        scope='Encoding, exact frame inventory and source provenance, not physical playing acceptance')
    (DIRECTORY / 'video_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print('PAIRED_MOTION_VIDEO_ENCODING_PASS: 84 unchanged pose frames per treatment; 3.5 seconds, 24 Hz, source audio; physical performance NOT accepted')


if __name__ == '__main__':
    main()
