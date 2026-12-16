"""Merge independently repaired hands; audit original duties and native off-grid replay.

Research-only paired window. Strict full same-hand/front-band/action gates plus
both-diagonal interhand triangle checks. No pre-crop, exterior boundary or all-time
certificate. Input source poses and note owners are not relabeled.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.pose_io import require_current_hand_model
from blockout.rig.motion import interpolate_complete_frame
from blockout.skin import Skin
from blockout.mesh_self import candidate_pairs
from blockout.triangle_contact import triangle_overlap
from lab.short_hand_playing_audit import evaluate_vertices
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.native_joint_path_trial import publish,sha


def interhand(vertices,surfaces):
    # Both within-face diagonal choices from each distinct hand can coexist.
    # Full triangles are used; no shared topology exists across hands.
    boxes={s:(v.min(0),v.max(0)) for s,v in vertices.items()}
    if np.any(boxes['L'][1]<boxes['R'][0]-1e-7) or np.any(boxes['R'][1]<boxes['L'][0]-1e-7):
        return dict(clear=True,triangle_intersections=0,method='disjoint complete surface AABBs',
                    bounds={s:[lo.tolist(),hi.tolist()] for s,(lo,hi) in boxes.items()})
    ids=[]
    for s in 'LR':
        f=surfaces[s][1]
        ids.append(np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]],f[:,[1,2,3]],f[:,[1,3,0]]]))
    tris=np.concatenate([ids[0],ids[1]+len(vertices['L'])])
    positions=np.concatenate([vertices['L'],vertices['R']]);geometry=positions[tris]
    pairs=candidate_pairs(positions,tris)
    pairs=pairs[(pairs[:,0]<len(ids[0]))&(pairs[:,1]>=len(ids[0]))]
    count=0
    for start in range(0,len(pairs),4096):
        p=pairs[start:start+4096]
        count+=int(triangle_overlap(geometry[p[:,0]],geometry[p[:,1]]).sum())
    return dict(clear=count==0,triangle_intersections=count,candidate_pairs=len(pairs),
                method='full both-diagonal cross-hand triangle SAT',volume_containment_certified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--left',type=Path,required=True);p.add_argument('--right',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--samples-per-segment',type=int,default=5)
    p.add_argument('--frames',type=int,help='Explicit cropped prefix; exterior exit is not validated')
    args=p.parse_args();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    if args.samples_per_segment<3:raise ValueError('Endpoint and off-grid coverage required')
    dirs={s:d.resolve() for s,d in [('L',args.left),('R',args.right)]}
    a={s:json.loads((d/'display.anim.json').read_text()) for s,d in dirs.items()}
    views={s:json.loads((d/'duty_source.anim.json').read_text()) for s,d in dirs.items()}
    for s in 'LR':require_current_hand_model(a[s]);require_current_hand_model(views[s])
    if views['L']!=views['R']:raise ValueError('Exact same physical source plan required')
    view=views['R'];animation=copy.deepcopy(a['R'])
    for key in ('fps','start','keyboard','hand_scale','hand_model_id','key_action_ledger','physical_key_plan','contact_depth_policy'):
        if a['L'][key]!=a['R'][key]:raise ValueError(f'Matched {key} required')
    if a['L'].get('speed',1.)!=a['R'].get('speed',1.):raise ValueError('Matched physical clock speed required')
    if len(a['L']['frames'])!=len(a['R']['frames']):raise ValueError('Matched window required')
    count=len(animation['frames']) if args.frames is None else args.frames
    if not 2<=count<=len(animation['frames']):raise ValueError('At least two available native frames required')
    animation['frames']=animation['frames'][:count]
    for i,f in enumerate(animation['frames']):
        left=a['L']['frames'][i]
        if f['t']!=left['t'] or f['body']['shoulders']!=left['body']['shoulders']:
            raise ValueError('Matched source time and fixed shoulders required')
        f['hands']['L']=copy.deepcopy(left['hands']['L'])
        f['body']['elbows']['L']=copy.deepcopy(left['body']['elbows']['L'])
    # Only independently achieved owned commands are transferred. Other keys
    # retain the same source scene. Do not overwrite R achieved depth from L's
    # proposed keyboard or transfer note ownership.
    reports={s:json.loads((dirs[s]/'RESULT.json').read_text()) for s in 'LR'}
    for s in 'LR':
        if len(reports[s]['records'])<count or len(reports[s]['rates'])<count-1:
            raise ValueError('Every merged native state and segment must have a side audit')
        if not all(r['stable'] and r['audit']['geometry_clear'] and r['audit']['front_region_contacts_clear']
                   and all(d['fulfilled'] for d in r['audit']['obligations'])
                   for r in reports[s]['records'][:count]):
            raise ValueError('Only independently reconciled clear native states may be merged')
    commands={}
    for s in 'LR':
        for i,record in enumerate(reports[s]['records'][:count]):
            for duty in record['audit']['obligations']:
                pitch=str(duty['pitch']);value=float(a[s]['frames'][i]['keys'].get(pitch,0.))
                key=(i,pitch)
                if key in commands and abs(commands[key]-value)>.001:
                    raise ValueError('Conflicting same-key achieved hand commands')
                commands[key]=value
                animation['frames'][i]['keys'][pitch]=value
    skins={s:Skin(s,scale=.7284) for s in 'LR'}
    surfaces={s:surface_geometry(skins[s])[0] for s in 'LR'}
    rigs={s:HandRig(s) for s in 'LR'}
    sites=[copy.deepcopy(animation['frames'][0])]
    for first,second in zip(animation['frames'],animation['frames'][1:]):
        sites.extend(interpolate_complete_frame(first,second,float(fraction),rigs)
                     for fraction in np.linspace(0,1,args.samples_per_segment)[1:])
    rows=[]
    for i,f in enumerate(sites):
        vertices={s:surfaces[s][0]@skins[s].from_frame(f['hands'][s]) for s in 'LR'}
        hands={s:evaluate_vertices(view,f,s,vertices[s],skins[s],surfaces[s]) for s in 'LR'}
        crossing=interhand(vertices,surfaces)
        clear=all(r['sampled_action_clear'] for r in hands.values()) and crossing['clear']
        rows.append(dict(sample=i,t=f['t'],hands=hands,interhand=crossing,sampled_clear=clear))
        print(json.dumps(dict(sample=i,t=f['t'],clear=clear,hand_clear={s:h['sampled_action_clear'] for s,h in hands.items()},interhand_clear=crossing['clear'])),flush=True)
    rates={s:reports[s]['rates'][:count-1] for s in 'LR'}
    clear=all(r['sampled_clear'] for r in rows) and all(r['clear'] for rr in rates.values() for r in rr)
    out.mkdir(parents=True,exist_ok=False)
    animation.update(performance_accepted=False,diagnostic_only=True,diagnostic_scope='Both-hand cropped window; independent side/front/contact and sampled interhand gates, not complete performance')
    publish(out/'display.anim.json',animation);publish(out/'duty_source.anim.json',view)
    sampled=copy.deepcopy(animation);sampled['frames']=sites;publish(out/'sampled.anim.json',sampled)
    files=[Path(__file__)]+[d/name for d in dirs.values() for name in ('RESULT.json','display.anim.json','duty_source.anim.json')]
    result=dict(schema='short-hand-paired-window/v1',status='reported',input_sha256={str(f.relative_to(ROOT)):sha(f) for f in files},
        native_frames=count,available_input_frames=len(a['R']['frames']),
        samples=len(rows),clear=sum(r['sampled_clear'] for r in rows),cpu_sampled_window_clear=clear,records=rows,rates=rates,
        original_plan_owners_clock_unchanged=True,anatomy_unchanged=True,pre_crop_validated=False,exterior_exit_validated=False,
        continuous_time_certified=False,naturalness_validated=False,performance_accepted=False,rig_promoted=False)
    publish(out/'RESULT.json',result)
    print('PAIRED_SAMPLED_CPU_CLEAR; PERFORMANCE_NOT_ACCEPTED' if clear else 'PAIRED_SAMPLED_CPU_FAILED; PERFORMANCE_NOT_ACCEPTED',flush=True)
    return clear

if __name__=='__main__':raise SystemExit(0 if main() else 2)
