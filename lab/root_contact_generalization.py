"""Frozen random repertoire stress check for the root/contact pilot.

Static snapshots ONLY; key states, source gates, hand allocation and digit duties
are never edited. The source can already fail. A geometric contact with a released
key does not establish playing an original held note.
"""
import argparse
import copy
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.root_contact_trial import (sha,dump,pose,encode,TrialHand,SparseSkinEnvironment)
import numpy as np
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.rig.skin_pad import select_rendered_pads
from blockout.rig.skin_envelope import RenderedContactEnvelope
from blockout.rig.contact_placement import surface_target
from blockout.piano_geometry import scene_from_animation
from lab.rendered_pad_pilot import measurements


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--notes',type=Path,required=True)
    parser.add_argument('--challenge',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--frames',default='0,42,83')
    parser.add_argument('--iters',type=int,default=30)
    parser.add_argument('--envelope',action='store_true',help='Frozen rolling-envelope stress check; no retuning here')
    args=parser.parse_args()
    for field in ('source','notes','challenge','out'):
        setattr(args,field,getattr(args,field).resolve())
    animation=json.loads(args.source.read_text());notes=json.loads(args.notes.read_text())
    draw=json.loads(args.challenge.read_text());indices=list(map(int,args.frames.split(',')))
    if animation['hand_scale']!=.7284 or draw['candidate_index']!=12:
        raise ValueError('Frozen candidate12 / normal-size hand required')
    if animation['start']!=draw['start'] or len(animation['frames'])!=84:
        raise ValueError('Wrong challenge passage')
    files=[Path(__file__),ROOT/'lab/root_contact_trial.py',ROOT/'lab/rendered_pad_pilot.py',
           ROOT/'lab/skin_audit.py',ROOT/'blockout/hand_model/skin_bind.npz',
           ROOT/'blockout/hand_model/skeleton.json',*list((ROOT/'blockout').rglob('*.py')),
           *list((ROOT/'blockout/rig').glob('*.json'))]
    manifest=dict(schema='root-contact-generalization/v1',status='frozen',
        source=str(args.source.relative_to(ROOT)),source_sha256=sha(args.source),
        notes=str(args.notes.relative_to(ROOT)),notes_sha256=sha(args.notes),
        challenge=str(args.challenge.relative_to(ROOT)),challenge_sha256=sha(args.challenge),
        code_sha256={str(p.relative_to(ROOT)):sha(p) for p in sorted(set(files))},
        frames=indices,iterations=args.iters,hand_scale=.7284,static_counterfactual=True,
        envelope=args.envelope,envelope_normal_gain=150. if args.envelope else None,
        envelope_column_gain=150. if args.envelope else None,
        envelope_proxy_gain=2. if args.envelope else None,
        performance_accepted=False)
    dump(args.out/'manifest.json',manifest)
    outputs={mode:copy.deepcopy(animation) for mode in ('fixed','translation')}
    records=[];start=time.monotonic()
    for i in indices:
        frame=animation['frames'][i];scene=scene_from_animation(animation,frame,music_desk=True)
        for side in ('L','R'):
            rig=TrialHand(side);skin=Skin(side,scale=.7284)
            op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
            h=frame['hands'][side];ref=np.asarray(h['root']['rot']);base=pose(rig,h)
            before=None if i==0 else animation['frames'][i-1]['hands'][side]
            after=None if i+1==len(animation['frames']) else animation['frames'][i+1]['hands'][side]
            shoulder=np.asarray(frame['body']['shoulders'][side]);elbow=np.asarray(h['elbow'])
            pitches=h['assigned_keys'];targets=[None]*5;weights=[np.zeros(3) for _ in range(5)]
            for digit,pitch in enumerate(pitches):
                if pitch is None:continue
                box,t=surface_target(h['pads'][digit],pitch,scene,margin=.001)
                targets[digit]=t+scene.rotations[box,:,2]*.00005
                weights[digit]=np.full(3,30.*max(.08,h['activation'][digit]))
            model,selection,_,_=select_rendered_pads(rig,h,scene,pitches,shoulder=shoulder)
            dweights=np.asarray(op @ skin.weights)
            ids=np.unique(np.r_[np.arange(0,op.shape[0],31),*[
                np.flatnonzero(dweights[:,skin.bone_index[f'finger{f}-3']]>.2)[::5] for f in range(1,6)]])
            W=dict(comfort=2e-5,couple=5e-5,root_pos=.05,root_rot=.0002,
                   self_collision=10.,self_priority=False,self_gap=.001,
                   env=100.,activation=np.asarray(h['activation']),skin_pad_model=model,
                   root_rotation_bounds=np.zeros((2,3)),root_bounds=np.stack([base[:3]-.05,base[:3]+.05]))
            if args.envelope:
                weights=[np.array([2.,2.,0.]) if t is not None else np.zeros(3) for t in targets]
                W.pop('skin_pad_model')
                W.update(skin_contact_envelope=RenderedContactEnvelope(skin,op,scene,pitches,elbow,shoulder),
                         skin_envelope_gains=150.*np.maximum(.08,h['activation']),
                         skin_envelope_clearance_gain=150.)
            record=dict(frame=i,hand=side,selection=selection,
                source=measurements(animation,notes,frame,side,rig,skin,op,faces,scene,h,base,base,before,after),
                treatments={})
            for mode in outputs:
                env=SparseSkinEnvironment(skin,op,ids,rig,ref,elbow,shoulder,scene)
                solved,_,_=rig.solve(ref,base[:3],targets,weights,prev=base,env=env,W=W,
                                    iters=args.iters,fix_root=mode=='fixed')
                hr=encode(rig,solved,ref,h,shoulder,elbow)
                outputs[mode]['frames'][i]['hands'][side]=hr
                outputs[mode]['frames'][i]['body']['elbows'][side]=hr['elbow']
                audit=measurements(animation,notes,frame,side,rig,skin,op,faces,scene,hr,solved,base,before,after)
                audit['root_shift_mm']=((solved[:3]-base[:3])*1000.).tolist()
                audit['skin_witness_error_mm']={str(f+1):((point-targets[f])*1000.).tolist()
                    for f,point in model.points(rig,solved,ref).items()}
                record['treatments'][mode]=audit
                print(json.dumps(dict(frame=i,hand=side,mode=mode,
                    support=sum(c['supported_both_diagonals'] for c in audit['contacts']),
                    assigned=len(audit['contacts']),held_complete=audit['original_held_complete'],
                    instrument_mm=audit['geometry']['instrument']['maximum_penetration_mm'],
                    self_intersections=audit['geometry']['self_mesh']['unexpected_surface_intersections'],
                    root_shift_mm=audit['root_shift_mm'])),flush=True)
            records.append(record)
    for mode,out in outputs.items():
        out['root_contact_generalization']=dict(manifest_sha256=sha(args.out/'manifest.json'),
            treatment=mode,frames=indices,static_counterfactual=True,connected_trajectory=False,
            performance_accepted=False)
        dump(args.out/f'{mode}.anim.json',out)
    dump(args.out/'report.json',dict(schema='root-contact-generalization-result/v1',status='reported',
        manifest_sha256=sha(args.out/'manifest.json'),records=records,seconds=time.monotonic()-start,
        performance_accepted=False,rig_promoted=False))


if __name__=='__main__':
    main()
