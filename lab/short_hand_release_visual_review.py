"""Matched native release-window static review; no performance movie or acceptance."""
import argparse
import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from lab.normal_hand_delivery import environment
from lab.native_joint_path_trial import publish,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--before',type=Path,required=True)
    p.add_argument('--after',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();paths=[args.before.resolve(),args.after.resolve()];out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    before,after=[json.loads(f.read_text()) for f in paths]
    if len(after['frames'])!=9:raise ValueError('Exactly the declared nine native endpoints required')
    before['frames']=before['frames'][:9]
    for key in ('keyboard','hand_model_id','hand_scale','fps','start','key_action_ledger','physical_key_plan','contact_depth_policy'):
        if before[key]!=after[key]:raise ValueError('Matched original model/clock/owners required: '+key)
    if before['hand_model_id']!='short-fingers-v1' or before['hand_scale']!=.7284:
        raise ValueError('Current unrescaled short hand required')
    if before.get('speed',1.)!=after.get('speed',1.):raise ValueError('Matched source time required')
    if [f['t'] for f in before['frames']]!=[f['t'] for f in after['frames']]:raise ValueError('Matched native times required')
    pins={str(f.relative_to(ROOT)):sha(f) for f in paths+[Path(__file__)]}
    indices=[0,2,3,8]
    points=np.array([pt for a in (before,after) for f in a['frames'] for h in f['hands'].values() for chain in h['fingers'] for pt in chain])
    centre=float((points[:,0].min()+points[:,0].max())/2);width=max(.65,float(np.ptp(points[:,0]))+.14)
    out.mkdir(parents=True,exist_ok=False)
    (out/'REFERENCE.md').write_text('# Measured source and review scope\n\nBoth sources use short-fingers-v1 at hand scale .7284, original24fps, absolute start280s; nine native times0..1/3s. The before source is prior front-key calibration; after is exact-duty-scene merged selective thumb/ring raw9 candidate. No new model, camera scale change, retiming, audio or pose edits. These stills are not trajectory or actuation acceptance.\n')
    (out/'BRIEF.md').write_text('# Static anatomical/composure review\n\n1. Goal: inspect both hands at start, held R68/idle L44, release transition and native exit, not prove elegance.\n2. Assets/delivery: matched original and raw9 candidate, overhead/oblique PNG sheets, no movie/audio. Each rendered source frame960x540.\n3. Layout: same union-path camera and ortho width for both; two rows original/fresh, four columns native0,2,3,8. Head/body hidden identically to isolate hands.\n4. Timeline: original24fps times retained; absolute times280+index/24. Static-only montage; no duration/looped playback claim.\n5. Implementation/review: deterministic Blender source, unchanged skin and scene; render both views, check decoded PNG count, vision review in same-anatomy context. Every sheet labelled geometry-only research, not accepted playing.\n')
    for label,animation in [('source',before),('fresh',after)]:
        for view in ('overhead','oblique'):
            reviewed=copy.deepcopy(animation)
            cam=(dict(pos=[centre,0.,1.5],look=[centre,0.,0.],up=[0,1,0],lens=65)
                 if view=='overhead' else dict(pos=[centre,-.48,.32],look=[centre,.005,.015],up=[0,0,1],lens=65))
            for f in reviewed['frames']:f['cam']={**cam,'hide_head':True,'hide_body':True}
            reviewed.update(diagnostic_only=True,performance_accepted=False)
            path=out/f'{label}_{view}.anim.json';publish(path,reviewed)
            cmd=['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1','-P','blockout/blender_piano.py','--',str(path),str(out/f'{label}_{view}'),'--res','960x540','--view','edit','--projection','ortho','--ortho-size',str(width),'--hide','body','--frames',','.join(map(str,indices))]
            with (out/f'{label}_{view}.log').open('x') as log:
                subprocess.run(cmd,cwd=ROOT,env=environment(),stdout=log,stderr=subprocess.STDOUT,check=True)
    font_path=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    font=ImageFont.truetype(str(font_path),24) if font_path.exists() else ImageFont.load_default()
    products=[]
    for view in ('overhead','oblique'):
        panel=Image.new('RGB',(3840,1220),'#14202d');draw=ImageDraw.Draw(panel)
        for col,i in enumerate(indices):
            draw.text((col*960+14,12),f'Native {i} | absolute {280+i/24:.6f}s | {view}',font=font,fill='white')
            for row,label in enumerate(('source','fresh')):
                with Image.open(out/f'{label}_{view}'/f'f_{i:05d}.png') as img:
                    if img.size!=(960,540):raise ValueError('Unexpected actual frame dimensions')
                    panel.paste(img.convert('RGB'),(col*960,50+row*550))
        draw.text((12,1160),'TOP: prior front-key poses | BOTTOM: selective free thumb/ring native repair; SAME anatomy/model/camera',font=font,fill='white')
        draw.text((12,1190),'GEOMETRY-ENDPOINT RESEARCH ONLY: held key command mismatch and interpolated collisions remain. NOT ACCEPTED PLAYING.',font=font,fill='#ffd194')
        target=out/f'MATCHED_{view.upper()}.png';panel.save(target)
        panel.resize((1920,610)).save(out/f'MATCHED_{view.upper()}_small.jpg',quality=95)
        products.append(target)
    if any(sha(f)!=pins[str(f.relative_to(ROOT))] for f in paths+[Path(__file__)]):raise ValueError('Source changed during visual review')
    publish(out/'RECEIPT.json',dict(schema='short-hand-release-static-review/v1',status='reported',input_sha256=pins,products_sha256={str(f.relative_to(ROOT)):sha(f) for f in products},sample_indices=indices,matched_camera=True,anatomy_and_clock_unchanged=True,movie_produced=False,naturalness_validated=False,performance_accepted=False))
    print('MATCHED_RELEASE_STATIC_RENDERED; NOT_PERFORMANCE_ACCEPTANCE',flush=True)


if __name__=='__main__':main()
