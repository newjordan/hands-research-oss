"""Build a time-labeled sheet and real-time/4x-slow review from audited renders.

Nine evenly timed samples span 0.125 s in the measured trial. The movie is a
repeating diagnostic crop, not a song performance or a source-clock retiming.
"""
import argparse
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('audit', type=Path)
    a = p.parse_args()
    result = json.loads((a.audit/'RESULT.json').read_text())
    rows = result['rows']
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20)
    small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
    sheet = Image.new('RGB', (1200, 930), '#171c24')
    d = ImageDraw.Draw(sheet)
    d.text((20, 14), 'THUMB HOLD / RING PREPARATION — Blender evaluated skin', font=font, fill='white')
    d.text((20, 46), 'Fixed wrist and held digit; quintic native-joint motion; not a complete song or validated source join', font=small, fill='#c6d2df')
    for col, i in enumerate((0, 4, 8)):
        image = Image.open(a.audit/'frames'/f'f_{i:05d}.png').convert('RGB')
        image.thumbnail((390, 610))
        x = col*400+5
        sheet.paste(image, (x, 92))
        record = rows[i]
        actions = record['action']['actions']
        y = 365
        for text in (f"source {record['score_time']:.6f} s",
                     f"A4 travel {actions.get('69',0.)*100:.2f}%",
                     f"E5 travel {actions.get('76',0.)*100:.2f}%",
                     f"self crossings: {record['self_crossings']}",
                     f"key triangles: {record['action']['achieved_scene']['triangle_box_pairs']}"):
            d.text((x+12,y),text,font=small,fill='white');y+=27
        # A larger unaltered render crop makes the shape available for review.
    overview = Image.open(a.audit/'frames'/'f_00008.png').convert('RGB')
    overview.thumbnail((650, 410))
    sheet.paste(overview, (280, 510))
    d.text((20, 900), '9 sampled sites clear; continuous clearance, interhand contact and human naturalness NOT certified', font=small, fill='#f0c883')
    sheet.save(a.audit/'REVIEW.png')
    # Original samples occur at u/8 of the measured duration. Build both displays
    # by sampling that same absolute timeline; labels prevent slow motion from
    # masquerading as physically easier playing. A dwell/repeat is review-only.
    video = a.audit/'review_frames';video.mkdir(exist_ok=False)
    fps = 64
    total = 256
    for j in range(total):
        slow = j >= 128
        local = (j % 128)/fps
        movement_time = .5 if slow else result['interval_s']
        u = min(1., max(0., (local-.4)/movement_time))
        index = int(round(u*(len(rows)-1)))
        frame = Image.open(a.audit/'frames'/f'f_{index:05d}.png').convert('RGB')
        draw = ImageDraw.Draw(frame)
        draw.rectangle((0,0,960,68),fill='#171c24')
        draw.text((14,9),'4x SLOW — review only' if slow else 'REAL TIME — 0.125 s preparation',font=font,fill='white')
        draw.text((14,39),'Looped crop; entry/exit joins and naturalness are not accepted',font=small,fill='#f0c883')
        frame.save(video/f'f_{j:05d}.png')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate',str(fps),
        '-i',str(video/'f_%05d.png'),'-c:v','libx264','-crf','19','-pix_fmt','yuv420p',
        '-movflags','+faststart',str(a.audit/'REVIEW.mp4')],check=True)
    (a.audit/'REVIEW_TIMING.json').write_text(json.dumps(dict(status='reported',fps=fps,
        frames=total,duration_seconds=total/fps,measured_source_interval_seconds=result['interval_s'],
        display_modes=['real-time with diagnostic dwell','4x slow with diagnostic dwell'],
        source_joins_validated=False,naturalness_accepted=False),indent=2))
    print('REVIEW_RENDERED', a.audit/'REVIEW.png', a.audit/'REVIEW.mp4')


if __name__ == '__main__':
    main()
