"""Paired fixed-root digit feasibility pilot, not a connected piano trajectory.

Both treatments start from the same frozen source pose, see identical finite
moving-key targets/weights and receive the same iteration cap. Only the target
point is changed: bone proxy vs a fixed production distal-skin vertex.
"""
from copy import deepcopy
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ['HAND_SCALE'] = '.7284'
import numpy as np
from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import pose_vector
from blockout.rig.skin_pad import select_rendered_pads
from blockout.rig.contact_placement import surface_target
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.skin_contacts import triangle_key_support
from blockout.mesh_self import quad_self_intersections
from blockout.piano_geometry import scene_from_animation
from lab.skin_audit import hand_audit, quad_triangles

REF = ROOT / 'lab/references/rendered_pad_20261013'
ART = ROOT / 'artifacts/realism/rendered_pad_20261013'
MANIFEST = REF / 'experiment_v2.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exclusive(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as f:
        json.dump(value, f, indent=2)
        f.write('\n')


def sources():
    old = json.loads((ROOT/'lab/references/contact_priority_20261013/experiment.json').read_text())
    cases = []
    for c in old['cases']:
        source = ROOT/'artifacts/realism/contact_priority_20261013'/c['id']/'planned.anim.json'
        parity = json.loads(source.with_name('planned.surface_parity.json').read_text())
        if not parity['passed'] or parity['validation'] != 'complete' or parity['hand_scale'] != .7284:
            raise ValueError('Complete production-surface parity required for prior source')
        notes=source.with_suffix('.notes.json')
        cases.append(dict(id=c['id'],source=str(source.relative_to(ROOT)),source_sha256=sha(source),
            notes=str(notes.relative_to(ROOT)),notes_sha256=sha(notes),
            frames=[r['frame'] for r in parity['records']],parity_sha256=sha(source.with_name('planned.surface_parity.json'))))
    fresh = ART/'brahms_challenge9/source.anim.json'
    if not fresh.exists():
        raise ValueError('Retain and finish the exact challenge9 draw before freezing pilot')
    notes=fresh.with_suffix('.notes.json')
    cases.append(dict(id='brahms_challenge9',source=str(fresh.relative_to(ROOT)),source_sha256=sha(fresh),
                      notes=str(notes.relative_to(ROOT)),notes_sha256=sha(notes),
                      frames=[0,42,83],challenge_sha256=sha(REF/'challenge9.json')))
    return cases


def freeze():
    files = [p for p in (ROOT/'blockout').rglob('*.py')]
    files += list((ROOT/'blockout/rig').glob('*.json'))
    files += [Path(__file__),ROOT/'lab/skin_audit.py',REF/'PROTOCOL.md',REF/'challenge9.json',
              ROOT/'blockout/hand_model/skin_bind.npz', ROOT/'blockout/hand_model/skeleton.json']
    experiment = dict(schema='rendered-pad-paired-pilot/v1',status='frozen',cases=sources(),
        code_sha256={str(p.relative_to(ROOT)):sha(p) for p in sorted(set(files))},
        hand_scale=.7284,treatments=['proxy','rendered'],iterations_per_digit=20,
        target_top_gap_mm=.05,performance_accepted=False,rig_promoted=False)
    exclusive(MANIFEST,experiment)
    print(json.dumps(experiment['cases'],indent=2))


def q(rig, h):
    return pose_vector(rig,h)[6:]


def geometry(skin, op, faces, hand, scene):
    v = np.asarray(op@skin.from_frame(hand))
    triangle = quad_triangles(faces)
    audit = hand_audit(v,triangle,scene)
    # Both uniform diagonals plus coexisting mixed choices are handled here.
    mesh = quad_self_intersections(v,faces)
    weights = np.asarray(op@skin.weights)
    return v,weights,dict(instrument=audit,self_mesh={k:m for k,m in mesh.items() if k!='pairs'})


def measurements(animation, notes, frame, side, rig, skin, op, faces, scene, hand, x, reference, before, after):
    v,weights,geo = geometry(skin,op,faces,hand,scene)
    absolute=animation['start']+frame['t']
    # Preserve the previous report's original-MIDI guard band. Assignment is
    # unchanged; ownership is reported, not used to erase an inconvenient duty.
    owner={(round(float(start),8),int(pitch))
           for chord in animation['fingering'][side] for start,pitch,_ in chord}
    duties = [n for n in notes if float(n[0])+.04 <= absolute < float(n[1])-.02
              and (round(float(n[0]),8),int(n[2])) in owner]
    contacts = []
    for f,p in enumerate(hand['assigned_keys']):
        if p is None:
            continue
        distal = np.flatnonzero(weights[:,skin.bone_index[f'finger{f+1}-3']]>.2)
        alternatives = [np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
                        np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
        checks = [triangle_key_support(v,t,distal,p,scene) for t in alternatives]
        contacts.append(dict(finger=f+1,pitch=p,original_held_notes=[list(n) for n in duties if int(n[2])==p],
            source_activation=hand['activation'][f],source_key_depth=frame['keys'].get(str(p),0.),
            supported_both_diagonals=all(c['supported'] for c in checks),checks=checks))
    assigned = set(p for p in hand['assigned_keys'] if p is not None)
    incoming = None if before is None else np.max(abs(x[6:]-q(rig,before)))*animation['fps']
    outgoing = None if after is None else np.max(abs(q(rig,after)-x[6:]))*animation['fps']
    return dict(contacts=contacts,unassigned_original_held_notes=[list(n) for n in duties if int(n[2]) not in assigned],
        geometry=geo,source_root_unchanged=bool(np.array_equal(x[:6],reference[:6])),
        max_incoming_joint_speed_rad_s=None if incoming is None else float(incoming),
        max_outgoing_joint_speed_rad_s=None if outgoing is None else float(outgoing),
        joint_anatomy_excess_rad=float(max(0.,np.max(np.maximum(rig.lo-x[6:],x[6:]-rig.hi)))),
        all_assigned_supported=all(c['supported_both_diagonals'] for c in contacts),
        original_held_complete=not any(int(n[2]) not in assigned for n in duties)
            and all(c['supported_both_diagonals'] and c['source_key_depth']>=.9 for c in contacts if c['original_held_notes']),
        static_skin_clear=geo['instrument']['instrument_clear'] and geo['self_mesh']['surface_intersection_clear'])


def run_case(case_id):
    manifest = MANIFEST; exp=json.loads(manifest.read_text())
    if any(sha(ROOT/p)!=s for p,s in exp['code_sha256'].items()):
        raise ValueError('Frozen code changed; do not mix sources')
    case = next(c for c in exp['cases'] if c['id']==case_id)
    source=ROOT/case['source']
    if sha(source)!=case['source_sha256']:
        raise ValueError('Frozen source changed')
    notes_path=ROOT/case['notes']
    if sha(notes_path)!=case['notes_sha256']:
        raise ValueError('Frozen original notes changed')
    animation=json.loads(source.read_text()); notes=json.loads(notes_path.read_text())
    if animation['hand_scale'] != .7284:
        raise ValueError('Normal hand required')
    outputs={mode:deepcopy(animation) for mode in exp['treatments']}
    records=[]; start=time.monotonic()
    for index in case['frames']:
        frame=animation['frames'][index]; scene=scene_from_animation(animation,frame,music_desk=True)
        for side in ('L','R'):
            rig=HandRig(side); skin=Skin(side,scale=.7284)
            op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
            h=frame['hands'][side]; ref=np.asarray(h['root']['rot']); x=pose_vector(rig,h)
            before=None if index==0 else animation['frames'][index-1]['hands'][side]
            after=None if index+1==len(animation['frames']) else animation['frames'][index+1]['hands'][side]
            previous=None if before is None else pose_vector(rig,before)
            _,_,points=rig.points(x,ref); pads=np.asarray(rig.effectors(points,rig._rots))
            np.testing.assert_allclose(pads,h['pads'],atol=1e-13)
            pitches=h['assigned_keys']; targets=[p.copy() for p in pads]
            override=animation['experiment_provenance']['overrides']
            weights=[]; target_boxes=[]
            for f,p in enumerate(pitches):
                if p is None:
                    weights.append(.15); target_boxes.append(None)
                else:
                    box,t=surface_target(pads[f],p,scene,margin=.001)
                    targets[f]=t+scene.rotations[box,:,2]*.00005
                    weights.append(np.asarray(override['PRESS_AXES_BLACK'] if piano.is_black(p) else override['PRESS_AXES'])*.8)
                    target_boxes.append(scene.specs[box].name)
            model,selection,_,_=select_rendered_pads(rig,h,scene,pitches)
            W=dict(comfort=9e-6,couple=5e-5,env=20.,smooth=2e-5,comfort_sigma=True,
                activation=np.asarray(h['activation']),motion_last=previous,dt=1./animation['fps'],max_joint_speed=12.)
            depth={int(p):d for p,d in frame['keys'].items()}
            env=piano._key_env(depth,np.asarray([p is not None for p in pitches]),None,rig,pitches,None)
            baseline=measurements(animation,notes,frame,side,rig,skin,op,faces,scene,h,x,x,before,after)
            record=dict(frame=index,hand=side,time=animation['start']+frame['t'],targets=[t.tolist() for t in targets],
                target_boxes=target_boxes,selection=selection,source=baseline,treatments={})
            for mode in exp['treatments']:
                trial_w={**W,**({'skin_pad_model':model} if mode=='rendered' else {})}
                t0=time.monotonic()
                result=rig.solve_fingers(ref,x,targets,weights,env=env,W=trial_w,last=previous,iters=20)
                seconds=time.monotonic()-t0
                hr=deepcopy(h); _,_,pt=rig.points(result,ref)
                hr['angles']=rig.angles(result); hr['fingers']=np.asarray(pt).tolist()
                hr['pads']=[p.tolist() for p in rig.effectors(pt,rig._rots)]
                hr['experiment_rendered_pad']=dict(mode=mode,static_counterfactual=True,
                    production_witnesses=model.selections,performance_accepted=False)
                outputs[mode]['frames'][index]['hands'][side]=hr
                audit=measurements(animation,notes,frame,side,rig,skin,op,faces,scene,hr,result,x,before,after)
                achieved=model.points(rig,result,ref)
                audit.update(seconds=seconds,joint_change_rad=(result[6:]-x[6:]).tolist(),
                    rendered_witness_error_mm={str(f+1):float(np.linalg.norm(achieved[f]-targets[f])*1000) for f in model.fingers},
                    proxy_target_error_mm={str(f+1):float(np.linalg.norm(np.asarray(hr['pads'][f])-targets[f])*1000) for f in model.fingers})
                record['treatments'][mode]=audit
                print(json.dumps(dict(case=case_id,frame=index,hand=side,mode=mode,seconds=round(seconds,3),
                    assigned=len(audit['contacts']),supported=sum(c['supported_both_diagonals'] for c in audit['contacts']),
                    held_complete=audit['original_held_complete'],instrument_mm=audit['geometry']['instrument']['maximum_penetration_mm'],
                    self_intersections=audit['geometry']['self_mesh']['unexpected_surface_intersections'],
                    outgoing_speed=audit['max_outgoing_joint_speed_rad_s'])),flush=True)
            records.append(record)
    for mode,out in outputs.items():
        out['rendered_pad_pilot']=dict(experiment_sha256=sha(manifest),source_sha256=sha(source),
            frames=case['frames'],treatment=mode,static_counterfactual=True,connected_trajectory=False,performance_accepted=False)
        exclusive(ART/case_id/f'{mode}.pilot.anim.json',out)
    report=dict(schema='rendered-pad-static-pilot-result/v1',status='reported',case=case,
        experiment_sha256=sha(manifest),records=records,seconds=time.monotonic()-start,
        performance_accepted=False,rig_promoted=False)
    exclusive(ROOT/f'lab/realism_results/rendered_pad_20261013.{case_id}.json',report)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('action',choices=['freeze','run'])
    p.add_argument('--case'); a=p.parse_args()
    if a.action=='freeze': freeze()
    elif a.case: run_case(a.case)
    else:
        for case in json.loads(MANIFEST.read_text())['cases']:
            run_case(case['id'])


if __name__=='__main__':
    main()
