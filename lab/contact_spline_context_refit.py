"""Refit native fingers against the smooth original wrist/arm context.

The failed interpolation-only version is retained unchanged; tighter physical
contact constraints here are new, not relabelled failures. No production change.
"""
import json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.contact_spline_context_trial import make_context,frame_at
from lab.contact_spline_trial import (SOURCE,FOLDER_OUT,seeds,sites,MaterialSlacks,
                                    paired_evaluate,energies)
from lab.native_joint_path_trial import publish,sha
from blockout.rig.contact_spline import ContactJointSpline,fit_contact_spline
from blockout.performer import UPPER_ARM,FOREARM
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import multiprocessing

OUT=ROOT/'artifacts/realism/contact_context_spline_20261014_v2'
STATE=None


def audit_task(task):
    source,context,path=STATE
    i,u,t=task
    frame,record=paired_evaluate(source,frame_at(source,context,path,t),'L')
    h=frame['hands']['L'];e=np.array(h['elbow']);s=np.array(frame['body']['shoulders']['L']);w=np.array(h['root']['pos'])
    record['arm_length_error_mm']=1000*max(abs(np.linalg.norm(e-s)-UPPER_ARM),abs(np.linalg.norm(w-e)-FOREARM))
    print('REFIT_CONTEXT_SITE',i,u,record['geometric_and_duty_pass'],flush=True)
    return dict(site=i,fraction=u,t=t,**record)


def main():
    global STATE
    source=json.loads(SOURCE.read_text());context=make_context(source)
    restored=seeds(source);rig=context.rigs['L']
    from blockout.rig.coordinated_free_path import joint_vector
    times=np.array([source['frames'][i]['t'] for i in sites()])
    values=np.array([joint_vector(rig,restored[i]['hands']['L']) for i in sites()])
    initialfile=FOLDER_OUT/'constrained0.PATH.json'
    initial=ContactJointSpline.from_descriptor(json.loads(initialfile.read_text()))
    prior=ROOT/'artifacts/realism/contact_context_spline_20261014_v1/AUDIT.json'
    audit=json.loads(prior.read_text())
    OUT.mkdir(parents=True,exist_ok=True)
    publish(OUT/'PROTOCOL.json',dict(status='reported',schema='smooth-context-contact-refit/v1',
        source_sha256=sha(SOURCE),initial_joint_path_sha256=sha(initialfile),prior_failed_audit_sha256=sha(prior),
        source_native_context_exact=True,off_grid_context_changed=True,trust_degrees=1.,
        code_sha256={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__),ROOT/'blockout/rig/source_context_spline.py',
            ROOT/'blockout/rig/contact_spline.py',ROOT/'lab/contact_spline_trial.py')},
        scope='Context spline and joint spline must be evaluated together; skin-derived original bass action',
        external_joins_accepted=False,performance_accepted=False,default_changed=False))
    collocation=np.array([r['t'] for r in audit['records']])
    oracle=MaterialSlacks(source,rig,restored,frame_factory=context.at)
    oracle.configure(initial,collocation,audit['records'])
    iteration=[0]
    def progress(objective,minimum):
        iteration[0]+=1
        if iteration[0]%5==0:print('REFIT_PROGRESS',iteration[0],objective,minimum,flush=True)
    try:
        path,report=fit_contact_spline(times,values,rig.lo,rig.hi,deviation_rad=np.deg2rad(1.),
            slacks=oracle,collocation_times=collocation,iterations=180,initial_path=initial,progress=progress)
    except ValueError as error:
        publish(OUT/'REJECTED.json',dict(status='failed',error=str(error),performance_accepted=False))
        raise
    publish(OUT/'PATH.json',path.descriptor())
    publish(OUT/'OPTIMIZATION.json',dict(status='reported',optimization=report,energy=energies(path),performance_accepted=False))
    STATE=(source,context,path)
    tasks=[(i,u,float(source['frames'][i]['t'])+u/24.) for i in sites()
           for u in ((0.,.125,.25,.375,.5,.625,.75,.875) if i<70 else (0.,))]
    with ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('fork')) as pool:
        records=list(pool.map(audit_task,tasks))
    passes=sum(r['geometric_and_duty_pass'] for r in records)
    publish(OUT/'AUDIT.json',dict(status='reported',sites=len(records),geometry_and_duty_passes=passes,
        records=records,performance_accepted=False,continuous_clearance_certified=False))
    print('CONTEXT_REFIT_RESULT',passes,len(records),flush=True)


if __name__=='__main__':main()
