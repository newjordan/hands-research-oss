"""Matched front-key placement review, never a performance acceptance shortcut."""
import argparse
import copy
import json
import subprocess
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image,ImageDraw
from lab.normal_hand_delivery import environment,save,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--before',type=Path,required=True)
    p.add_argument('--after',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--movie',action='store_true')
    args=p.parse_args()
    paths=[args.before.resolve(),args.after.resolve()]
    animations=[json.loads(path.read_text()) for path in paths]
    old,new=animations
    if any(a.get('hand_model_id')!='short-fingers-v1' for a in animations):
        raise ValueError('Both reviews must use the current shortened-finger hand')
    if (old['keyboard']!=new['keyboard'] or old['fps']!=new['fps']
            or len(old['frames'])!=len(new['frames']) or old['start']!=new['start']):
        raise ValueError('Matched geometry and timeline required')
    if old['hand_scale']!=new['hand_scale'] or new['hand_scale']!=.7284:
        raise ValueError('No model rescaling allowed')
    directory=args.out.resolve();directory.mkdir(parents=True,exist_ok=True)
    # Union of both complete hand paths determines ONE camera for both versions.
    x=np.array([point[0] for a in animations for f in a['frames']
        for h in f['hands'].values() for chain in h['fingers'] for point in chain])
    centre=float((x.min()+x.max())/2)
    width=max(.65,float(x.max()-x.min())+.14)
    sample_indices=sorted(set([0,18,26,45,67,88,len(new['frames'])-1]))
    sample_indices=[i for i in sample_indices if i<len(new['frames'])]
    pose_metrics={}
    for label,a,path in zip(('before','after'),animations,paths):
        pose_metrics[label]={side:dict(root_y_mm=[float(f['hands'][side]['root']['pos'][1]*1000) for f in a['frames']],
            assigned_pad_y_mm=[float(h['pads'][i][1]*1000) for f in a['frames']
                for h in [f['hands'][side]] for i,key in enumerate(h['assigned_keys']) if key is not None]) for side in ('L','R')}
        for view in ('overhead','oblique'):
            reviewed=copy.deepcopy(a)
            cam=(dict(pos=[centre,.0,1.5],look=[centre,.0,0.],up=[0,1,0],lens=65)
                 if view=='overhead' else dict(pos=[centre,-.48,.32],look=[centre,.005,.015],up=[0,0,1],lens=65))
            for frame in reviewed['frames']:frame['cam']={**cam,'hide_head':True,'hide_body':True}
            reviewed['performance_accepted']=False
            camera_path=directory/f'{label}_{view}.anim.json';save(camera_path,reviewed)
            target=directory/f'{label}_{view}'
            cmd=['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1',
                '-P','blockout/blender_piano.py','--',str(camera_path),str(target),'--res','960x540',
                '--view','edit','--projection','ortho','--ortho-size',str(width),'--hide','body']
            if not(args.movie and view=='overhead'):
                cmd+=['--frames',','.join(map(str,sample_indices))]
            with (directory/f'{label}_{view}.log').open('w') as log:
                subprocess.run(cmd,cwd=ROOT,env=environment(),stdout=log,stderr=subprocess.STDOUT,check=True)
    panel=Image.new('RGB',(960*len(sample_indices),540*2+48),'#14202d');draw=ImageDraw.Draw(panel)
    for col,index in enumerate(sample_indices):
        for row,label in enumerate(('before','after')):
            panel.paste(Image.open(directory/f'{label}_overhead'/f'f_{index:05d}.png').convert('RGB'),(960*col,24+540*row))
        draw.text((960*col+16,8),f'Native frame {index}; same camera / same .7284 short hand',fill='white')
    draw.text((16,24+540*2+8),'TOP: prior deep calibration   BOTTOM: front-region native solve. Diagnostic, not accepted performance.',fill='white')
    panel.save(directory/'MATCHED_OVERHEAD.png')
    panel.resize((1440,int(panel.height*1440/panel.width))).save(directory/'MATCHED_OVERHEAD_small.jpg',quality=93)
    if args.movie:
        movie=directory/'FRONT_KEYS_REVIEW.mp4'
        audio=ROOT/'artifacts/realism/performance_source_v19/ks.wav'
        duration=len(new['frames'])/new['fps']
        cmd=['ffmpeg','-v','error','-nostdin','-y','-framerate',str(new['fps']),'-i',str(directory/'before_overhead/f_%05d.png'),
            '-framerate',str(new['fps']),'-i',str(directory/'after_overhead/f_%05d.png'),
            '-ss',str(new['start']),'-t',str(duration),'-i',str(audio),'-filter_complex','[0:v][1:v]vstack=inputs=2,drawtext=text=PRIOR DEEP CALIBRATION:x=16:y=16:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.7,drawtext=text=FORWARD KEYS - REVISED PHYSICAL GATES:x=16:y=556:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.7,drawtext=text=DIAGNOSTIC - NOT ACCEPTED PLAYING:x=16:y=1042:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.7[v]',
            '-map','[v]','-map','2:a:0','-t',str(duration),'-c:v','libx264','-threads','2','-crf','19',
            '-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(movie)]
        subprocess.run(cmd,check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]))
        video=next(s for s in probe['streams'] if s['codec_type']=='video')
        assert int(video['nb_read_frames'])==len(new['frames'])
        assert (video['width'],video['height'])==(960,1080)
        assert video['avg_frame_rate']=='24/1'
        assert abs(float(probe['format']['duration'])-duration)<.1
        decoded=subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],capture_output=True,text=True)
        if decoded.returncode or decoded.stderr:raise ValueError('Export decode failed: '+decoded.stderr)
        save(directory/'VIDEO_RECEIPT.json',dict(movie_sha256=sha(movie),audio_sha256=sha(audio),source_audio_offset_seconds=new['start'],
            duration_seconds=duration,ffprobe=probe,full_decode_errors=0,performance_accepted=False))
    save(directory/'PLACEMENT_MEASUREMENTS.json',dict(source_sha256={str(p):sha(p) for p in paths},
        matched_camera=True,hand_scale=.7284,geometry_resized=False,pose_metrics=pose_metrics,
        metric_scope='FK root and assigned internal pad depth; NOT actual skin support',
        physical_release_plan_changed=old['physical_key_plan']!=new['physical_key_plan'],
        comparison_scope='Placement AND revised capture evidence; not a depth-only causal ablation',
        performance_accepted=False))
    print('MATCHED_FRONT_KEY_REVIEW_READY',directory,flush=True)


if __name__=='__main__':main()
