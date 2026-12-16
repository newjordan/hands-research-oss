"""Sample a true native-pose bridge between independently checked skin witnesses.

No source gate is changed. This is a diagnostic, not a promoted trajectory. All
sampled duties are evaluated from immutable original ownership, and actual skin
must derive key travel. Endpoints do not imply intermediate feasibility.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np
from blockout.contact import smooth01
from blockout.skin import Skin
from blockout.rig.motion import interpolate_complete_frame
from blockout.rig.skin_contact import continuous_elbow, pose_vector
from blockout.mesh_self import quad_self_intersections
from lab.piano_random_probe import piano
from lab.piano_phase_skin_refit import duties, evaluate
from lab.piano_phase_boundary_audit import boundary_certificate
from lab.short_hand_continuous_skin_repair import surface_geometry


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--first',type=Path,required=True)
    p.add_argument('--second',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--start-frame',type=int,default=16)
    p.add_argument('--end-frame',type=int,default=19)
    p.add_argument('--samples',type=int,default=9)
    p.add_argument('--phase',choices=('cubic','quintic'),default='cubic')
    a=p.parse_args()
    if a.samples<3 or not 0 <= a.start_frame < a.end_frame:
        raise ValueError('Positive interval and at least 3 samples required')
    a.out.mkdir(parents=True,exist_ok=False)
    blobs={n:p.read_bytes() for n,p in [('source',a.source),('first',a.first),('second',a.second)]}
    src,aa,bb=[json.loads(blobs[n]) for n in ('source','first','second')]
    for x in (aa,bb):
        if x['key_action_ledger']!=src['key_action_ledger'] or x['start']!=src['start']:
            raise ValueError('Endpoint source duties differ')
        if any(x.get(k)!=src.get(k) for k in ('hand_scale','hand_model_id','keyboard','fps')):
            raise ValueError('Endpoint geometry/model/clock differs')
    first=aa['frames'][a.start_frame];second=bb['frames'][a.end_frame]
    rigs={s:piano._rig(s) for s in first['hands']}
    dt=second['t']-first['t'];rig=rigs['R']
    if not np.isfinite(dt) or dt<=0:
        raise ValueError('Finite positive source-time interval required')
    q0=pose_vector(rig,first['hands']['R'])[6:];q1=pose_vector(rig,second['hands']['R'])[6:]
    # blockout.contact.smooth01 is CUBIC (3u²-2u³): peak derivative 1.5.
    # Quintic phase is rest-to-rest C2; source entry/exit joins remain unverified.
    factor=1.875 if a.phase=='quintic' else 1.5
    peak_joint_speed=float(np.max(abs(q1-q0))/dt*factor)
    skin=Skin('R',scale=src['hand_scale']);surface,distal=surface_geometry(skin)
    rows=[];frames=[]
    absolute_start=src['start']+first['t']
    absolute_end=src['start']+second['t']
    boundary=boundary_certificate(src['key_action_ledger']['records'], absolute_start,
                                  absolute_end, side='R')
    times=set(float(absolute_start+u*dt) for u in np.linspace(0,1,a.samples))
    for event in boundary['boundaries']:
        times.update(t for t in (event['time']-1e-5,event['time'],event['time']+1e-5)
                     if absolute_start <= t <= absolute_end)
    for time in sorted(times):
        u=float(np.clip((time-absolute_start)/dt,0.,1.))
        phase=float(u*u*u*(10.-15.*u+6.*u*u)) if a.phase=='quintic' else smooth01(float(u))
        frame=interpolate_complete_frame(first,second,phase,rigs)
        frame['t']=float(first['t']+u*dt)
        h=frame['hands']['R'];h['elbow']=continuous_elbow(frame['body']['shoulders']['R'],h['wrist'],h['elbow']).tolist()
        frame['body']['elbows']['R']=h['elbow']
        action=evaluate(src,frame,'R',h,skin,surface,distal)
        vertices=surface[0]@skin.from_frame(h)
        ss=quad_self_intersections(vertices,surface[1])
        required=duties(src,time,'R')
        held_ok=all(any(r['digit']==f+1 and r['pitch']==pitch and r['supported'] and r['depth']>=.8 for r in action['per_digit']) for f,pitch in required)
        expected={p for _,p in required}
        unintended={p:d for p,d in action['actions'].items() if int(p) not in expected and d>=.5}
        row=dict(fraction=float(u),score_time=time,required=[[f+1,p] for f,p in required],
                 action=action,self_crossings=ss['unexpected_surface_intersections'],
                 self_clear=ss['surface_intersection_clear'],held_ok=held_ok,
                 unintended_half_travel_keys=unintended)
        rows.append(row);frame['keys']=action['actions'];frames.append(frame)
        print('BRIDGE_SAMPLE',json.dumps({k:v for k,v in row.items() if k!='action'}),flush=True)
        with (a.out/f'sample_{len(rows)-1}.json').open('x') as f:json.dump(row,f,indent=2)
    report=dict(status='reported',input_sha256={n:hashlib.sha256(b).hexdigest() for n,b in blobs.items()},
                interval_s=dt,phase=a.phase,peak_joint_speed_rad_s=peak_joint_speed,
                quintic_peak_joint_accel_rad_s2=float(np.max(abs(q1-q0))/dt**2*10/np.sqrt(3)) if a.phase=='quintic' else None,
                quintic_peak_joint_jerk_rad_s3=float(np.max(abs(q1-q0))/dt**3*60) if a.phase=='quintic' else None,
                speed_bound_rad_s=piano.JOINT_SPEED_MAX,rows=rows,
                sampled_hold_contact=all(r['held_ok'] for r in rows),
                sampled_self_clear=all(r['self_clear'] for r in rows),
                sampled_instrument_clear=all(r['action']['achieved_scene']['triangle_box_pairs']==0 for r in rows),
                sampled_no_unintended_half_travel_keys=all(not r['unintended_half_travel_keys'] for r in rows),
                source_predicate_boundary_certificate=boundary,
                continuous_clearance_proven=False,source_joins_validated=False,naturalness_reviewed=False,promoted=False)
    out=copy.deepcopy(src);out['frames']=frames
    # These are nonuniform phase-spaced diagnostic snapshots, NOT an exportable
    # performance movie with a changed musical clock.
    out['diagnostic_only']='Source-time samples including duty boundaries; do not encode at original fps'
    with (a.out/'samples.anim.json').open('x') as f:json.dump(out,f)
    with (a.out/'RESULT.json').open('x') as f:json.dump(report,f,indent=2)
    print('BRIDGE_AUDIT_REPORTED',json.dumps({k:v for k,v in report.items() if k!='rows'}),flush=True)


if __name__=='__main__':main()
