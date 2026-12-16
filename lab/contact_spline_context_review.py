"""Blender actual-mesh follow-up of the retained-native smooth source context.

Explicitly a new off-grid root/arm path, not the fixed-context trial. No claim
about external source joins, full score, continuous clearance or comfort.
"""
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from blockout.rig.contact_spline import ContactJointSpline
from lab.contact_spline_trial import FOLDER_OUT,SOURCE,seeds,bass_path,skin_command
from lab.contact_spline_context_trial import OUT,make_context,frame_at
from lab.coordinated_free_review import run,PYTHON
from lab.free_thumb_review import camera,render
from lab.native_joint_path_trial import publish,sha


def main():
    audit=json.loads((OUT/'AUDIT.json').read_text())
    motion=json.loads((OUT/'MATERIAL_MOTION.json').read_text())
    baseline=json.loads((FOLDER_OUT/'MATCHED_MOTION.json').read_text())
    if audit['geometry_and_duty_passes']!=audit['sites'] or not motion['native_context_exact']:
        raise ValueError('Smooth context failed analytical geometry or native source retention')
    for group,field in [('all','whole_skin'),('distal_bass','distal_bass')]:
        old=baseline['matched_grid_motion']['accepted_linear']['material_grid_mm'][group]
        new=motion[field]
        if any(new[k]>old[k] for k in ('speed','acceleration','jerk')):
            raise ValueError('Smooth context material regression against accepted reference')
    source=json.loads(SOURCE.read_text());context=make_context(source);restored=seeds(source)
    pathfile=FOLDER_OUT/'constrained0.PATH.json'
    path=ContactJointSpline.from_descriptor(json.loads(pathfile.read_text()))
    folder=OUT/'actual';folder.mkdir(exist_ok=True)
    animation=copy.deepcopy(source);animation.pop('qa',None);animation['frames']=[]
    mapping=[]
    for k,t in enumerate(np.linspace(path.begin,path.end,25)):
        for kind in ('accepted_linear','smooth_context'):
            frame=bass_path(source,restored,float(t)) if kind=='accepted_linear' else frame_at(source,context,path,float(t))
            frame,_=skin_command(source,frame,'L');animation['frames'].append(frame)
            mapping.append(dict(index=len(animation['frames'])-1,time=float(t),kind=kind))
    animation['review_scope']=dict(performance_accepted=False,source_native_context_exact=True,
        off_grid_context_changed=True,external_joins_accepted=False)
    animation=camera(animation,[-.155,-.003,.038],.78,65)
    animfile=folder/'display.anim.json';publish(animfile,animation);publish(folder/'DISPLAY_MAP.json',mapping)
    selected=[0,1,12,13,24,25,36,37,48,49];parity=folder/'PARITY.json'
    run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1',
         '-P','lab/skin_parity.py','--',str(animfile),str(parity),'--frames',','.join(map(str,selected)),
         '--levels','2'],folder/'EXPORT.log')
    run([PYTHON,'lab/skin_parity_check.py',str(parity)],folder/'PARITY_CHECK.log')
    code=run([PYTHON,'lab/contact_window_rendered_audit.py',str(folder),'--source',str(SOURCE),
        '--animation',str(animfile),'--parity',str(parity),'--side','L',
        '--release-source-ownership','--out',str(folder/'ACTUAL.json')],folder/'ACTUAL.log',(0,2))
    actual=json.loads((folder/'ACTUAL.json').read_text());rows={r['frame']:r for r in actual['records']}
    clear=all(rows[i]['sampled_action_clear'] for i in selected if i%2)
    publish(folder/'ACTUAL_RECEIPT.json',dict(status='reported',candidate_actual_clear=clear,
        actual_exit=code,selected_candidate_sites=len(selected)//2,
        source_native_context_exact=True,off_grid_context_changed=True,
        maximum_candidate_self=max(rows[i]['self_intersections'] for i in selected if i%2),
        maximum_candidate_penetration_mm=max(rows[i]['instrument']['maximum_penetration_mm'] for i in selected if i%2),
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in [SOURCE,pathfile,animfile,parity,
            folder/'ACTUAL.json',OUT/'AUDIT.json',OUT/'MATERIAL_MOTION.json']},
        interhand_audited=False,performance_accepted=False,external_joins_accepted=False))
    if not clear:raise ValueError('Actual smooth-context mesh rejected')
    render(animfile,folder/'renders',list(range(50)),'760x460')
    sequence=folder/'paired_sequence';sequence.mkdir(exist_ok=True)
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';big=ImageFont.truetype(font,23);small=ImageFont.truetype(font,17)
    for k in range(25):
        image=Image.new('RGB',(1520,556),'#101923');draw=ImageDraw.Draw(image)
        draw.text((14,8),'Accepted linear (left) / native-preserving smooth wrist/arm context (right)',font=big,fill='white')
        for col,index in enumerate((2*k,2*k+1)):
            image.paste(Image.open(folder/'renders'/f'f_{index:05d}.png').convert('RGB'),(col*760,48))
        draw.text((14,518),'Original native poses retained; off-grid context changed. Local .25s only; full performance NOT accepted.',font=small,fill='#ffc394')
        image.save(sequence/f'f_{k:05d}.png')
    panel=Image.new('RGB',(1520,1668),'#101923')
    for row,k in enumerate((0,12,24)):
        panel.paste(Image.open(sequence/f'f_{k:05d}.png'),(0,row*556))
    panel.save(folder/'MINI_VIZ.png')
    import subprocess
    movie=folder/'LOCAL_SLOW_MOTION.mp4'
    subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-framerate','12.5','-i',str(sequence/'f_%05d.png'),
        '-vf','drawtext=fontfile='+font+':text=7.68x moving samples - final sample held one frame:fontsize=17:fontcolor=white:x=16:y=540',
        '-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(movie)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]))
    subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True)
    publish(folder/'REVIEW_RECEIPT.json',dict(status='reported',movie_sha256=sha(movie),
        image_sha256=sha(folder/'MINI_VIZ.png'),ffprobe=probe,full_decode_errors=0,
        visual_review_pending=True,performance_accepted=False,scope='Local smooth-context diagnostic only'))
    print('SMOOTH_CONTEXT_ACTUAL_REVIEW_READY',flush=True)


if __name__=='__main__':main()
