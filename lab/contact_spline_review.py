"""Render matched actual native contact-spline mesh and a diagnostic film.

Runs only after independent local motion/geometry gain; never swaps a production
preview. The two conditions retain camera, anatomy, original physical time and
body/root. Slow-motion is labelled, and source joins remain openly unaccepted.
"""
import copy,json,os,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from blockout.rig.contact_spline import ContactJointSpline
from blockout.rig.hand import HandRig
from lab.contact_spline_trial import FOLDER_OUT,seeds,bass_path,at,skin_command
from lab.free_thumb_transfer import SOURCE
from lab.free_thumb_review import camera,render
from lab.coordinated_free_review import run,PYTHON
from lab.native_joint_path_trial import publish,sha


def main():
    motion=json.loads((FOLDER_OUT/'MATCHED_MOTION.json').read_text())
    if not motion['local_gain_without_regression']:
        raise ValueError('No independently measured local gain; not rendering a playing claim')
    order=json.loads((FOLDER_OUT/'DIGIT_ORDER_DIAGNOSTIC.json').read_text())
    if order['minimum_adjacent_centroid_gap_mm']<=0:
        raise ValueError('Digit order failed; no natural-playing review claim')
    source=json.loads(SOURCE.read_text());rig=HandRig('L');restored=seeds(source)
    paths=sorted(FOLDER_OUT.glob('constrained*.PATH.json'));pathfile=paths[-1]
    path=ContactJointSpline.from_descriptor(json.loads(pathfile.read_text()))
    folder=FOLDER_OUT/'actual';folder.mkdir(exist_ok=True)
    animation=copy.deepcopy(source);animation.pop('qa',None);animation['frames']=[]
    mapping=[]
    for index,t in enumerate(np.linspace(path.begin,path.end,25)):
        for kind in ('accepted_linear','optimized_total'):
            frame=bass_path(source,restored,float(t)) if kind=='accepted_linear' else at(source,rig,restored,path,float(t))
            # Derive only key travel, not a full audit (the latter is independent).
            # Commands come from the same moving skin, not independent key
            # interpolation; geometry is independently audited on Blender exports.
            frame,_=skin_command(source,frame,'L')
            animation['frames'].append(frame)
            mapping.append(dict(index=len(animation['frames'])-1,time=float(t),kind=kind))
    animation['review_scope']=dict(status='reported',performance_accepted=False,
        external_source_joins_accepted=False,full_material_motion_C2=False,
        display_sampling_only=True,source_physical_duration_seconds=path.end-path.begin)
    animation=camera(animation,[-.155,-.003,.038],.78,65)
    animfile=folder/'display.anim.json';publish(animfile,animation)
    publish(folder/'DISPLAY_MAP.json',mapping)
    selected=[0,1,6,7,12,13,24,25,36,37,48,49]
    parity=folder/'PARITY.json'
    run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1',
         '-P','lab/skin_parity.py','--',str(animfile),str(parity),'--frames',','.join(map(str,selected)),
         '--levels','2'],folder/'EXPORT.log')
    run([PYTHON,'lab/skin_parity_check.py',str(parity)],folder/'PARITY_CHECK.log')
    code=run([PYTHON,'lab/contact_window_rendered_audit.py',str(folder),'--source',str(SOURCE),
              '--animation',str(animfile),'--parity',str(parity),'--side','L',
              '--release-source-ownership','--out',str(folder/'ACTUAL.json')],folder/'ACTUAL.log',(0,2))
    # Two-hand context at boundary poses and midpoint only; the independent
    # complete LH analytical path remains audited at all 49 matched sites.
    context_selected=[0,1,24,25,48,49]
    run([PYTHON,'lab/surface_contact_context.py',str(folder),'--frames',','.join(map(str,context_selected)),
         '--parity','PARITY.json','--output','CONTEXT.json'],folder/'CONTEXT.log')
    actual=json.loads((folder/'ACTUAL.json').read_text());rows={r['frame']:r for r in actual['records']}
    actual_candidate_clear=all(rows[i]['sampled_action_clear'] for i in selected if i%2)
    context=json.loads((folder/'CONTEXT.json').read_text())
    publish(folder/'ACTUAL_RECEIPT.json',dict(status='reported',actual_audit_exit=code,
        candidate_actual_clear=actual_candidate_clear,actual_source_clear=[rows[i]['sampled_action_clear'] for i in selected if not i%2],
        candidate_actual_rows_clear=[rows[i]['sampled_action_clear'] for i in selected if i%2],
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (SOURCE,animfile,pathfile,parity,
            folder/'ACTUAL.json',folder/'CONTEXT.json',FOLDER_OUT/'MATCHED_MOTION.json')},
        external_source_joins_accepted=False,performance_accepted=False))
    if not actual_candidate_clear:raise ValueError('Actual Blender mesh rejected; no motion preview claim')
    render(animfile,folder/'renders',list(range(50)),'760x460')
    fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    title=ImageFont.truetype(fontpath,24);label=ImageFont.truetype(fontpath,19);small=ImageFont.truetype(fontpath,17)
    panel=Image.new('RGB',(1520,1880),'#101923');draw=ImageDraw.Draw(panel)
    draw.text((18,12),'TOTAL-JOINT CONTACT SPLINE | exact original held bass | .7284 anatomy',font=title,fill='white')
    for col,text in enumerate(('Accepted linear contact path','Optimized total joint path')):
        draw.text((col*760+16,52),text,font=label,fill='#b8d4e8')
    for row,pair in enumerate(((0,1),(12,13),(24,25))):
        for col,index in enumerate(pair):
            y=86+row*540;x=col*760
            panel.paste(Image.open(folder/'renders'/f'f_{index:05d}.png').convert('RGB'),(x,y))
            item=rows[index]
            draw.text((x+12,y+464),f"source {source['start']+mapping[index]['time']:.5f}s | clear {item['sampled_action_clear']}",font=small,fill='white')
            draw.text((x+12,y+490),f"self intersections {item['self_intersections']} | instrument {item['instrument']['maximum_penetration_mm']:.3f} mm",font=small,fill='#aec7db')
    draw.text((16,1740),'Actual Blender meshes; local static/off-grid + motion evidence, NOT full natural-playing acceptance.',font=label,fill='#ffbf92')
    draw.text((16,1775),'External joins still unaccepted. Wrist/root copied from source; full material motion is not C2.',font=label,fill='#ffbf92')
    draw.text((16,1810),'Optimize total poses within 1 degree; no stretching, camera change, retiming or dropped original note.',font=label,fill='#b8d4e8')
    image=folder/'MINI_VIZ.png'
    if image.exists():raise FileExistsError(image)
    panel.save(image)
    sequence=folder/'paired_sequence';sequence.mkdir(exist_ok=True)
    for k in range(25):
        frame=Image.new('RGB',(1520,556),'#101923');d=ImageDraw.Draw(frame)
        d.text((16,8),'Local bass diagnostic: accepted linear (left) / total-joint spline (right)',font=title,fill='white')
        for col,index in enumerate((2*k,2*k+1)):
            frame.paste(Image.open(folder/'renders'/f'f_{index:05d}.png').convert('RGB'),(col*760,48))
        d.text((16,516),'Fixed source wrist, note and clock. Local 0.25s only. External joins and full performance unaccepted.',font=small,fill='#ffbf92')
        frame.save(sequence/f'f_{k:05d}.png')
    movie=folder/'LOCAL_SLOW_MOTION.mp4'
    # 24 moving intervals span .25 source seconds, so source sampling is 96Hz.
    # At 12.5 display fps the moving intervals slow by 7.68x, not 8x.
    caption=folder/'slow-caption.txt';caption.write_text('7.68x moving-sample slow diagnostic | final sample held 1 frame | local bass only')
    vf='drawtext=fontfile='+fontpath+':textfile='+str(caption)+':fontsize=17:fontcolor=white:x=16:y=532'
    subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-framerate','12.5','-i',str(sequence/'f_%05d.png'),
                    '-vf',vf,'-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(movie)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]))
    stream=probe['streams'][0]
    if stream['nb_read_frames']!='25' or stream['width']!=1520 or stream['height']!=556:
        raise ValueError('Unexpected exported film dimensions/frame count')
    subprocess.run(['ffmpeg','-v','error','-nostdin','-i',str(movie),'-f','null','-'],check=True)
    publish(folder/'REVIEW_RECEIPT.json',dict(status='reported',image_sha256=sha(image),video_sha256=sha(movie),
        ffprobe=probe,full_decode_errors=0,actual_candidate_clear=actual_candidate_clear,
        visual_review_pending=True,scope='25 sampled paired diagnostic frames, 7.68x moving-sample slow review; no audio/performance/whole-passage claim',
        performance_accepted=False))
    print('ACTUAL_LOCAL_CONTACT_SPLINE_REVIEW_READY',flush=True)


if __name__=='__main__':main()
