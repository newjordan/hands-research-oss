"""Sampled event-pose/key-curve ablation, NOT native or continuous playback.

Freeze each treatment's original hand trajectory. Infer only R68 command from
complete right skin at explicitly declared times, comparing native vs digit-event
poses. This is a different sampled key trajectory: interpolating its commands is
not certified. Pair the existing repaired L native poses without solving them.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout import midi
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_complete_frame
from blockout.skin import Skin
from blockout.skin_action import skin_key_action
from blockout.piano_geometry import scene_from_animation
from lab.short_hand_feasibility_trial import SOURCE
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_playing_audit import physical_gate_view,evaluate_vertices
from lab.short_hand_paired_window import interhand
from lab.short_hand_window_action import reconcile_frame
from lab.native_joint_path_trial import publish,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--event',type=Path,required=True)
    p.add_argument('--left',type=Path,required=True)
    p.add_argument('--right',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    dirs={s:d.resolve() for s,d in [('L',args.left),('R',args.right)]}
    event_dir=args.event.resolve()
    files=[Path(__file__),event_dir/'RESULT.json',event_dir/'event_path.anim.json']
    files += [d/n for d in dirs.values() for n in ('RESULT.json','display.anim.json','duty_source.anim.json')]
    files += [SOURCE/'performance.anim.json',SOURCE/'notes.json',ROOT/'lab/short_hand_window_action.py',ROOT/'lab/short_hand_playing_audit.py',ROOT/'lab/native_joint_path_audit.py',ROOT/'blockout/rig/motion.py',ROOT/'blockout/skin_action.py']
    inputs={str(f.relative_to(ROOT)):sha(f) for f in files}
    original=json.loads((SOURCE/'performance.anim.json').read_text())
    view=physical_gate_view(original,[midi.Note(*r) for r in json.loads((SOURCE/'notes.json').read_text())])
    a={s:json.loads((d/'display.anim.json').read_text()) for s,d in dirs.items()}
    for s in 'LR':
        if json.loads((dirs[s]/'duty_source.anim.json').read_text())!=view:
            raise ValueError('Exact reconstructed original physical source required')
    event=json.loads((event_dir/'event_path.anim.json').read_text())
    er=json.loads((event_dir/'RESULT.json').read_text())
    if er['side']!='R' or er['digit']!=5 or er['pitch']!=68 or er['segment']!=2:
        raise ValueError('Explicit R68/digit5/native2->3 experiment only')
    for anim in [a['L'],a['R'],event]:
        for key in ('hand_model_id','hand_scale','start','fps','keyboard','key_action_ledger','physical_key_plan','contact_depth_policy'):
            if original[key]!=anim[key]:raise ValueError('Immutable source field: '+key)
        if original.get('speed',1.)!=anim.get('speed',1.):raise ValueError('Original clock required')
    rigs={s:HandRig(s) for s in 'LR'};skins={s:Skin(s,scale=.7284) for s in 'LR'}
    surfaces={s:surface_geometry(skins[s])[0] for s in 'LR'}
    ends=[copy.deepcopy(a['R']['frames'][i]) for i in (2,3)]
    for f in ends:reconcile_frame(a['R'],view,f,'R',skins['R'],surfaces['R'])
    if [f['hands']['R'] for f in (event['frames'][0],event['frames'][-1])]!=[f['hands']['R'] for f in ends]:
        raise ValueError('Event must preserve exact native R endpoints')
    times=[r['t'] for r in er['records']]
    if times!=sorted(set(times)):raise ValueError('Distinct sorted declared event sites required')
    faces=surfaces['R'][1]
    triangles=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]],faces[:,[0,1,3]],faces[:,[1,2,3]]])
    outputs={name:copy.deepcopy(a['R']) for name in ('native_key_only','event_key_only')}
    for anim in outputs.values():
        anim['frames']=[]
        anim.update(diagnostic_only=True,performance_accepted=False,diagnostic_scope='Nonuniform sampled complete-skin key re-actuation; NOT certified interpolation or performance')
    records=[]
    for t in times:
        fraction=(t-ends[0]['t'])/(ends[1]['t']-ends[0]['t'])
        native=interpolate_complete_frame(*ends,fraction,rigs)
        ef=event['frames'];u,v=(ef[:2] if t<=ef[1]['t'] else ef[1:])
        patched=interpolate_complete_frame(u,v,(t-u['t'])/(v['t']-u['t']),rigs)
        left=interpolate_complete_frame(*a['L']['frames'][2:4],fraction,rigs)
        row=dict(t=t,absolute_time=view['start']+t)
        for name,f in [('native_key_only',native),('event_key_only',patched)]:
            frozen=copy.deepcopy(f['hands']['R'])
            f['hands']['L']=copy.deepcopy(left['hands']['L'])
            f['body']['elbows']['L']=copy.deepcopy(left['body']['elbows']['L'])
            vertices={s:surfaces[s][0]@skins[s].from_frame(f['hands'][s]) for s in 'LR'}
            old_depth=f['keys'].get('68',0.)
            action=skin_key_action(vertices['R'],lambda depth:scene_from_animation(original,
                dict(f,keys={**f['keys'],'68':float(depth)}),music_desk=True),68,triangles=triangles)
            f['keys']['68']=action.depth
            if frozen!=f['hands']['R']:raise ValueError('Key-only probe altered a hand pose')
            hands={s:evaluate_vertices(view,f,s,vertices[s],skins[s],surfaces[s]) for s in 'LR'}
            cross=interhand(vertices,surfaces)
            row[name]=dict(prior_key68=old_depth,skin_derived_key68=action.depth,reason=action.reason,hands=hands,interhand=cross)
            outputs[name]['frames'].append(f)
        records.append(row)
        print(json.dumps(dict(t=t,native_depth=row['native_key_only']['skin_derived_key68'],event_depth=row['event_key_only']['skin_derived_key68'],native_R_clear=row['native_key_only']['hands']['R']['sampled_action_clear'],event_R_clear=row['event_key_only']['hands']['R']['sampled_action_clear'],event_R_geometry=row['event_key_only']['hands']['R']['geometry_clear'],event_L_geometry=row['event_key_only']['hands']['L']['geometry_clear'])),flush=True)
    if any(sha(f)!=inputs[str(f.relative_to(ROOT))] for f in files):
        raise ValueError('Inputs changed during diagnostic measurement')
    out.mkdir(parents=True,exist_ok=False)
    for name,anim in outputs.items():publish(out/(name+'.anim.json'),anim)
    publish(out/'duty_source.anim.json',view)
    summary={}
    for name in outputs:
        rr=[r[name] for r in records]
        summary[name]=dict(sites=len(rr),right_geometry_clear=sum(r['hands']['R']['geometry_clear'] for r in rr),right_eligible=sum(r['hands']['R']['eligible'] for r in rr),right_eligible_clear=sum(r['hands']['R']['sampled_action_clear'] for r in rr),right_failed_obligations=sum(not d['fulfilled'] for r in rr for d in r['hands']['R']['obligations']),left_geometry_clear=sum(r['hands']['L']['geometry_clear'] for r in rr),interhand_clear=sum(r['interhand']['clear'] for r in rr),maximum_right_penetration_mm=max(r['hands']['R']['instrument']['maximum_penetration_mm'] for r in rr))
    publish(out/'RESULT.json',dict(schema='short-hand-sampled-skin-key-curve-ablation/v1',status='reported',input_sha256=inputs,summary=summary,records=records,skin_key_commands_derived_at_declared_sites_only=True,hand_poses_unchanged_within_treatment=True,continuous_time_certified=False,native_replay_validated=False,actual_blender_audited=False,naturalness_validated=False,performance_accepted=False,rig_promoted=False))
    print('SAMPLED_KEY_CURVE_ABLATION_REPORTED; NOT_CONTINUOUS_OR_NATIVE_ACCEPTANCE',flush=True)


if __name__=='__main__':main()
