"""Assemble labelled matched-view diagnostics; never retime the source score."""
import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--notice', default='Rejected overall: outward wrist roll; source joins / continuous clearance unproven')
    parser.add_argument('--comparator', default='PARKED_COMPARATOR/RENDER/frames')
    parser.add_argument('--left-label', default='PARKED MIDDLE — visual comparator')
    parser.add_argument('--right-label', default='CURVED MIDDLE — experimental')
    parser.add_argument('--fixed-camera', action='store_true')
    args = parser.parse_args()
    directory = args.directory
    out = directory/'REVIEW'
    out.mkdir(exist_ok=False)
    report = json.loads((directory/'RESULT.json').read_bytes())
    duration = report['duration_s']
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 22)
    small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 17)
    sources = [directory/args.comparator, directory/'RENDER/frames']
    camera_note = 'identical fixed world camera' if args.fixed_camera else 'hand-following camera'
    if args.fixed_camera:
        pair = [json.loads((path.parent/'ACTUAL.json').read_bytes()) for path in sources]
        if not pair[0].get('camera_reference_sha256') or pair[0]['camera_reference_sha256'] != pair[1].get('camera_reference_sha256'):
            raise ValueError('Fixed camera manifests do not match')
    count = len(report['rows'])
    if count < 2:
        raise ValueError('Nonempty motion required')
    images = [[Image.open(path/f'f_{i:05d}.png').convert('RGB') for i in range(count)]
              for path in sources]
    labels = [args.left_label, args.right_label]
    sheet = Image.new('RGB', (2000, 745), '#141923')
    draw = ImageDraw.Draw(sheet)
    draw.text((15, 10), 'SAME 0.125 s INTERVAL / SAME VIEW SETTINGS — no naturalness approval', font=font, fill='white')
    for r in range(2):
        draw.text((15, 47+r*340), labels[r], font=font, fill='#f0c883')
        for c, index in enumerate([round((count-1)*u) for u in (0., .25, .5, .75, 1.)]):
            im = images[r][index].copy()
            im.thumbnail((400, 280))
            sheet.paste(im, (c*400, 80+r*340))
            draw.text((c*400+12, 365+r*340), f'+{index/(count-1)*duration*1000:.2f} ms', font=small, fill='white')
    sheet.save(out/'MATCHED.png')
    video = out/'video_frames'
    video.mkdir()
    records = []
    for index in range(384):
        slow = index >= 192
        elapsed = (index % 192)/64.
        local = elapsed % .75
        motion_duration = duration*(4 if slow else 1)
        fraction = min(1., local/motion_duration)
        site = round((count-1)*fraction)
        frame = Image.new('RGB', (1280, 620), '#141923')
        d = ImageDraw.Draw(frame)
        title = '4x SLOW diagnostic replay' if slow else 'REAL TIME — 0.125 s motion'
        d.text((15, 10), title + (' / ENDPOINT REVIEW HOLD' if local >= motion_duration else ''), font=font, fill='white')
        d.text((15, 41), args.notice, font=small, fill='#f0c883')
        for col in range(2):
            d.text((col*640+15, 70), labels[col], font=small, fill='white')
            im = images[col][site].copy()
            im.thumbnail((640, 480))
            frame.paste(im, (col*640, 100))
        d.text((15, 590), f'Grey Blender diagnostic / shared achieved key scene / {camera_note} / no audio', font=small, fill='white')
        frame.save(video/f'f_{index:05d}.png')
        records.append(dict(frame=index, site=site, slow=slow, endpoint_hold=local >= motion_duration))
    movie = out/'MATCHED.mp4'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-n', '-framerate', '64',
                    '-i', str(video/'f_%05d.png'), '-c:v', 'libx264', '-crf', '18',
                    '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(movie)], check=True)
    probe = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0',
                            '-show_entries', 'stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration',
                            '-of', 'json', str(movie)], check=True, capture_output=True, text=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-i', str(movie), '-f', 'null', '-'], check=True)
    (out/'EXPORT.json').write_text(probe.stdout)
    (out/'TIMING.json').write_text(json.dumps(dict(status='reported', source_duration_s=duration,
        movie_fps=64, frames=384, playback_duration_s=6., sites=records,
        shared_camera_settings=True, camera_tracking='fixed world' if args.fixed_camera else 'per-hand landmarks; not pixel-identical',
        notice=args.notice,
        source_retimed=False, naturalness_accepted=False), indent=2))
    print('REVIEW_EXPORTED', movie, probe.stdout, flush=True)


if __name__ == '__main__':
    main()
