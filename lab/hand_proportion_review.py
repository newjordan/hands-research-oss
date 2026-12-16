"""Matched static scale/camera evidence. Geometry changes are never playing claims."""
import copy,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
os.environ['HAND_SCALE']='.7284';os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from blockout.rig.hand import HandRig
from blockout.rig.pose_io import serialize_hand
from lab.native_joint_path_trial import publish,sha
FOLDER=ROOT/'artifacts/realism/hand_proportion_20261013'
ENV={**os.environ,'LP_NUM_THREADS':'2','OMP_NUM_THREADS':'1','LIBGL_ALWAYS_SOFTWARE':'1','MESA_SHADER_CACHE_DISABLE':'true'}
def render(path,dest,args):
    with dest.with_suffix('.log').open('w') as log:
        subprocess.run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1','-P','blockout/blender_piano.py','--',str(path),str(dest),'--frames','0','--res','960x600','--view','handcam','--hand','L','--hide','body,case']+args,cwd=ROOT,env={k:v for k,v in ENV.items() if k!='HAND_SCALE'},stdout=log,stderr=subprocess.STDOUT,check=True)
def main():
    FOLDER.mkdir(exist_ok=True)
    source=ROOT/'artifacts/realism/actuation_bracket_20261013/idle_thumb/display.anim.json'
    a=json.loads(source.read_text());f=a['frames'][3];measurements=[];files=[]
    for scale,name in [(1.,'archive_scale'),(.7284,'calibrated_scale')]:
        os.environ['HAND_SCALE']=str(scale);rigs={s:HandRig(s) for s in ('L','R')};b=copy.deepcopy(a);b['hand_scale']=scale;b['frames']=[copy.deepcopy(f)]
        for side,r in rigs.items():
            h=b['frames'][0]['hands'][side];x=np.r_[h['root']['pos'],np.zeros(3),[h['angles'][bone][dof] for c in r.chains for bone,dof,*_ in c.dofs]]
            R=np.asarray(h['root']['rot']);_,_,p=r.points(x,R)
            b['frames'][0]['hands'][side]=serialize_hand(r,x,R,np.asarray(h['root']['pos']),np.asarray(p),r.effectors(p,r._rots),h['activation'],h['assigned_keys'],h['root']['plan'])|{'elbow':h['elbow']}
        b.pop('qa',None);b['review_scope']='STATIC size/camera diagnostic; size changes invalidate source contact QA. No playback promotion.'
        path=FOLDER/(name+'.anim.json');publish(path,b)
        r=rigs['L'];sk=r.sk
        measurements.append(dict(scale=scale,digit_lengths_mm=[1000*sum(sk.L[f'finger{d}-{k}'] for k in range(1,4)) for d in range(1,6)],midshaft_width_mm=[2000*sk.section[f'finger{d}-1'][1][0] for d in range(1,6)],white_key_width_mm=23.5))
        if name=='archive_scale': render(path,FOLDER/'archive_ortho',['--angle','top','--projection','ortho','--ortho-size','.34'])
        else:
            render(path,FOLDER/'calibrated_ortho',['--angle','top','--projection','ortho','--ortho-size','.34'])
            render(path,FOLDER/'calibrated_wide',['--angle','front3q','--dist','.32','--lens','30'])
            render(path,FOLDER/'calibrated_long',['--angle','front3q','--dist',str(.32*65/30),'--lens','65'])
    canvas=Image.new('RGB',(1960,1400),'#111923');d=ImageDraw.Draw(canvas)
    font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
    d.text((22,18),'HAND PROPORTIONS — archive scale + camera distortion isolated',font=font(28),fill='white')
    d.text((22,62),'STATIC pose only. Same angles/root/key dimensions; scaling requires new FK and INVALIDATES contact acceptance.',font=font(20),fill='#ffd59f')
    rows=[('archive_ortho','Archive scale 1.0000 — 37.3% larger linear anatomy'),('calibrated_ortho','Calibrated scale .7284 — identical orthographic extent'),('calibrated_wide','Calibrated anatomy: close 30mm perspective'),('calibrated_long','Same anatomy/view direction: 65mm, farther camera')]
    pins={}
    for i,(name,title) in enumerate(rows):
        x=20+(i%2)*970;y=110+(i//2)*610;p=FOLDER/name/'f_00000.png';im=Image.open(p).convert('RGB');im.thumbnail((940,560));canvas.paste(im,(x,y+36));d.text((x,y),title,font=font(20),fill='white');pins[p.relative_to(ROOT).as_posix()]=sha(p)
    d.text((22,1350),'Archive performance was explicitly “big hand” (HAND_SCALE=1). New static contact research is .7284. Neither scale proves naturalness.',font=font(18),fill='#c0d4e5')
    panel=FOLDER/'PROPORTION_PANEL.png';canvas.save(panel)
    publish(FOLDER/'PROPORTION_REPORT.json',dict(status='reported',scope='Static visual metric evidence, not a human biometric study or playing acceptance',measurements=measurements,archive_scale_source='artifacts/realism/performance_source_v19/run_parts.sh',archive_scale_linear_excess=1/.7284-1,panel=panel.relative_to(ROOT).as_posix(),panel_sha256=sha(panel),input_sha256={**pins,source.relative_to(ROOT).as_posix():sha(source),'blockout/blender_piano.py':sha(ROOT/'blockout/blender_piano.py'),'lab/hand_proportion_review.py':sha(Path(__file__))},rig_promoted=False))
    print('STATIC_SIZE_CAMERA_REVIEW_READY',flush=True)
if __name__=='__main__':main()
