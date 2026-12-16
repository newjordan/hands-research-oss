"""Native-rate labeled low-res diagnostic, with no interpolation/repetition."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.contact_feasibility_trial import save,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--view-dir',default='top_frames')
    p.add_argument('--name',required=True)
    p.add_argument('--output',type=Path)
    a=p.parse_args();d=a.directory.resolve()
    report=json.loads((d/'report.json').read_text())
    audit=json.loads((d/'rendered_action_audit.json').read_text())
    ids=report['attempted_frames']
    if len(audit['records'])!=len(ids):raise ValueError('Every frame requires actual mesh audit')
    out=d/'labeled_frames';out.mkdir(exist_ok=False)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
    inputs={str((d/f).relative_to(ROOT)):sha(d/f)for f in ('report.json','rendered_action_audit.json')}
    for i,index in enumerate(ids):
        raw=d/a.view_dir/f'f_{index:05d}.png';inputs[str(raw.relative_to(ROOT))]=sha(raw)
        image=Image.open(raw).convert('RGB');canvas=Image.new('RGB',(image.width,image.height+86),'#111827')
        canvas.paste(image,(0,86));draw=ImageDraw.Draw(canvas)
        passed=next(r['accepted']for r in audit['records']if r['frame']==index)
        draw.text((12,8),f'Normal-size {report["side"]} hand | native 24fps | frame {index} | sampled action/clearance {passed}',font=font,fill='white')
        minimum=report.get('protocol',{}).get('minimum_depth',.8)
        draw.text((12,31),f'Sampled retained-key gate {minimum:.2f}; original releases checked. NOT comfortable playing.',font=font,fill='#fbbf24')
        draw.text((12,54),'No promotion. Native samples do NOT certify interval joins, subframes, force or interhand.',font=font,fill='#fbbf24')
        canvas.save(out/f'f_{i:05d}.png')
    video=a.output.resolve() if a.output else ROOT/'artifacts/realism/skin_action_20261013'/a.name
    video.parent.mkdir(parents=True,exist_ok=True)
    if video.exists():raise FileExistsError(video)
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-n','-framerate','24','-i',str(out/'f_%05d.png'),'-c:v','libx264','-crf','22','-pix_fmt','yuv420p',str(video)],check=True)
    save(d/'video_receipt.json',dict(status='reported',inputs=inputs,code_sha256=sha(Path(__file__)),
        output=str(video.relative_to(ROOT)),output_sha256=sha(video),frames=ids,fps=24,
        repeated=False,interpolated=False,audio=False,performance_accepted=False,rig_promoted=False))
    print(video)


if __name__=='__main__':main()
