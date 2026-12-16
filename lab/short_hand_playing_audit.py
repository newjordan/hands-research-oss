"""Independent skin/motion audit of a short-hand physical-gate hypothesis.

Source sound gates remain in the original animation. A separate explicit view
uses only validated proposed key gates to audit finger contact; it is not a
rewrite of the sounding score. Native samples and midpoint samples are not CCD
or comfort certificates. Never publishes or promotes a candidate.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import time

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout import midi
from blockout.key_actions import physical_notes
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_complete_frame,rotation_angle
from blockout.rig.pose_io import animation_hand_scale
from blockout.rig.skeleton import HAND_MODEL_ID
from blockout.skin import Skin
from blockout.skin_contacts import triangle_key_support
from blockout import piano
from blockout.piano_geometry import scene_from_animation
from lab.skin_action_trial import original_duties
from blockout.subdivision import catmull_clark
from lab.native_joint_path_audit import summarize
from lab.normal_hand_delivery import save,sha


def physical_gate_view(animation,notes):
    plan=animation['physical_key_plan']
    # Revalidate the exact sound digest, every source voice, dwell/capture and
    # bounded offset evidence before using any proposed endpoint as a duty.
    physical_notes(notes,plan)
    view=copy.deepcopy(animation)
    groups={i:g for g in plan['groups'] for i in g['source_ids']}
    for row in view['key_action_ledger']['records']:
        src=row['source'];g=groups[src['source_id']]
        src['start'],src['end']=g['start'],g['end']
    return view


def evaluate_vertices(animation,frame,side,vertices,skin,surface):
    """Keep collision/action gates and independently verify front-band support."""
    from lab.native_joint_path_audit import evaluate_vertices as evaluate_geometry
    result=evaluate_geometry(animation,frame,side,vertices,skin,surface)
    policy=animation.get('contact_depth_policy')
    if policy is None:
        return result  # historical artifacts have no newly imposed depth claim
    _,faces=surface
    weights=np.asarray(surface[0]@skin.weights)
    diagonals=[np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
               np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
    scene=scene_from_animation(animation,frame,music_desk=True)
    ranges=piano.contact_depth_ranges(frame['hands'][side],policy)
    records=[]
    for duty in original_duties(animation,frame,side):
        digit,pitch=duty['digit'],duty['pitch']
        if digit is None or digit not in ranges:
            records.append(dict(digit=digit,pitch=pitch,fulfilled=False));continue
        ids=np.flatnonzero(weights[:,skin.bone_index[f'finger{digit}-3']]>.2)
        support=[triangle_key_support(vertices,t,ids,pitch,scene,
                                      depth_range=ranges[digit]) for t in diagonals]
        records.append(dict(digit=digit,pitch=pitch,range_mm=(np.array(ranges[digit])*1000).tolist(),
            support_y_mm=[None if r['point'] is None else r['point'][1]*1000 for r in support],
            fulfilled=all(r['supported'] for r in support)))
    result['front_region_contacts']=records
    result['front_region_contacts_clear']=all(r['fulfilled'] for r in records)
    result['sampled_action_clear'] &= result['front_region_contacts_clear']
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--frames',default='0,18,26,45,67,88,95')
    p.add_argument('--midpoints',default='26,67')
    args=p.parse_args();directory=args.source.resolve().parent
    source=json.loads(args.source.read_text())
    if source.get('hand_model_id')!=HAND_MODEL_ID:
        raise ValueError('Current short-hand model required')
    scale=animation_hand_scale(source,requested=.7284)
    notes=[midi.Note(*r) for r in json.loads((directory/'notes.json').read_text())]
    view=physical_gate_view(source,notes)
    rigs={s:HandRig(s) for s in ('L','R')}
    skins={s:Skin(s,scale=scale) for s in rigs}
    surfaces={s:catmull_clark(len(k.vertices),k.faces,2,limit=True) for s,k in skins.items()}
    samples=[(int(v),False) for v in args.frames.split(',') if v]
    samples += [(int(v),True) for v in args.midpoints.split(',') if v]
    rows=[];begin=time.monotonic()
    for index,midpoint in samples:
        frame=(interpolate_complete_frame(source['frames'][index],source['frames'][index+1],.5,rigs)
               if midpoint else source['frames'][index])
        for side in rigs:
            vertices=np.asarray(surfaces[side][0]@skins[side].from_frame(frame['hands'][side]))
            result=evaluate_vertices(view,frame,side,vertices,skins[side],surfaces[side])
            result.update(side=side,frame=index,midpoint=midpoint,time=frame['t'])
            rows.append(result)
            save(directory/'SKIN_AUDIT_PROGRESS.json',rows)
            print(json.dumps(dict(side=side,frame=index,midpoint=midpoint,
                penetration_mm=result['instrument']['maximum_penetration_mm'],
                self_intersections=result['self_intersections'],
                fulfilled=sum(d['fulfilled'] for d in result['obligations']),
                duties=len(result['obligations']),clear=result['sampled_action_clear'])),flush=True)
    dt=1./source['fps'];motion={}
    for side in rigs:
        angles=np.array([[h['angles'].get(b,{}).get(n,0.) for ch in rigs[side].chains for b,n,*_ in ch.dofs]
            for frame in source['frames'] for h in [frame['hands'][side]]])
        wrist=np.array([f['hands'][side]['wrist'] for f in source['frames']])
        native={}
        for order,name in ((1,'speed'),(2,'acceleration'),(3,'jerk')):
            a=np.diff(angles,n=order,axis=0)/dt**order
            w=np.diff(wrist,n=order,axis=0)/dt**order
            native[name+'_rad']=dict(maximum=float(np.max(abs(a))),rms=float(np.sqrt(np.mean(a*a))))
            native[name+'_wrist_m']=dict(maximum=float(np.max(np.linalg.norm(w,axis=1))),
                rms=float(np.sqrt(np.mean(w*w))))
        native['max_wrist_angular_speed_rad_s']=max(rotation_angle(a['hands'][side]['root']['rot'],
            b['hands'][side]['root']['rot'])/dt for a,b in zip(source['frames'],source['frames'][1:]))
        native['maximum_joint_limit_excess_rad']=float(max(0.,np.max(rigs[side].lo-angles),
            np.max(angles-rigs[side].hi)))
        motion[side]=native
    report=dict(schema='short-hand-physical-gate-skin-audit/v1',source_sha256=sha(args.source),
        source_sound_ledger_unchanged=True,physical_gate_evidence_revalidated=True,
        no_audio_changed=True,hand_model_id=HAND_MODEL_ID,scale=scale,
        subdivision_levels=2,scope='Selected actual-skin/key, self and motion samples; both quad diagonals',
        summary=summarize(rows),motion=motion,records=rows,seconds=time.monotonic()-begin,
        performance_accepted=False,continuous_time_certified=False,
        foot_actuation_validated=False,naturalness_validated=False)
    report['front_region_summary']=dict(
        contacts=sum(len(r.get('front_region_contacts',[])) for r in rows),
        fulfilled=sum(d['fulfilled'] for r in rows for d in r.get('front_region_contacts',[])))
    report['all_declared_samples_clear']=all(
        r['geometry_clear'] and r.get('front_region_contacts_clear',True)
        and all(d['fulfilled'] for d in r['obligations']) for r in rows)
    save(directory/'SKIN_MOTION_AUDIT.json',report)
    print('SHORT_HAND_SKIN_AUDIT',json.dumps(report['summary']),flush=True)
    print('FRONT_REGION_CONTACTS',json.dumps(report['front_region_summary']),flush=True)
    print('SAMPLED_SKIN_ACTION_PASS' if report['all_declared_samples_clear'] else
          'SAMPLED_SKIN_ACTION_FAIL; PERFORMANCE_NOT_ACCEPTED',flush=True)
    return report['all_declared_samples_clear']


if __name__=='__main__':raise SystemExit(0 if main() else 2)
