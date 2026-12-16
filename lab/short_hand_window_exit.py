"""Inspect cropped-window exterior without weakening its sampled acceptance gates."""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[n]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import pose_vector
from blockout.rig.motion import interpolate_complete_frame,rotation_angle,bend_plane_angle
from blockout.skin import Skin
from lab.short_hand_feasibility_trial import SOURCE
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_playing_audit import evaluate_vertices
from lab.short_hand_paired_window import interhand
from lab.native_joint_path_trial import publish,sha


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();directory=args.directory.resolve();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    animation=json.loads((directory/'display.anim.json').read_text());view=json.loads((directory/'duty_source.anim.json').read_text());source=json.loads((SOURCE/'performance.anim.json').read_text())
    first=animation['frames'][-1];index=next(i for i,f in enumerate(source['frames']) if f['t']==first['t'])
    if index+1>=len(source['frames']):raise ValueError('No unchanged following frame available')
    second=source['frames'][index+1];dt=second['t']-first['t']
    rigs={s:HandRig(s) for s in 'LR'};skins={s:Skin(s,scale=.7284) for s in 'LR'};surfaces={s:surface_geometry(skins[s])[0] for s in 'LR'}
    rates={}
    for s in 'LR':
        a,b=first['hands'][s],second['hands'][s];joint=float(np.max(np.abs(pose_vector(rigs[s],a)[6:]-pose_vector(rigs[s],b)[6:]))/dt);wrist=float(np.linalg.norm(np.array(a['root']['pos'])-b['root']['pos'])/dt);rotation=rotation_angle(a['root']['rot'],b['root']['rot'])/dt;elbow=bend_plane_angle(first['body']['shoulders'][s],a['root']['pos'],a['elbow'],b['elbow'])/dt
        rates[s]=dict(joint_rad_s=joint,wrist_m_s=wrist,rotation_rad_s=rotation,elbow_rad_s=elbow,clear=bool(joint<=12 and wrist<=.8 and rotation<=4 and elbow<=4))
    rows=[]
    for fraction in np.linspace(0,1,5):
        frame=interpolate_complete_frame(first,second,float(fraction),rigs);vertices={s:surfaces[s][0]@skins[s].from_frame(frame['hands'][s]) for s in 'LR'};hands={s:evaluate_vertices(view,frame,s,vertices[s],skins[s],surfaces[s]) for s in 'LR'};cross=interhand(vertices,surfaces)
        rows.append(dict(fraction=float(fraction),t=frame['t'],hands=hands,interhand=cross))
        print(json.dumps(dict(fraction=float(fraction),geometry={s:h['geometry_clear'] for s,h in hands.items()},eligible={s:h['eligible'] for s,h in hands.items()},duty_clear={s:h['sampled_action_clear'] for s,h in hands.items()})),flush=True)
    inputs={str(f.relative_to(ROOT)):sha(f) for f in (Path(__file__),directory/'display.anim.json',directory/'duty_source.anim.json',SOURCE/'performance.anim.json')}
    publish(out,dict(schema='short-hand-cropped-exit/v1',status='reported',input_sha256=inputs,repaired_last_frame=index,unchanged_following_frame=index+1,rates=rates,records=rows,pre_crop_available=False,exterior_exit_validated=False,performance_accepted=False,rig_promoted=False))
    print('EXIT_MEASUREMENTS_REPORTED; PERFORMANCE_NOT_ACCEPTED',flush=True)

if __name__=='__main__':main()
