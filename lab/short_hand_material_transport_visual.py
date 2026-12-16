"""Matched real-render transport review, without geometric/perceptual acceptance.

Uses frozen native-quarter recipe, physical source time and equal camera framing.
No soundtrack, archive or changed anatomy. Slow/boundary-hold video is diagnostic.
"""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from lab.short_hand_material_transport import (ROOT,OFFSET,load_context,Skin,
    surface_geometry,base_frame,thumb_offset,delta_at,translate,invariants,sha,publish,actuate)
from lab.normal_hand_delivery import environment


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fit',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    fit=json.loads(args.fit.read_text());pins=dict(fit['input_sha256'])
    pins[str(args.fit.resolve().relative_to(ROOT))]=sha(args.fit)
    pins[str(Path(__file__).relative_to(ROOT))]=sha(Path(__file__))
    for name,digest in pins.items():
        if sha(ROOT/name)!=digest:raise ValueError('Stale render input: '+name)
    context=load_context();skin=Skin('L',scale=.7284);surface=surface_geometry(skin)[0]
    coeff=np.asarray(fit['coefficients_mm']);times=context[-1].curve.times
    if fit['times']!=times.tolist() or fit['prior_thumb_offset_deg']!=OFFSET:raise ValueError('Mixed treatment')
    sites=[(i,k/4) for i in range(8) for k in range(4)]+[(7,1.)]
    animations=[]
    for candidate in (False,True):
        a=copy.deepcopy(context[1]);a['frames']=[]
        for i,u in sites:
            b=thumb_offset(context[3]['L'],base_frame(context,i,u,skin,surface),np.deg2rad(OFFSET))
            f=translate(b,delta_at(coeff,i,u)) if candidate else b
            if candidate:
                actuate(context[1],f,skin,surface)
                if not invariants(b,f):raise ValueError('Changed joints/scene/time/ownership')
            a['frames'].append(f)
        a.update(diagnostic_only=True,performance_accepted=False);animations.append(a)
    time=[f['t'] for f in animations[1]['frames']]
    if time!=[f['t'] for f in animations[0]['frames']]:raise ValueError('Matched clock')
    points=np.array([p for a in animations for f in a['frames'] for finger in f['hands']['L']['fingers'] for p in finger])
    cx,cy=(points[:,k].min()/2+points[:,k].max()/2 for k in (0,1))
    width=max(.30,float(np.ptp(points[:,0]))+.10,(float(np.ptp(points[:,1]))+.10)*960/540)
    out.mkdir(parents=True,exist_ok=False)
    publish(out/'CAMERAS.json',dict(status='reported',shared_orthographic_width_m=width,anatomy_resized=False,
        physical_source_crop_s=[time[0],time[-1]],source_dimensions=[1920,1180],real_video_frames=9,review_boundary_holds=30))
    for label,a in zip(('prior','candidate'),animations):publish(out/f'{label}.anim.json',a)
    for view in ('overhead','oblique'):
        for label,a in zip(('prior','candidate'),animations):
            camera=copy.deepcopy(a)
            pos=[cx,cy,2.] if view=='overhead' else [cx,cy-.36,.36]
            for f in camera['frames']:f['cam']=dict(pos=pos,look=[cx,cy,.025])
            camera['geometry']={**camera.get('geometry',{}),'key_shape':'rectangular'}
            cam=out/f'{label}_{view}.anim.json';publish(cam,camera)
            cmd=['blender','-b','--factory-startup','-t','2','-P','blockout/blender_piano.py','--',str(cam),str(out/f'{label}_{view}'),
                '--frames','0:33','--res','960x540','--hands','mpfb','--engine','WORKBENCH','--view','pov','--projection','ortho','--ortho-size',str(width),'--mark','none']
            with (out/f'{label}_{view}.log').open('w') as log:subprocess.run(cmd,cwd=ROOT,env=environment(),stdout=log,stderr=subprocess.STDOUT,check=True)
            if len(list((out/f'{label}_{view}').glob('*.png')))!=33:raise ValueError('Every exact frame required')
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',25)
    def panel(i):
        im=Image.new('RGB',(1920,1180),(18,20,25));draw=ImageDraw.Draw(im)
        for col,label in enumerate(('prior','candidate')):
            for row,view in enumerate(('overhead','oblique')):
                frames=sorted((out/f'{label}_{view}').glob('*.png'))
                with Image.open(frames[i]) as source:im.paste(source.convert('RGB'),(col*960,60+row*540))
            draw.text((col*960+18,15),'LATEST SELECTED' if col==0 else 'BOUNDED XY TRANSPORT (same fingers)',fill='white',font=font)
        draw.text((18,1140),f'Original time {time[i]:.6f}s | unchanged .7284 anatomy',fill='white',font=font)
        return im
    movies=[]
    for name,indices,label in [('slow',[0]*12+list(range(33))+[32]*18,'4x SLOW; diagnostic boundary holds'),('real',[0]*12+list(range(0,33,4))+[32]*18,'REAL-TIME; diagnostic boundary holds')]:
        folder=out/f'{name}_frames';folder.mkdir()
        for k,i in enumerate(indices):
            image=panel(i);ImageDraw.Draw(image).text((1020,1140),label,fill=(255,222,140),font=font);image.save(folder/f'{k:04d}.png')
        movie=out/f'comparison_{name}.mp4'
        subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-framerate','24','-i',str(folder/'%04d.png'),'-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]))
        stream=next(s for s in probe['streams'] if s['codec_type']=='video')
        if (stream['width'],stream['height'],int(stream['nb_read_frames']),stream['avg_frame_rate'],stream['codec_name'])!=(1920,1180,len(indices),'24/1','h264'):raise ValueError('Export format mismatch')
        if abs(float(probe['format']['duration'])-len(indices)/24.)>.05:raise ValueError('Export duration mismatch')
        decoded=subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],capture_output=True,text=True)
        if decoded.returncode or decoded.stderr:raise ValueError('Full decode failed')
        movies.append(dict(path=str(movie.relative_to(ROOT)),sha256=sha(movie),ffprobe=probe,full_decode_errors=0,review_only_boundary_holds=30,slow_factor=4 if name=='slow' else 1))
    panel(24).save(out/'cover.png')
    sheet=Image.new('RGB',(1920,786),(18,20,25))
    for k,i in enumerate([0,4,12,20,24,32]):sheet.paste(panel(i).resize((640,393)),((k%3)*640,(k//3)*393))
    sheet.save(out/'CONTACT_SHEET.png')
    for name,digest in pins.items():
        if sha(ROOT/name)!=digest:raise ValueError('Input changed during render: '+name)
    publish(out/'EXPORT.json',dict(status='reported',input_sha256=pins,movies=movies,actual_rendered_frames=132,
        source_times=time,anatomy_resized=False,geometry_audited=False,naturalness_validated=False,performance_accepted=False,rig_promoted=False,audio=None))
    print('MATCHED_TRANSPORT_RENDER_EXPORT_COMPLETE; NOT_NATURALNESS_ACCEPTANCE')

if __name__=='__main__':main()
