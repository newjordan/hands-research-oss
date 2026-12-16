"""Labeled real-time diagnostic: interpolated poses are explicitly disclosed."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from PIL import Image,ImageDraw,ImageFont
from lab.contact_feasibility_trial import save,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--baseline',action='store_true')
    args=parser.parse_args();root=args.directory.resolve()
    animation_path=root/'diagnostic.anim.json';animation=json.loads(animation_path.read_text())
    report_path=root/'report.json';report=json.loads(report_path.read_text())
    rows=report['baseline_audit']['records'] if args.baseline else report['records']
    times={round(r['t'],10):r for r in rows}
    if len(times)!=len(animation['frames']):
        raise ValueError('Every shown time requires a measured record')
    labels=root/'labeled_frames';labels.mkdir(exist_ok=False)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
    inputs={str(p.relative_to(ROOT)):sha(p) for p in (animation_path,report_path)}
    for i,frame in enumerate(animation['frames']):
        raw=root/'top_frames'/f'f_{i:05d}.png';inputs[str(raw.relative_to(ROOT))]=sha(raw)
        image=Image.open(raw).convert('RGB');canvas=Image.new('RGB',(image.width,image.height+100),'#111827')
        canvas.paste(image,(0,100));draw=ImageDraw.Draw(canvas)
        row=times[round(frame['t'],10)]
        identity='UNCHANGED HAND PATH / new hinge audit' if args.baseline else 'WINDOW CANDIDATE / NOT PROMOTED'
        draw.text((12,7),f'Normal-size hand | {identity}',font=font,fill='white')
        native=row['fraction']==0
        draw.text((12,30),f't={frame["t"]:.6f}s | {"native pose" if native else "anatomical interpolation"} | clear={row["sampled_action_clear"]}',font=font,fill='white')
        draw.text((12,53),f'Penetration {row["instrument"]["maximum_penetration_mm"]:.3f}mm | self pairs {row["self_intersections"]} | key state from distal skin',font=font,fill='#fbbf24')
        draw.text((12,76),'Real source-time 96fps; no repetitions/audio. NOT comfortable playing or continuous clearance.',font=font,fill='#fbbf24')
        canvas.save(labels/f'f_{i:05d}.png')
    video=root/'contact_window_diagnostic.mp4'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-n','-framerate',str(animation['fps']),
        '-i',str(labels/'f_%05d.png'),'-c:v','libx264','-crf','22','-pix_fmt','yuv420p',str(video)],check=True)
    save(root/'video_receipt.json',dict(status='reported',input_sha256=inputs,code_sha256=sha(Path(__file__)),
        output=str(video.relative_to(ROOT)),output_sha256=sha(video),frames=len(animation['frames']),fps=animation['fps'],
        repeated=False,interpolated=True,retimed=False,audio=False,baseline=args.baseline,
        performance_accepted=False,rig_promoted=False))
    print(video)


if __name__=='__main__':
    main()
