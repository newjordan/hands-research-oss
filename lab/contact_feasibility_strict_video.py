"""Strict v4 diagnostic, 10 original frames at 24 Hz, no repetitions/interpolation."""
import hashlib
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
ART = ROOT/'artifacts/realism/hard_contact_20261013'
RUN = ART/'right_exact_footprint_connected_v4'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    video = ART/'hard_contact_strict_lowres_diagnostic.mp4'
    receipt = ART/'strict_video_receipt.json'
    if video.exists() or receipt.exists():
        raise FileExistsError('Published diagnostic is immutable')
    report = json.loads((RUN/'report.json').read_text())
    animation = json.loads((RUN/'diagnostic.anim.json').read_text())
    if report['attempted_frames'] != list(range(33,43)):
        raise ValueError('Missing chronological frames')
    out = ART/'strict_video_frames';out.mkdir(parents=True,exist_ok=True)
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
    inputs = {str((RUN/f).relative_to(ROOT)):sha(RUN/f) for f in ('report.json','diagnostic.anim.json')}
    for j,record in enumerate(report['records']):
        i = record['frame'];im = Image.new('RGB',(960,430),'#111827');draw = ImageDraw.Draw(im)
        draw.text((14,6),'NORMAL-SIZE CONTROL EXPERIMENT | same keys/digits | NOT A PROMOTED RIG',font=font,fill='white')
        for col,version in enumerate(('reference','transition')):
            p = ART/f'strict_{version}_front3q'/f'f_{i:05d}.png'
            im.paste(Image.open(p).convert('RGB').resize((480,270)),(col*480,42))
            inputs[str(p.relative_to(ROOT))] = sha(p)
            label = 'BEFORE: failing rolling trial' if col==0 else 'AFTER: hard finite contact + clearance'
            draw.text((col*480+10,46),label,font=font,fill='white',stroke_width=2,stroke_fill='black')
        duties = ', '.join(f"digit {d['suggested_finger']} {d['role']} {d['pitch']}" for d in record['original_duties'])
        draw.text((14,323),f"Frame {i} / t={animation['frames'][i]['t']:.3f}s | {duties}",font=font,fill='white')
        draw.text((14,352),'0.417 s / 10 original frames. Sampled skin feasibility only, not a full corrected performance.',font=font,fill='#ffd788')
        draw.text((14,382),'Jerk, full release, continuous clearance, actuation and comfort still failing/unproven.',font=font,fill='#ffd788')
        im.save(out/f'f_{j:05d}.png')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-framerate','24','-i',str(out/'f_%05d.png'),
        '-c:v','libx264','-crf','23','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],check=True)
    data = dict(schema='piano-hard-contact-strict-video/v1',status='reported',video=str(video.relative_to(ROOT)),
        video_sha256=sha(video),frames=list(range(33,43)),duration_s=10/24,source_start_s=animation['frames'][33]['t'],
        source_last_sample_s=animation['frames'][42]['t'],native_fps=24,unique_frames=10,
        repeated_dropped_or_interpolated_frames=False,slow_motion=False,no_audio=True,inputs=inputs,
        performance_accepted=False,rig_promoted=False)
    with receipt.open('x') as f:json.dump(data,f,indent=2);f.write('\n')
    print(video)


if __name__=='__main__':main()
