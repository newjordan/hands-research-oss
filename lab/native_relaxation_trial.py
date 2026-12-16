"""Attribution-driven relaxation ablation at unchanged Clementi native witnesses.

Not a trajectory/controller: raw rest substitution can exceed temporal budgets.
No joint held by the ORIGINAL source ledger may be moved. Native wrist, arm,
anatomy, assignment, ownership, key command and all other joints remain exact.
Independent Blender surface/action audit is still necessary. This experiment
separates idle-skin repair from missing held-key actuation rather than masking it.
"""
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
from blockout.rig.skin_contact import pose_vector
from blockout.rig.motion import interpolate_complete_frame
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.mesh_self import quad_self_intersections
from blockout.piano_geometry import scene_from_animation
from blockout.skin_action import skin_key_action
from blockout.skin_contacts import triangle_key_support
from lab.skin_audit import hand_audit,quad_triangles
from lab.skin_action_trial import original_duties,original_releases
from lab.contact_feasibility_trial import save,sha

ART=ROOT/'artifacts/realism/two_hand_context_20261013'
SOURCE=ROOT/'artifacts/realism/c2_contact_20261013/challenge30_final_source.anim.json'


def rebuild(rig,hand,q):
    result=copy.deepcopy(hand)
    x=np.r_[hand['root']['pos'],np.zeros(3),q]
    _,_,points=rig.points(x,np.asarray(hand['root']['rot']))
    result.update(angles=rig.angles(x),fingers=np.asarray(points).tolist(),
                  pads=np.asarray(rig.effectors(points,rig._rots)).tolist())
    return result


def action_audit(source,frame,side,skin,surface):
    operator,faces=surface
    vertices=operator@skin.from_frame(frame['hands'][side])
    weights=np.asarray(operator@skin.weights)
    diagonals=[np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
               np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
    scene=scene_from_animation(source,frame,music_desk=True)
    instrument=hand_audit(vertices,quad_triangles(faces),scene)
    self_audit=quad_self_intersections(vertices,faces)
    duties=[]
    for role,original in (('held',original_duties(source,frame,side)),
                          ('release',original_releases(source,frame,side))):
        for duty in original:
            digit,pitch=duty['digit'],duty['pitch']
            ids=np.flatnonzero(weights[:,skin.bone_index[f'finger{digit}-3']]>.2)
            if role=='release':
                ids=np.arange(len(vertices))
            mapping=np.full(len(vertices),-1,dtype=int);mapping[ids]=np.arange(len(ids))
            triangles=mapping[np.concatenate([t[np.isin(t,ids).all(1)]for t in diagonals])]
            action=skin_key_action(vertices[ids],lambda depth,p=pitch:scene_from_animation(
                source,dict(frame,keys={**frame['keys'],str(p):depth}),music_desk=True),pitch,triangles=triangles)
            supports=[triangle_key_support(vertices,t,ids,pitch,scene)['supported'] for t in diagonals]
            command=float(frame['keys'].get(str(pitch),0.))
            matched=abs(command-action.depth)<=.001
            valid=(duty['assigned'] and matched and action.depth>=.9 and action.supported
                   and all(supports)) if role=='held' else (matched and command<=.1 and action.depth<=.1
                   and action.reason in ('outside finite exposed top','released','rest contact','skin-derived contact'))
            duties.append(dict(role=role,**duty,independent_skin_depth=action.depth,
                independent_reason=action.reason,supported_both=bool(all(supports)),fulfilled=bool(valid)))
    return dict(instrument=instrument,self_intersections=self_audit['unexpected_surface_intersections'],
                degenerate_triangles=self_audit['degenerate_triangles'],obligations=duties,
                sampled_action_clear=bool(duties and all(d['fulfilled']for d in duties)
                    and instrument['instrument_clear'] and self_audit['surface_intersection_clear']))


def main():
    source=json.loads(SOURCE.read_text());animation=copy.deepcopy(source)
    rigs={s:HandRig(s)for s in ('L','R')}
    skins={s:Skin(s,scale=.7284)for s in rigs}
    surfaces={s:catmull_clark(len(k.vertices),k.faces,2,limit=True)for s,k in skins.items()}
    metadata=dict(schema='native-idle-relaxation-ablation/v1',status='reported',
        source=str(SOURCE.relative_to(ROOT)),source_sha256=sha(SOURCE),frames=[30,42,54],
        code_sha256={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__),ROOT/'blockout/rig/motion.py',
            ROOT/'blockout/rig/hand.py',ROOT/'blockout/skin.py')},
        target_digits={'L':[2,3],'R':[3]},
        hypothesis='Repair only attributed idle-digit collisions; keep held digits and native roots exact',
        temporal_joint_limit_rad_s=12.,native_joint_bounds_mandatory=True,
        performance_accepted=False,rig_promoted=False,continuous_time_certified=False,comfort_validated=False)
    save(ART/'relaxation_manifest.json',metadata)
    rows=[]
    for index in (30,42,54):
        frame=animation['frames'][index]
        for side,rig in rigs.items():
            hand=frame['hands'][side];x=pose_vector(rig,hand);q=x[6:].copy()
            owned={d['digit'] for d in original_duties(source,frame,side)}
            changed=[]
            for digit in metadata['target_digits'][side]:
                if digit in owned or hand['assigned_keys'][digit-1] is not None:
                    continue
                a,b=rig.sl[digit-1:digit+1]
                q[a:b]=rig.q_rest[a:b];changed.append(digit)
            candidate=rebuild(rig,hand,q)
            if candidate['root']!=hand['root'] or candidate['elbow']!=hand['elbow']:
                raise ValueError('Idle ablation moved native wrist/arm')
            for digit in owned:
                a,b=rig.sl[digit-1:digit+1]
                if not np.array_equal(q[a:b],x[6+a:6+b]):
                    raise ValueError('Idle ablation altered an original held finger')
            frame['hands'][side]=candidate
            dt=1/source['fps']
            speeds=[float(np.max(abs(q-pose_vector(rig,source['frames'][j]['hands'][side])[6:]))/dt)
                    for j in (index-1,index+1)]
            report=action_audit(source,frame,side,skins[side],surfaces[side])
            row=dict(frame=index,side=side,changed_digits=changed,held_digits_unchanged=True,
                native_root_exact=True,maximum_joint_correction_deg=float(np.max(abs(q-x[6:]))*180/np.pi),
                two_sided_native_joint_speed_rad_s=max(speeds),
                temporal_joint_budget_met=max(speeds)<=12.,**report)
            rows.append(row)
            save(ART/f'relaxation_{index}_{side}.json',row)
            print(json.dumps({k:row[k]for k in ('frame','side','changed_digits','self_intersections',
                'maximum_joint_correction_deg','temporal_joint_budget_met','sampled_action_clear')}),flush=True)
    animation['experiment_provenance']=dict(status='diagnostic_only',
        explanation='Three isolated static idle relaxations; original timestamps. Not a continuous playing candidate',
        performance_accepted=False,rig_promoted=False)
    save(ART/'relaxed_native.anim.json',animation)
    save(ART/'relaxation_measurements.json',dict(**metadata,records=rows))


if __name__=='__main__':
    main()
