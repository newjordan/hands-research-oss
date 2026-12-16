"""Native-preserving smooth-context diagnostic with unchanged joint trajectory.

Root, arm and body off-grid motion deliberately changes. All original native
context positions remain exact. New contact must pass independent full skin.
"""
import copy
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.contact_spline_trial import (SOURCE,FOLDER_OUT,seeds,hand_from_vector,
                                    skin_command,paired_evaluate,sites)
from lab.native_joint_path_trial import publish,sha
from lab.contact_spline_compare import rms_difference
from blockout.rig.source_context_spline import SourceContextSpline
from blockout.rig.contact_spline import ContactJointSpline
from blockout.rig.hand import HandRig
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.performer import UPPER_ARM,FOREARM
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import multiprocessing

OUT=ROOT/'artifacts/realism/contact_context_spline_20261014_v1'
STATE=None


def make_context(source):
    return SourceContextSpline(source['frames'][60:75],{s:HandRig(s) for s in 'LR'})


def frame_at(source,context,path,t):
    frame=context.at(t)
    frame['hands']['L']=hand_from_vector(context.rigs['L'],frame['hands']['L'],path.at(t))
    return frame


def one(task):
    source,context,path=STATE
    site,fraction,t=task
    frame,record=paired_evaluate(source,frame_at(source,context,path,t),'L')
    hand=frame['hands']['L'];shoulder=np.array(frame['body']['shoulders']['L'])
    elbow=np.array(hand['elbow']);wrist=np.array(hand['root']['pos'])
    record['arm_length_error_mm']=1000*max(abs(np.linalg.norm(shoulder-elbow)-UPPER_ARM),
                                        abs(np.linalg.norm(wrist-elbow)-FOREARM))
    print('CONTEXT_SITE',site,fraction,record['geometric_and_duty_pass'],flush=True)
    return dict(site=site,fraction=fraction,t=t,**record)


def main():
    global STATE
    source=json.loads(SOURCE.read_text());context=make_context(source)
    pathfile=FOLDER_OUT/'constrained0.PATH.json'
    path=ContactJointSpline.from_descriptor(json.loads(pathfile.read_text()))
    OUT.mkdir(parents=True,exist_ok=True)
    publish(OUT/'PROTOCOL.json',dict(status='reported',schema='smooth-context-local/v1',
        source_sha256=sha(SOURCE),joint_path_sha256=sha(pathfile),
        code_sha256={str(p.relative_to(ROOT)):sha(p) for p in
                     (Path(__file__),ROOT/'blockout/rig/source_context_spline.py')},
        source_context_native_sites=list(range(60,75)),audit_sites=list(range(64,71)),
        native_context_exact=True,off_grid_context_changed=True,joint_path_unchanged=True,
        scope='Interpolation-only context repair; contact and material checks still required',
        external_joins_accepted=False,performance_accepted=False,default_changed=False))
    times=np.linspace(path.begin,path.end,241)
    skin=Skin('L',scale=.7284);op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    weights=op@skin.weights;ids=np.flatnonzero(weights[:,skin.bone_index['finger5-3']]>.2)
    v=[];native_exact=True;maximum_root_change=0.
    from lab.contact_spline_trial import at
    restored=seeds(source)
    for t in times:
        frame=frame_at(source,context,path,float(t))
        old=at(source,context.rigs['L'],restored,path,float(t))
        v.append(op@skin.from_frame(frame['hands']['L']))
        maximum_root_change=max(maximum_root_change,np.linalg.norm(
            np.array(frame['hands']['L']['root']['pos'])-old['hands']['L']['root']['pos']))
    for i in range(60,75):
        native_exact &= context.at(source['frames'][i]['t']) == source['frames'][i]
    values=np.array(v)*1000
    publish(OUT/'MATERIAL_MOTION.json',dict(status='reported',native_context_exact=bool(native_exact),
        off_grid_context_changed=True,maximum_root_change_mm=float(maximum_root_change*1000),
        whole_skin=rms_difference(values,times),distal_bass=rms_difference(values[:,ids],times),
        grid_hz=960.,sites=241,scope='Sampled finite differences, not continuous clearance',
        performance_accepted=False))
    STATE=(source,context,path)
    tasks=[(i,u,float(source['frames'][i]['t'])+u/24.) for i in sites()
           for u in ((0.,.125,.25,.375,.5,.625,.75,.875) if i<70 else (0.,))]
    with ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('fork')) as pool:
        records=list(pool.map(one,tasks))
    passes=sum(r['geometric_and_duty_pass'] for r in records)
    publish(OUT/'AUDIT.json',dict(status='reported',sites=len(records),geometry_and_duty_passes=passes,
        maximum_arm_length_error_mm=max(r['arm_length_error_mm'] for r in records),records=records,
        continuous_clearance_certified=False,performance_accepted=False))
    print('SMOOTH_CONTEXT_RESULT',passes,len(records),flush=True)


if __name__=='__main__':main()
