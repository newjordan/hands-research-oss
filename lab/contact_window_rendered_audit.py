"""Independent actual-Blender contact/window audit; no producer flags trusted."""
import argparse
import json
import os
from pathlib import Path
import sys

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import numpy as np
from scipy.spatial import cKDTree
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.skin_action import skin_key_action
from blockout.skin_contacts import triangle_key_support
from blockout.piano_geometry import scene_from_animation
from blockout.mesh_self import quad_self_intersections
from blockout.rig.pose_io import require_current_hand_model
from lab.skin_audit import hand_audit,quad_triangles
from lab.skin_action_trial import original_duties,original_releases
from lab.contact_feasibility_trial import save,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--animation',type=Path)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--parity',type=Path)
    parser.add_argument('--out',type=Path)
    parser.add_argument('--side',choices=['L','R'])
    parser.add_argument('--release-source-ownership',action='store_true',help=
        'Audit ended keys using historical ownership and the complete hand, not current old-pitch assignment')
    args=parser.parse_args();root=args.directory.resolve()
    standalone=any(value is not None for value in (args.animation,args.source,args.parity,args.side))
    if standalone:
        if not all(value is not None for value in (args.animation,args.source,args.parity,args.side,args.out)):
            raise ValueError('Standalone original-source audit requires all explicit paths and hand')
        source_path=args.source.resolve();animation_path=args.animation.resolve();parity_path=args.parity.resolve()
        manifest=dict(side=args.side)
        evidence_paths=[source_path,animation_path,parity_path,Path(__file__)]
    else:
        manifest=json.loads((root/'manifest.json').read_text())
        source_path=ROOT/manifest['source']
        animation_path=root/'diagnostic.anim.json';parity_path=root/'production.json'
        if sha(source_path)!=manifest['source_sha256']:
            raise ValueError('Original score/geometry source changed')
        evidence_paths=[source_path,root/'manifest.json',root/'report.json',parity_path,animation_path,Path(__file__)]
    source=json.loads(source_path.read_text())
    animation=json.loads(animation_path.read_text())
    require_current_hand_model(source)
    require_current_hand_model(animation)
    if (animation['hand_scale']!=.7284 or source['hand_scale']!=.7284
            or animation['key_action_ledger']!=source['key_action_ledger']
            or animation['keyboard']!=source['keyboard'] or animation['start']!=source['start']):
        raise ValueError('Anatomy, instrument, ownership and original source time immutable')
    parity=json.loads(parity_path.read_text())
    if parity['passed'] is not True or parity['validation']!='complete':
        raise ValueError('Complete independently checked production topology required')
    skins={s:Skin(s,scale=.7284) for s in ('L','R')}
    surfaces={s:catmull_clark(len(k.vertices),k.faces,2,limit=True) for s,k in skins.items()}
    side=manifest['side'];operator,faces=surfaces[side]
    offset=0 if side=='L' else surfaces['L'][0].shape[0]
    weights=np.asarray(operator@skins[side].weights)
    diagonals=[np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
               np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
    distal={d:np.flatnonzero(weights[:,skins[side].bone_index[f'finger{d}-3']]>.2) for d in range(1,6)}
    local={}
    for digit,ids in distal.items():
        mapping=np.full(len(weights),-1,dtype=int);mapping[ids]=np.arange(len(ids))
        local[digit]=mapping[np.concatenate([t[np.isin(t,ids).all(1)] for t in diagonals])]
    inputs={str(p.relative_to(ROOT)):sha(p) for p in evidence_paths}
    rows=[]
    for record in parity['records']:
        index=record['frame'];frame=animation['frames'][index]
        path=Path(record['data_file']);inputs[str(path.relative_to(ROOT))]=sha(path)
        with np.load(path,allow_pickle=False) as data:
            cpu=np.concatenate([surfaces[s][0]@data[s] for s in ('L','R')]);actual=data['blender']
        distance,mapping=cKDTree(cpu).query(actual)
        if len(actual)!=len(cpu) or len(np.unique(mapping))!=len(cpu) or distance.max()>.00001:
            raise ValueError('Full bijective actual mesh map failed')
        ordered=np.empty_like(actual);ordered[mapping]=actual
        vertices=ordered[offset:offset+operator.shape[0]]
        scene=scene_from_animation(animation,frame,music_desk=True)
        instrument=hand_audit(vertices,quad_triangles(faces),scene)
        self_mesh=quad_self_intersections(vertices,faces)
        obligations=[]
        for role,duties in (('held',original_duties(source,frame,side)),
                            ('release',original_releases(source,frame,side))):
            for duty in duties:
                owned = duty['digit'] in range(1,6) if role=='release' and args.release_source_ownership else duty['assigned']
                if not owned:
                    obligations.append(dict(role=role,**duty,fulfilled=False));continue
                digit,pitch=duty['digit'],duty['pitch']
                complete_release = role=='release' and args.release_source_ownership
                points = vertices if complete_release else vertices[distal[digit]]
                triangles = np.concatenate(diagonals) if complete_release else local[digit]
                action=skin_key_action(points,
                    lambda depth,p=pitch:scene_from_animation(animation,dict(frame,keys={**frame['keys'],str(p):depth}),music_desk=True),
                    pitch,triangles=triangles)
                support=[triangle_key_support(vertices,t,distal[digit],pitch,scene)['supported'] for t in diagonals]
                command=float(frame['keys'].get(str(pitch),0.))
                matched=abs(command-action.depth)<=.001
                valid=(matched and command>=.9 and action.supported and all(support)) if role=='held' else (
                    matched and command<=.1 and action.depth<=.1 and action.reason in
                    ('outside finite exposed top','released','rest contact','skin-derived contact'))
                obligations.append(dict(role=role,**duty,independent_skin_depth=action.depth,
                    independent_reason=action.reason,command_matches_skin=bool(matched),
                    source_ownership_known=bool(digit in range(1,6)),
                    action_skin_scope='complete hand' if complete_release else 'source distal digit',
                    supported_both=bool(all(support)),fulfilled=bool(valid)))
        clear=bool(obligations and all(d['fulfilled'] for d in obligations)
                   and instrument['instrument_clear'] and self_mesh['surface_intersection_clear'])
        row=dict(frame=index,t=frame['t'],instrument=instrument,
                 self_intersections=self_mesh['unexpected_surface_intersections'],
                 obligations=obligations,sampled_action_clear=clear)
        rows.append(row);print(json.dumps(dict(frame=index,sampled_action_clear=clear,
            penetration_mm=instrument['maximum_penetration_mm'],self_intersections=row['self_intersections'])),flush=True)
    result=dict(schema='piano-window-actual-blender/v1',status='reported',input_sha256=inputs,
        samples=len(rows),clear=sum(r['sampled_action_clear'] for r in rows),
        maximum_penetration_mm=max(r['instrument']['maximum_penetration_mm'] for r in rows),
        maximum_self_intersections=max(r['self_intersections'] for r in rows),records=rows,
        release_ownership_mode='historical owner; complete hand actuation' if args.release_source_ownership else 'legacy current old-pitch assignment',
        interhand_audited=False,continuous_time_certified=False,comfort_validated=False,
        performance_accepted=False,rig_promoted=False)
    save(args.out if args.out is not None else root/'rendered_audit.json',result)
    print('ACTUAL_SAMPLED_WINDOW_CLEAR' if all(r['sampled_action_clear'] for r in rows) else 'ACTUAL_SAMPLED_WINDOW_FAILED')
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')
    raise SystemExit(0 if all(r['sampled_action_clear'] for r in rows) else 2)


if __name__=='__main__':
    main()
