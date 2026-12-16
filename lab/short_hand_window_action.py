"""Reconcile achieved fixed-skin key travel on a saved candidate window.

Pose/joint timing and source ownership stay fixed. This is not a contact repair:
commands follow independently achieved skin and the complete surface/duty gate
must still pass. Re-evaluate native interpolation; endpoint gates alone never
certify motion. Other hand/interhand/body and crop joins remain unaudited.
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
from blockout.piano_geometry import scene_from_animation
from blockout.rig.hand import HandRig
from blockout.rig.pose_io import require_current_hand_model
from blockout.rig.skin_contact import pose_vector
from blockout.rig.motion import interpolate_complete_frame,rotation_angle,bend_plane_angle
from blockout.skin import Skin
from blockout.skin_action import skin_key_action
from lab.native_joint_path_trial import publish,sha
from lab.short_hand_playing_audit import evaluate_vertices
from lab.skin_action_trial import original_duties,original_releases
from lab.short_hand_continuous_skin_repair import surface_geometry


def reconcile_frame(animation,view,frame,side,skin,surface):
    op,faces=surface
    vertices=op@skin.from_frame(frame['hands'][side])
    weights=np.asarray(op@skin.weights)
    triangles=[np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
               np.concatenate([faces[:,[1,2,3]],faces[:,[1,3,0]]])]
    owners=original_duties(view,frame,side)
    releases=original_releases(view,frame,side)
    if any(not d['assigned'] for d in owners):
        raise ValueError('Original held duty has no original physical owner')
    actions=[];stable=False
    for _ in range(4):
        previous=dict(frame['keys']);actions=[]
        for duty in owners:
            digit,pitch=duty['digit'],duty['pitch']
            ids=np.flatnonzero(weights[:,skin.bone_index[f'finger{digit}-3']]> .2)
            mapping=np.full(len(vertices),-1,int);mapping[ids]=np.arange(len(ids))
            owned=np.concatenate([t[np.isin(t,ids).all(1)] for t in triangles])
            def scene_at_depth(depth):
                f=copy.deepcopy(frame);f['keys'][str(pitch)]=float(depth)
                return scene_from_animation(animation,f,music_desk=True)
            # Use the independent actuation model's unchanged default offset.
            # The rolling optimizer's +50 um target is not a key-command offset.
            action=skin_key_action(vertices[ids],scene_at_depth,pitch,triangles=mapping[owned])
            frame['keys'][str(pitch)]=action.depth
            actions.append(dict(pitch=pitch,digit=digit,source_id=duty['source_id'],
                depth=action.depth,supported=action.supported,reason=action.reason,gap=action.gap))
        for release in releases:
            # Derive release travel from the complete hand, not assignment loss.
            pitch=release['pitch']
            def released_scene_at_depth(depth):
                f=copy.deepcopy(frame);f['keys'][str(pitch)]=float(depth)
                return scene_from_animation(animation,f,music_desk=True)
            action=skin_key_action(vertices,released_scene_at_depth,pitch,
                                   triangles=np.concatenate(triangles))
            frame['keys'][str(pitch)]=action.depth
            actions.append(dict(role='release',pitch=pitch,digit=release['digit'],
                source_id=release['source_id'],depth=action.depth,supported=action.supported,
                reason=action.reason,gap=action.gap))
        stable=max((abs(frame['keys'].get(k,0)-previous.get(k,0)) for k in set(frame['keys'])|set(previous)),default=0)<1e-8
        if stable:break
    audit=evaluate_vertices(view,frame,side,vertices,skin,surface)
    if not stable:audit['sampled_action_clear']=False
    return dict(stable=stable,actions=actions,audit=audit)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--samples-per-segment',type=int,default=5)
    args=p.parse_args()
    if args.samples_per_segment<3:p.error('At least endpoints and midpoint required')
    directory=args.directory.resolve();out=args.out.resolve()
    a=json.loads((directory/'display.anim.json').read_text())
    view=json.loads((directory/'duty_source.anim.json').read_text())
    manifest=json.loads((directory/'MANIFEST.json').read_text());side=manifest['side']
    solver_result=json.loads((directory/'RESULT.json').read_text())
    if len(solver_result['records'])!=len(a['frames']):
        raise ValueError('Unsolved proposed tail is not playback; require exactly reported native states')
    if not all(r['report']['accepted'] for r in solver_result['records']):
        raise ValueError('Fixed-skin reconciliation requires geometrically accepted window states')
    require_current_hand_model(a);require_current_hand_model(view)
    if a['hand_scale']!=.7284 or side not in ('L','R'):raise ValueError('Original anatomy required')
    before=copy.deepcopy(a)
    skins={s:Skin(s,scale=.7284) for s in 'LR'}
    surfaces={s:surface_geometry(skins[s])[0] for s in 'LR'}
    rigs={s:HandRig(s) for s in 'LR'}
    records=[]
    for index,frame in enumerate(a['frames']):
        record=reconcile_frame(a,view,frame,side,skins[side],surfaces[side])
        assert frame['hands']==before['frames'][index]['hands'],'Key reconciliation must not alter poses'
        records.append(dict(frame=index,**record))
    rates=[]
    for index,(first,second) in enumerate(zip(a['frames'],a['frames'][1:])):
        dt=second['t']-first['t']
        if not np.isclose(dt,1./a['fps']):raise ValueError('Original clock required')
        x,y=pose_vector(rigs[side],first['hands'][side]),pose_vector(rigs[side],second['hands'][side])
        wrist=float(np.linalg.norm(y[:3]-x[:3])/dt)
        joint=float(np.abs(y[6:]-x[6:]).max()/dt)
        rotation=rotation_angle(first['hands'][side]['root']['rot'],second['hands'][side]['root']['rot'])/dt
        elbow=bend_plane_angle(second['body']['shoulders'][side],second['hands'][side]['root']['pos'],second['hands'][side]['elbow'],first['hands'][side]['elbow'])/dt
        rates.append(dict(segment=index,joint_rad_s=joint,wrist_m_s=wrist,rotation_rad_s=rotation,elbow_rad_s=elbow,
            clear=joint<=12.+1e-6 and wrist<=.8+1e-6 and rotation<=4.+1e-6 and elbow<=4.+1e-6))
    sites=[];offgrid=[]
    # Test native linear KEY command replay, not instantaneous re-actuation of
    # each interpolated pose. That would change playback between endpoints.
    for index,(first,second) in enumerate(zip(a['frames'],a['frames'][1:])):
        for fraction in np.linspace(0,1,args.samples_per_segment):
            f=interpolate_complete_frame(first,second,float(fraction),rigs)
            verts=surfaces[side][0]@skins[side].from_frame(f['hands'][side])
            audit=evaluate_vertices(view,f,side,verts,skins[side],surfaces[side])
            offgrid.append(dict(segment=index,fraction=float(fraction),t=f['t'],audit=audit))
            sites.append(f)
    endpoint_clear=all(r['audit']['sampled_action_clear'] for r in records)
    sampled_clear=bool(offgrid) and all(r['audit']['sampled_action_clear'] for r in offgrid)
    clear=endpoint_clear and sampled_clear and all(r['clear'] for r in rates)
    geometry_and_duties_clear=bool(offgrid) and all(r['stable'] for r in records) and all(
        r['audit']['geometry_clear'] and r['audit']['front_region_contacts_clear']
        and all(d['fulfilled'] for d in r['audit']['obligations'])
        for r in records+offgrid) and all(r['clear'] for r in rates)
    files=[directory/'display.anim.json',directory/'RESULT.json',directory/'duty_source.anim.json',Path(__file__),ROOT/'blockout/rig/motion.py',ROOT/'blockout/skin_action.py',ROOT/'lab/native_joint_path_audit.py']
    out.mkdir(parents=True,exist_ok=False)
    a.update(diagnostic_only=True,performance_accepted=False,diagnostic_scope='Fixed-pose skin-actuated window; side-only sampled clearance, no crop/interhand/continuous guarantee')
    publish(out/'display.anim.json',a);publish(out/'duty_source.anim.json',view)
    sampled=copy.deepcopy(a);sampled['frames']=sites
    publish(out/'sampled.anim.json',sampled)
    publish(out/'MANIFEST.json',dict(side=side))
    report=dict(schema='short-hand-window-skin-actuation/v1',status='reported',side=side,
        input_sha256={str(f.relative_to(ROOT)):sha(f) for f in files},pose_unchanged=True,
        command_depths_before=[f['keys'] for f in before['frames']],command_depths_after=[f['keys'] for f in a['frames']],
        records=records,rates=rates,offgrid=offgrid,endpoint_clear=endpoint_clear,native_sampled_clear=sampled_clear,
        samples=len(offgrid),window_cpu_clear=clear,
        window_cpu_geometry_and_eligible_duties_clear=geometry_and_duties_clear,
        eligibility_scope='Idle sites have no action certificate; their complete geometry is still required',
        geometry_clear_sites=sum(r['audit']['geometry_clear'] for r in offgrid),
        eligible_sites=sum(r['audit']['eligible'] for r in offgrid),
        eligible_duty_clear_sites=sum(r['audit']['sampled_action_clear'] for r in offgrid),
        ineligible_sites=sum(not r['audit']['eligible'] for r in offgrid),
        failed_obligations=sum(not d['fulfilled'] for r in offgrid for d in r['audit']['obligations']),
        performance_accepted=False,rig_promoted=False,
        original_next_outside_crop_validated=False,pre_crop_validated=False,interhand_audited=False,continuous_time_certified=False,naturalness_validated=False)
    publish(out/'RESULT.json',report)
    print(json.dumps(dict(side=side,endpoints=sum(r['audit']['sampled_action_clear'] for r in records),total_endpoints=len(records),samples=sum(r['audit']['sampled_action_clear'] for r in offgrid),total_samples=len(offgrid),rates_clear=all(r['clear'] for r in rates))),flush=True)
    print('WINDOW_CPU_PASS; PERFORMANCE_NOT_ACCEPTED' if clear else 'WINDOW_CPU_FAIL; PERFORMANCE_NOT_ACCEPTED',flush=True)
    return clear

if __name__=='__main__':raise SystemExit(0 if main() else 2)
