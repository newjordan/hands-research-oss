"""Matched whole-hand and closer thumb-side bend comparison; original local clock.

Diagnostic boundary holds and 4x slow view are explicit. Not a production film,
perceptual certificate or collision verification. Inputs must be exact review33.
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
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--label',required=True)
    args=p.parse_args();directory=args.directory.resolve();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    paths=[directory/'before.anim.json',directory/'display.anim.json']
    animations=[json.loads(f.read_text()) for f in paths]
    if any(len(a['frames'])!=33 for a in animations):raise ValueError('Exact chronological review33 required')
    for k in ('keyboard','hand_model_id','hand_scale','start','fps','key_action_ledger','physical_key_plan'):
        if animations[0][k]!=animations[1][k]:raise ValueError('Matched immutable scene/music/clock: '+k)
    times=[[f['t'] for f in a['frames']] for a in animations]
    if times[0]!=times[1] or any(a>=b for a,b in zip(times[0],times[0][1:])):raise ValueError('Matched increasing physical times required')
    for b,a in zip(animations[0]['frames'],animations[1]['frames']):
        if b['keys']!=a['keys'] or b['hands']['R']!=a['hands']['R']:raise ValueError('Keys and opposite hand must stay exact')
        bh,ah=b['hands']['L'],a['hands']['L']
        for k in ('root','elbow','assigned_keys','activation'):
            if bh[k]!=ah[k]:raise ValueError('Wrist/arm/owners must stay exact')
        if any(bh['angles'][k]!=ah['angles'][k] for k in bh['angles'] if not k.startswith('finger1-')):raise ValueError('Unselected joints changed')
    points=np.array([point for a in animations for f in a['frames'] for finger in f['hands']['L']['fingers'] for point in finger])
    centre=float((points[:,0].min()+points[:,0].max())/2)
    depth=float((points[:,1].min()+points[:,1].max())/2)
    width=max(.30,float(np.ptp(points[:,0]))+.10,(float(np.ptp(points[:,1]))+.10)*960/540)
    out.mkdir(parents=True,exist_ok=False)
    pins={str(f.relative_to(ROOT)):sha(f) for f in paths+[Path(__file__)]}
    thumb_points=np.array([point for a in animations for f in a['frames'] for point in f['hands']['L']['fingers'][0]])
    tc=np.mean(thumb_points,axis=0)
    close_width=.16
    publish(out/'CAMERAS.json',dict(status='reported',whole_hand_ortho_width_m=width,thumb_side_ortho_width_m=close_width,thumb_look_m=[float(tc[0]),float(tc[1]),float(tc[2])],shared_equal_cameras=True,physical_crop_time_s=times[1][::32],still_source_dimensions=[1920,1180]))
    for view in ('overhead','oblique'):
        for name,a in zip(('prior','candidate'),animations):
            camera=copy.deepcopy(a)
            pos=[centre,depth,2.] if view=='overhead' else [float(tc[0]-.16),float(tc[1]-.22),float(tc[2]+.18)]
            look=[centre,depth,.025] if view=='overhead' else tc.tolist()
            view_width=width if view=='overhead' else close_width
            for f in camera['frames']:f['cam']=dict(pos=pos,look=look)
            camera['geometry']={**camera.get('geometry',{}),'key_shape':'rectangular'}
            cam=out/f'{name}_{view}.anim.json';publish(cam,camera)
            rendered=out/f'{name}_{view}'
            cmd=['blender','-b','--factory-startup','-t','4','-P','blockout/blender_piano.py','--',str(cam),str(rendered),
                 '--frames','0:33','--res','960x540','--hands','mpfb','--engine','WORKBENCH',
                 '--view','pov','--projection','ortho','--ortho-size',str(view_width),'--mark','none']
            with (out/f'{name}_{view}.log').open('w') as log:subprocess.run(cmd,cwd=ROOT,env=environment(),stdout=log,stderr=subprocess.STDOUT,check=True)
            if len(list(rendered.glob('*.png')))!=33:raise ValueError('Every exact declared frame required')
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',25)
    def panel(i):
        im=Image.new('RGB',(1920,1180),(18,20,25));draw=ImageDraw.Draw(im)
        for col,name in enumerate(('prior','candidate')):
            for row,view in enumerate(('overhead','oblique')):
                frames=sorted((out/f'{name}_{view}').glob('*.png'))
                with Image.open(frames[i]) as image:im.paste(image.convert('RGB'),(col*960,60+row*540))
            draw.text((col*960+18,15),'PRIOR SELECTED [-3,-3,3,12]' if col==0 else args.label,fill='white',font=font)
        draw.text((18,1140),f"Left-hand thumb-only | original time {times[1][i]:.6f}s | unchanged .7284 anatomy",fill='white',font=font)
        return im
    movies=[]
    for name,indices,label in [('slow',[0]*12+list(range(33))+[32]*18,'4x SLOW; whole hand + thumb close'),
                               ('real',[0]*12+list(range(0,33,4))+[32]*18,'REAL-TIME; whole hand + thumb close')]:
        folder=out/f'{name}_frames';folder.mkdir()
        for k,i in enumerate(indices):
            image=panel(i);ImageDraw.Draw(image).text((1110,1140),label,fill=(255,222,140),font=font);image.save(folder/f'{k:04d}.png')
        movie=out/f'comparison_{name}.mp4'
        subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-framerate','24','-i',str(folder/'%04d.png'),'-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]))
        stream=next(s for s in probe['streams'] if s['codec_type']=='video')
        if (stream['width'],stream['height'],int(stream['nb_read_frames']),stream['avg_frame_rate'],stream['codec_name'])!=(1920,1180,len(indices),'24/1','h264'):raise ValueError('Export format mismatch')
        if abs(float(probe['format']['duration'])-len(indices)/24.)>.05:raise ValueError('Export duration mismatch')
        decoded=subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],capture_output=True,text=True)
        if decoded.returncode or decoded.stderr:raise ValueError('Full export decode failed')
        movies.append(dict(path=str(movie.relative_to(ROOT)),sha256=sha(movie),ffprobe=probe,full_decode_errors=0,review_only_boundary_holds=30,slow_motion_factor=4 if name=='slow' else 1))
    panel(24).save(out/'cover.png')
    sheet=Image.new('RGB',(1920,885),(18,20,25))
    for k,i in enumerate([0,4,12,20,24,32]):sheet.paste(panel(i).resize((640,393)),((k%3)*640,(k//3)*393))
    sheet.crop((0,0,1920,786)).save(out/'CONTACT_SHEET.png')
    publish(out/'EXPORT.json',dict(schema='short-hand-thumb-visual/v1',status='reported',input_sha256=pins,movies=movies,actual_rendered_frames=132,orthographic_width_m=width,source_times=times[1],anatomy_resized=False,audio=None,naturalness_validated=False,performance_accepted=False,rig_promoted=False))
    print('THUMB_MATCHED_ACTUAL_RENDER_EXPORT_COMPLETE; NATURALNESS_NOT_ACCEPTED')


if __name__=='__main__':main()
