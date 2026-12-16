"""Build a matched, visibly clocked comparison from actual Blender frames."""
import hashlib
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'artifacts/realism/idle_clearance_visual_20261015'


def main():
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 22)
    small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
    frames = OUT/'comparison_frames'
    frames.mkdir(exist_ok=False)
    animation = json.loads((OUT/'baseline.camera.json').read_text())
    for i in range(48):
        canvas = Image.new('RGB', (1920, 700), '#101820')
        draw = ImageDraw.Draw(canvas)
        for j, name in enumerate(('baseline', 'candidate')):
            image = Image.open(OUT/f'{name}_frames'/f'f_{i:05d}.png').convert('RGB')
            if image.size != (960, 600):
                raise ValueError('Unexpected actual render dimensions')
            canvas.paste(image, (960*j, 50))
            title = 'ROOT REFIT — inherited collision failures' if j == 0 else 'IDLE-ONLY REPAIR — playing digits + wrist locked'
            draw.text((960*j+15, 12), title, font=font, fill='white')
        score = animation['start']+i/24.
        draw.text((15, 658), f'CLIP 00:00:{i//24:02d}:{i%24:02d} | FRAME {i:04d} / 24 fps | SCORE {score:.6f} s', font=small, fill='white')
        draw.text((1110, 658), 'DIAGNOSTIC | not perfect play | no audio', font=small, fill='#f1cf86')
        canvas.save(frames/f'f_{i:05d}.png')
    movie = OUT/'comparison.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-n', '-framerate', '24', '-i',
        str(frames/'f_%05d.png'), '-c:v', 'libx264', '-threads', '2', '-crf', '19',
        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(movie)], check=True)
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-count_frames',
        '-select_streams', 'v:0', '-show_streams', '-show_format', '-of', 'json', str(movie)]))
    s = probe['streams'][0]
    if (int(s['nb_read_frames']) != 48 or s['r_frame_rate'] != '24/1' or
        (s['width'], s['height']) != (1920, 700) or float(probe['format']['duration']) != 2.):
        raise ValueError('Unexpected encoded movie shape or clock')
    subprocess.run(['ffmpeg', '-v', 'error', '-i', str(movie), '-f', 'null', '-'], check=True)
    sheet = Image.new('RGB', (960, 1750), '#101820')
    for j, i in enumerate((0, 8, 16, 32, 47)):
        sheet.paste(Image.open(frames/f'f_{i:05d}.png').resize((960, 350)), (0, j*350))
    sheet.save(OUT/'REVIEW.jpg')
    report = dict(status='reported', ffprobe=probe, full_decode_errors=0,
        video_sha256=hashlib.sha256(movie.read_bytes()).hexdigest(),
        source_sha256={name: hashlib.sha256((OUT/f'{name}.camera.json').read_bytes()).hexdigest()
                       for name in ('baseline', 'candidate')},
        naturalness_validated=False, performance_accepted=False)
    with (OUT/'EXPORT.json').open('x') as f:
        json.dump(report, f, indent=2); f.write('\n')
    print('MATCHED_EXPORT_CHECK_PASS', movie, flush=True)


if __name__ == '__main__':
    main()
