"""Independent complete-skin sampling of a saved native polynomial preparation.

No optimizer residual/collocation result admits a pose. Evaluates both diagonals
of the complete L2 skin, all nearby key actions, self contact and native bounds.
Finite samples do not prove continuous clearance or validate source insertion.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from blockout.skin import Skin
from blockout.skin_contacts import triangle_key_support
from blockout.piano_geometry import scene_from_animation
from blockout.mesh_self import quad_self_intersections
from blockout.performer import UPPER_ARM, FOREARM
from blockout.rig.pose_io import require_current_hand_model, animation_hand_scale
from blockout.rig.skin_contact import pose_vector
from lab.piano_phase_skin_refit import evaluate, duties
from lab.piano_phase_boundary_audit import boundary_certificate
from lab.short_hand_continuous_skin_repair import surface_geometry


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trial',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--samples',type=int,default=65)
    a=p.parse_args()
    if a.samples<3:p.error('At least three samples required')
    a.out.mkdir(parents=True,exist_ok=False)
    paths={k:a.trial/n for k,n in [('curve','curve.json'),('solver','solver.py'),('result','RESULT.json')]}
    blobs={k:v.read_bytes() for k,v in paths.items()}
    data=json.loads(blobs['curve']); fit=json.loads(blobs['result'])
    if hashlib.sha256(blobs['curve']).hexdigest()!=fit['curve_sha256']:
        raise ValueError('Saved curve digest mismatch')
    originals={k:Path(fit['input_paths'][k]).read_bytes() for k in ('source','first','second')}
    for k,b in originals.items():
        if hashlib.sha256(b).hexdigest()!=fit['input_sha256'][k]:raise ValueError('Endpoint/source digest mismatch: '+k)
    if data['source']!=json.loads(originals['source']):raise ValueError('Embedded source differs')
    for k in ('first','second'):
        expected=json.loads(originals[k])['frames'][fit['cli'][k+'_index']]
        if data[k]!=expected:raise ValueError('Embedded endpoint differs: '+k)
    if hashlib.sha256(blobs['solver']).hexdigest()!=fit['input_sha256']['solver']:
        raise ValueError('Saved solver digest mismatch')
    spec=importlib.util.spec_from_file_location('pinned_preparation_curve',paths['solver'])
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    src=data['source'];require_current_hand_model(src)
    curve=module.Curve(src,data['first'],data['second'])
    controls=np.asarray(data['controls'],float)
    shape=getattr(module,'CONTROL_SHAPE',(3,4))
    if controls.shape!=shape or not np.isfinite(controls).all():raise ValueError('Invalid controls')
    if not np.array_equal(controls,np.asarray(fit['controls'])):raise ValueError('Controls differ')
    skin=Skin('R',scale=animation_hand_scale(src));surface,distal=surface_geometry(skin)
    lo=src['start']+curve.first['t'];hi=src['start']+curve.second['t']
    boundary=boundary_certificate(src['key_action_ledger']['records'],lo,hi,side='R')
    times=set(float(lo+u*curve.duration) for u in np.linspace(0,1,a.samples))
    for b in boundary['boundaries']:
        times.update(t for t in (b['time']-1e-5,b['time'],b['time']+1e-5) if lo<=t<=hi)
    rows=[];frames=[]
    for time in sorted(times):
        u=float(np.clip((time-lo)/curve.duration,0.,1.))
        frame=curve.frame(u,controls);hand=frame['hands']['R']
        action=evaluate(src,frame,'R',hand,skin,surface,distal)
        vertices=surface[0]@skin.from_frame(hand)
        ss=quad_self_intersections(vertices,surface[1])
        required=duties(src,time,'R');expected={p for _,p in required}
        achieved=scene_from_animation(src,dict(frame,keys=action['actions']))
        support=[]
        for digit,pitch in required:
            ids,tris=distal[digit+1]
            witness=triangle_key_support(vertices[ids],tris,np.arange(len(ids)),pitch,achieved)
            support.append(dict(digit=digit+1,pitch=pitch,depth=action['actions'].get(str(pitch),0.),**witness))
        held=all(r['supported'] and r['depth']>=.8 for r in support)
        wrong={p:d for p,d in action['actions'].items() if int(p) not in expected and d>=.5}
        q=pose_vector(curve.rig,hand)[6:]
        excess=float(np.maximum(np.maximum(curve.rig.lo-q,q-curve.rig.hi),0.).max())
        shoulder=np.asarray(frame['body']['shoulders']['R']);elbow=np.asarray(hand['elbow']);wrist=np.asarray(hand['wrist'])
        armerr=float(max(abs(np.linalg.norm(elbow-shoulder)-UPPER_ARM),abs(np.linalg.norm(wrist-elbow)-FOREARM))*1000)
        gates=dict(held=held,no_unintended_half_travel=not wrong,
                   instrument_triangle_clear=action['achieved_scene']['triangle_box_pairs']==0,
                   penetration_below_0_01mm=action['achieved_scene']['max_penetration_mm']<=.01,
                   self_clear=ss['surface_intersection_clear'],joint_bounds=excess<=1e-9,arm_lengths=armerr<=.01)
        row=dict(fraction=u,score_time=time,required=[[f+1,p] for f,p in required],gates=gates,
                 final_scene_assigned_support=support,action=action,self_crossings=ss['unexpected_surface_intersections'],
                 unintended_half_travel_keys=wrong,joint_bound_excess_rad=excess,arm_error_mm=armerr)
        rows.append(row);frame['keys']=action['actions'];frames.append(frame)
        (a.out/f'sample_{len(rows)-1:03d}.json').write_text(json.dumps(row,indent=2))
        print('CURVE_SAMPLE',json.dumps({k:v for k,v in row.items() if k!='action'}),flush=True)
    joins=[];adjacent=[]
    for which,endpoint in [('entry',curve.first),('exit',curve.second)]:
        ix=min(range(len(src['frames'])),key=lambda i:abs(src['frames'][i]['t']-endpoint['t']))
        old=src['frames'][ix]['hands']['R'];new=curve.frame(0. if which=='entry' else 1.,controls)['hands']['R']
        joins.append(dict(which=which,source_frame=ix,time_offset_s=endpoint['t']-src['frames'][ix]['t'],
                          joint_position_jump_rad=float(abs(pose_vector(curve.rig,old)[6:]-pose_vector(curve.rig,new)[6:]).max()),
                          wrist_position_jump_mm=float(np.linalg.norm(np.asarray(old['wrist'])-new['wrist'])*1000),
                          root_matrix_jump_frobenius=float(np.linalg.norm(np.asarray(old['root']['rot'])-new['root']['rot'])),
                          elbow_jump_mm=float(np.linalg.norm(np.asarray(old['elbow'])-new['elbow'])*1000),
                          emitted_vs_saved_elbow_mm=float(np.linalg.norm(np.asarray(endpoint['hands']['R']['elbow'])-new['elbow'])*1000)))
        neighbor=ix-1 if which=='entry' else ix+1
        if 0<=neighbor<len(src['frames']):
            nf=src['frames'][neighbor];dt=abs(nf['t']-endpoint['t'])
            dq=float(abs(pose_vector(curve.rig,nf['hands']['R'])[6:]-pose_vector(curve.rig,new)[6:]).max())
            adjacent.append(dict(endpoint=which,unchanged_neighbor_frame=neighbor,available_time_s=dt,
                maximum_joint_change_rad=dq,mean_speed_lower_bound_rad_s=dq/dt,
                necessary_12_rad_s_condition=dq<=12.*dt))
    analytic=curve.analytic(controls)
    report=dict(status='reported',input_sha256={k:hashlib.sha256(b).hexdigest() for k,b in blobs.items()},
        analytic=analytic,analytic_gates=dict(joint_bounds=analytic['max_bound_excess_rad']<=1e-7,
            joint_speed_below_12=analytic['speed']<=12.),interval_s=curve.duration,samples=len(rows),rows=rows,
        sampled_gates={k:all(r['gates'][k] for r in rows) for k in rows[0]['gates']},
        source_predicate_boundary_certificate=boundary,unchanged_source_join_measurements=joins,
        unchanged_adjacent_source_join_bounds=adjacent,
        continuous_clearance_proven=False,source_joins_validated=False,naturalness_accepted=False,
        other_hand_and_interhand_admitted=False,promoted=False)
    anim=copy.deepcopy(src);anim['frames']=frames
    anim['diagnostic_only']='Nonuniform source-time snapshots; do not encode at source fps'
    (a.out/'samples.anim.json').write_text(json.dumps(anim))
    (a.out/'RESULT.json').write_text(json.dumps(report,indent=2))
    for k,path in paths.items():
        if path.read_bytes()!=blobs[k]:raise ValueError('Pinned input changed: '+k)
    print('CURVE_AUDIT_REPORTED',json.dumps({k:v for k,v in report.items() if k!='rows'}),flush=True)


if __name__=='__main__':main()
