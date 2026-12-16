"""Ten ORIGINAL frames at native speed, before/after, plus explicit limitations."""
import hashlib
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/realism/hard_contact_20261013'
font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
large = ImageFont.truetype(font_path, 23)
small = ImageFont.truetype(font_path, 18)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out = ART / 'video_frames'
    out.mkdir(parents=True, exist_ok=True)
    report = json.loads((ART / 'rolling_seed_connected_v1/report.json').read_text())
    animation = json.loads((ART / 'rolling_seed_connected_v1/diagnostic.anim.json').read_text())
    start = animation['frames'][33]['t']
    stop = animation['frames'][42]['t']
    source_frames = []
    for counter, record in enumerate(report['records']):
        frame = record['frame']
        canvas = Image.new('RGB', (1280, 850), '#111827')
        draw = ImageDraw.Draw(canvas)
        draw.text((18, 6), 'NORMAL-SIZE CONTACT EXPERIMENT | same original keys/digits | NOT A PROMOTED RIG',
                  font=large, fill='white')
        for row, view in enumerate(('side', 'top')):
            for col, version in enumerate(('reference', 'transition')):
                path = ART / f'{version}_{view}' / f'f_{frame:05d}.png'
                canvas.paste(Image.open(path).convert('RGB'), (640 * col, 45 + 360 * row))
                draw.text((640 * col + 12, 49 + 360 * row),
                          ('Previous failing rolling trial' if col == 0 else 'Hard contact + full clearance'),
                          font=small, fill='#ffffff', stroke_width=2, stroke_fill='black')
                source_frames.append(path)
        duties = ', '.join(f"digit {d['suggested_finger']} {d['role']} {d['pitch']}" for d in record['original_duties'])
        draw.text((18, 777), f'Frame {frame} | t={animation["frames"][frame]["t"]:.3f}s | {duties}', font=small, fill='white')
        draw.text((18, 804), 'Sampled feasibility only; very short segment; force, comfort, full release and continuous time UNPROVEN.',
                  font=small, fill='#ffd788')
        canvas.save(out / f'f_{counter:05d}.png')
    video = ART / 'hard_contact_transition_lowres_diagnostic.mp4'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-framerate', '24',
                    '-i', str(out / 'f_%05d.png'), '-c:v', 'libx264', '-crf', '23', '-pix_fmt', 'yuv420p',
                    '-movflags', '+faststart', str(video)], check=True)
    receipt = dict(schema='piano-hard-contact-video/v1', status='reported', video=str(video.relative_to(ROOT)),
                   video_sha256=sha(video), native_fps=24, unique_frames=10, original_frames=list(range(33, 43)),
                   source_start_s=start, source_end_s=stop, duration_s=10/24,
                   repeated_dropped_or_interpolated_frames=False, slow_motion=False,
                   source_frames={str(p.relative_to(ROOT)):sha(p) for p in source_frames},
                   no_audio=True, performance_accepted=False, rig_promoted=False)
    with (ART / 'video_receipt.json').open('x') as f:
        json.dump(receipt, f, indent=2); f.write('\n')
    print(video)


if __name__ == '__main__':
    main()
