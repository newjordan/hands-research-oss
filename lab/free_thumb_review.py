"""Fixed-camera mini-viz and, only on audited gains, native Chopin roughcut."""
import argparse,copy,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from lab.native_joint_path_trial import publish,sha
from lab.free_thumb_transfer import SOURCE,FOLDER
ENV={**os.environ,'HAND_SCALE':'.7284','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','LP_NUM_THREADS':'2','LIBGL_ALWAYS_SOFTWARE':'1'}

def run(argv,log=None):
    if log:
        with log.open('w') as f:subprocess.run(argv,cwd=ROOT,env=ENV,stdout=f,stderr=subprocess.STDOUT,check=True)
    else:subprocess.run(argv,cwd=ROOT,env=ENV,check=True)

def camera(a,centre,distance,lens):
    a=copy.deepcopy(a);centre=np.asarray(centre);eye=centre+distance*np.array([.08,-.50,.86])/np.linalg.norm([.08,-.50,.86])
    for f in a['frames']:f['cam']=dict(pos=eye.tolist(),look=centre.tolist(),up=[0,0,1],lens=lens,hide_head=True,hide_body=True)
    a['review_camera']=dict(fixed=True,lens_mm=lens,geometry_unchanged=True);return a

def render(anim,dest,frames,res):
    dest.mkdir(exist_ok=True,parents=True)
    if not all((dest/f'f_{i:05d}.png').exists() for i in frames):
        run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1','-P','blockout/blender_piano.py','--',str(anim),str(dest),'--frames',','.join(map(str,frames)),'--res',res,'--view','edit','--hide','body'],dest/'RENDER.log')

def panel():
    out=FOLDER/'rest_panel';out.mkdir(exist_ok=True)
    source=FOLDER/'rest_display.anim.json';a=json.loads(source.read_text())
    cam=out/'camera.anim.json';publish(cam,camera(a,[-.18,.03,.045],.68,65))
    render(cam,out/'renders',list(range(9)),'720x430')
    actual=json.loads((FOLDER/'rest_actual_subdiv/ACTUAL.json').read_text())
    rows=actual['records'];mapping=json.loads((FOLDER/'REST_DISPLAY_MAP.json').read_text())
    W,H=2160,1650;p=Image.new('RGB',(W,H),'#101923');d=ImageDraw.Draw(p)
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';big=ImageFont.truetype(font,35);mid=ImageFont.truetype(font,25);small=ImageFont.truetype(font,21)
    d.text((22,16),'WORKING-HAND TRANSFER: REST IS NOT A COLLISION-FREE PATH',font=big,fill='white')
    d.text((22,65),'Same .7284 anatomy, 65 mm camera, wrist, active fingers, notes and key travel. Left thumb only.',font=mid,fill='#aec7db')
    for k,text in enumerate(['Source reference','Half rest blend (C2 pulse)','Full rest blend (C2 pulse)']):d.text((k*720+18,108),text,font=mid,fill='white')
    for index,m in enumerate(mapping):
        x=(index%3)*720;y=150+(index//3)*490
        p.paste(Image.open(out/'renders'/f'f_{index:05d}.png').convert('RGB'),(x,y))
        r=rows[index]
        d.text((x+12,y+432),f"source {280+m['site']/24:.4f}s | crossings {r['self_intersections']}",font=small,fill='#ffbc8c')
        d.text((x+12,y+457),f"key penetration {r['instrument']['maximum_penetration_mm']:.3f} mm | held note FAIL",font=small,fill='#ffbc8c')
    d.text((22,1620),'ACTUAL BLENDER MESH. Rejected transfer; failed held-finger action persists. No playing/naturalness acceptance.',font=small,fill='#ffbc8c')
    image=out/'MINI_VIZ.png'
    if image.exists():raise FileExistsError(image)
    p.save(image)
    publish(out/'RECEIPT.json',dict(status='reported',image_sha256=sha(image),actual_sha256=sha(FOLDER/'rest_actual_subdiv/ACTUAL.json'),source_sha256=sha(source),scope='matched camera actual rendered poses; static mini-viz not a continuous path proof',performance_accepted=False))
    print('WORKING_THUMB_MINI_VIZ_READY',flush=True)

def video():
    folder=FOLDER/'collision_path';gate=json.loads((folder/'AUDIT.json').read_text())
    if not gate['local_gain_without_regression']:raise ValueError('No independently audited gain: no new Chopin roughcut')
    out=folder/'review';out.mkdir(exist_ok=True)
    a=json.loads((folder/'candidate.anim.json').read_text());cam=out/'camera.anim.json';publish(cam,camera(a,[-.12,-.015,.035],1.38,65))
    frames=list(range(0,len(a['frames']),2));render(cam,out/'renders',frames,'1280x720');seq=out/'sequence';seq.mkdir(exist_ok=True)
    pins={str(p.relative_to(ROOT)):sha(p) for p in [folder/'candidate.anim.json',cam,folder/'AUDIT.json']}
    for j,i in enumerate(frames):
        p=out/'renders'/f'f_{i:05d}.png';q=seq/f'f_{j:05d}.png';pins[str(p.relative_to(ROOT))]=sha(p)
        if q.exists():
            if sha(q)!=sha(p):raise ValueError('Sequence mismatch')
        else:os.link(p,q)
    archive=ROOT/'artifacts/realism/full_suite_progress_preview.mp4'
    receipt=ROOT/'lab/realism_results/full_suite_progress_20261011.json'
    saved=ROOT/'lab/realism_results/full_suite_preview_20261011.json'
    if sha(archive)!=json.loads(receipt.read_text())['video_sha256']:raise ValueError('Audio provenance changed')
    offset=json.loads(saved.read_text())['main']['presentation_offset_seconds'];audio_start=a['start']+offset
    pins.update({str(p.relative_to(ROOT)):sha(p) for p in [archive,receipt,saved,Path(__file__)]})
    banner=out/'banner.txt';banner.write_text('CHOPIN LOCAL-GAIN ROUGHCUT | CALIBRATED .7284 HANDS | fixed 65 mm lens\nCollision-aware free-thumb path integrated ONLY in source 282.5417-283.0417 s.\nDIAGNOSTIC: active-finger contact, anatomy and whole-performance acceptance still fail.')
    movie=out/'chopin_local_gain.mp4'
    if not movie.exists():
        vf='drawbox=x=0:y=0:w=iw:h=85:color=black:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:textfile='+str(banner)+':fontsize=18:fontcolor=white:x=12:y=8'
        run(['ffmpeg','-v','error','-nostdin','-n','-framerate','12','-i',str(seq/'f_%05d.png'),'-ss',str(audio_start),'-i',str(archive),'-t','4','-map','0:v:0','-map','1:a:0','-vf',vf,'-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(movie)])
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]));v=next(s for s in probe['streams'] if s['codec_type']=='video')
    if v['nb_read_frames']!='48' or v['avg_frame_rate']!='12/1' or not any(s['codec_type']=='audio' for s in probe['streams']):raise ValueError('Review AV mismatch')
    run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'])
    if any(sha(ROOT/p)!=h for p,h in pins.items()):raise ValueError('Render input changed')
    publish(out/'VIDEO_RECEIPT.json',dict(status='reported',video_sha256=sha(movie),input_sha256=pins,ffprobe=probe,original_source_seconds=[280,284],audio_offset_seconds=offset,audio_start_seconds=audio_start,full_decode_errors=0,scope='Four-second fresh native calibrated Chopin diagnostic; not a full suite and not accepted piano playing',performance_accepted=False))
    print('LOCAL_GAIN_CHOPIN_ROUGHCUT_READY',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--phase',choices=['panel','video'],required=True);a=p.parse_args();panel() if a.phase=='panel' else video()
