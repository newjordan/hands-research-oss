"""Matched actual-render root-lift preview, explicit 4x-slow and native real-time.

Silent local engineering review, not promoted whole-performance video.
"""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from lab.normal_hand_delivery import environment
from lab.native_joint_path_trial import publish,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--out',type=Path,help='Fresh review directory; existing reviews remain immutable')
    args=p.parse_args();directory=args.directory.resolve();out=args.out.resolve() if args.out else directory/'visual'
    if out.exists():raise FileExistsError(out)
    paths=[directory/'before.anim.json',directory/'display.anim.json']
    animations=[json.loads(f.read_text()) for f in paths]
    if len(animations[0]['frames'])!=33 or len(animations[1]['frames'])!=33:raise ValueError('Exact quarter-frame review33 required')
    for k in ('keyboard','hand_model_id','hand_scale','start','fps','key_action_ledger','physical_key_plan'):
        if animations[0][k]!=animations[1][k]:raise ValueError('Matched scene/music/clock required: '+k)
    if [f['t'] for f in animations[0]['frames']]!=[f['t'] for f in animations[1]['frames']]:raise ValueError('Matched times required')
    points=[]
    for a in animations:
        for f in a['frames']:
            h=f['hands']['L'];wrist=np.asarray(h['root']['pos']);elbow=np.asarray(h['elbow'])
            points.extend(p for finger in h['fingers'] for p in finger)
            # Include the actual wrist and proximal half of its forearm. Earlier
            # finger-only bounds hid the behavior this review is meant to show.
            points.extend([wrist,(wrist+elbow)*.5])
    points=np.asarray(points)
    centre=float((points[:,0].min()+points[:,0].max())/2)
    depth=float((points[:,1].min()+points[:,1].max())/2)
    width=max(.36,float(np.ptp(points[:,0]))+.12,(float(np.ptp(points[:,1]))+.14)*960/540)
    out.mkdir(parents=True,exist_ok=False)
    inputs={str(f.relative_to(ROOT)):sha(f) for f in paths+[Path(__file__)]}
    for view in ('overhead','oblique'):
        for name,a in zip(('prior','measured'),animations):
            camera=copy.deepcopy(a)
            pos=[centre,depth,2.] if view=='overhead' else [centre,depth-.36,.36]
            for f in camera['frames']:f['cam']=dict(pos=pos,look=[centre,depth,.025])
            camera['geometry']={**camera.get('geometry',{}),'key_shape':'rectangular'}
            cam=out/f'{name}_{view}.anim.json';publish(cam,camera)
            rendered=out/f'{name}_{view}'
            cmd=['blender','-b','--factory-startup','-t','4','-P','blockout/blender_piano.py','--',str(cam),str(rendered),
                 '--frames','0:33','--res','960x540','--hands','mpfb','--engine','WORKBENCH',
                 '--view','pov','--projection','ortho','--ortho-size',str(width),'--mark','none']
            with (out/f'{name}_{view}.log').open('w') as log:
                subprocess.run(cmd,cwd=ROOT,env=environment(),stdout=log,stderr=subprocess.STDOUT,check=True)
            if len(list(rendered.glob('*.png')))!=33:raise ValueError('All actual rendered frames required')
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',25)
    def panel(i):
        im=Image.new('RGB',(1920,1180),(18,20,25));draw=ImageDraw.Draw(im)
        for col,name in enumerate(('prior','measured')):
            for row,view in enumerate(('overhead','oblique')):
                folder=out/f'{name}_{view}';frames=sorted(folder.glob('*.png'))
                with Image.open(frames[i]) as frame:im.paste(frame.convert('RGB'),(col*960,60+row*540))
            draw.text((col*960+18,15),'PRIOR CLEARANCE BUMPS' if col==0 else 'MEASURED C2 WRIST LIFT',fill='white',font=font)
        draw.text((18,1140),f"Left-hand local review | original time {animations[1]['frames'][i]['t']:.6f} s | unchanged .7284 anatomy",fill='white',font=font)
        return im
    slow=out/'slow_frames';real=out/'real_frames';slow.mkdir();real.mkdir()
    # Readable start/end hold in diagnostics only; original poses/times untouched.
    slow_indices=[0]*12+list(range(33))+[32]*18
    real_indices=[0]*12+list(range(0,33,4))+[32]*18
    for folder,indices,label in ((slow,slow_indices,'4x SLOW diagnostic; not retimed performance'),(real,real_indices,'REAL-TIME native samples; boundary holds are review-only')):
        for k,i in enumerate(indices):
            im=panel(i);ImageDraw.Draw(im).text((1000,1140),label,fill=(255,222,140),font=font)
            im.save(folder/f'{k:04d}.png')
    reports=[]
    for folder,indices,label in ((slow,slow_indices,'slow'),(real,real_indices,'real')):
        movie=out/f'comparison_{label}.mp4'
        subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-framerate','24','-i',str(folder/'%04d.png'),
            '-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]))
        stream=next(s for s in probe['streams'] if s['codec_type']=='video')
        if (stream['width'],stream['height'],int(stream['nb_read_frames']),stream['avg_frame_rate'],stream['codec_name'])!=(1920,1180,len(indices),'24/1','h264'):raise ValueError('Export format mismatch')
        if abs(float(probe['format']['duration'])-len(indices)/24.)>.05:raise ValueError('Export duration mismatch')
        decoded=subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],capture_output=True,text=True)
        if decoded.returncode or decoded.stderr:raise ValueError('Full export decode failed')
        reports.append(dict(path=str(movie.relative_to(ROOT)),sha256=sha(movie),ffprobe=probe,full_decode_errors=0,
            review_fps=24,source_fps=24,slow_motion_factor=4 if label=='slow' else 1,
            explicit_review_boundary_hold_frames=30))
    panel(24).save(out/'cover.png')
    selected=[0,4,12,20,24,30,32];sheet=Image.new('RGB',(1920,len(selected)*295),(18,20,25))
    for row,i in enumerate(selected):sheet.paste(panel(i).resize((480,295)),((row%4)*480,(row//4)*295))
    # Compact sheet: two rows, enough margin for no panel overlap.
    sheet=sheet.crop((0,0,1920,590));sheet.save(out/'CONTACT_SHEET.png')
    publish(out/'EXPORT.json',dict(schema='short-hand-root-lift-matched-video/v1',status='reported',input_sha256=inputs,
        movies=reports,actual_rendered_frames=132,orthographic_width_m=width,
        anatomy_resized=False,camera_magnification_matched=True,audio=None,
        naturalness_validated=False,performance_accepted=False,rig_promoted=False))
    print('MATCHED_ACTUAL_RENDER_EXPORT_COMPLETE; NATURALNESS_NOT_ACCEPTED')


if __name__=='__main__':main()
