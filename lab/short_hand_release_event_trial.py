"""Digit-only duty-boundary collocation counterexperiment; never production replay.

Keep the native endpoints, physical plan and all limits. Freeze wrist and all
other digit coordinates at their existing interpolated event pose. An extra
nonuniform knot is a DIFFERENT diagnostic trajectory, not validation of native
linear replay or an all-time clearance/comfort certificate.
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
from blockout.rig.motion import interpolate_complete_frame,rotation_angle,bend_plane_angle
from blockout.rig.pose_io import require_current_hand_model
from blockout.rig.skin_contact import pose_vector,restore_pose
from blockout.skin import Skin
from blockout.piano_geometry import scene_from_animation
from blockout import piano
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_playing_audit import evaluate_vertices
from lab.short_hand_window_action import reconcile_frame
from lab.short_hand_feasibility_trial import reconstruct_boundary
from lab.skin_action_trial import original_duties
from lab.native_joint_path_trial import publish,sha


def rates(first,second,side,rig):
    dt=second['t']-first['t']
    if not dt>0:raise ValueError('Strictly increasing physical times required')
    x,y=pose_vector(rig,first['hands'][side]),pose_vector(rig,second['hands'][side])
    a,b=first['hands'][side],second['hands'][side]
    joint=float(np.max(np.abs(y[6:]-x[6:]))/dt)
    wrist=float(np.linalg.norm(y[:3]-x[:3])/dt)
    rotation=rotation_angle(a['root']['rot'],b['root']['rot'])/dt
    elbow=bend_plane_angle(second['body']['shoulders'][side],b['root']['pos'],b['elbow'],a['elbow'])/dt
    return dict(dt=dt,joint_rad_s=joint,wrist_m_s=wrist,rotation_rad_s=rotation,
                elbow_rad_s=elbow,clear=joint<=12+1e-6 and wrist<=.8+1e-6
                and rotation<=4+1e-6 and elbow<=4+1e-6)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--side',choices=('L','R'),default='R')
    p.add_argument('--segment',type=int,default=2)
    p.add_argument('--source-id',type=int,default=1611)
    p.add_argument('--passes',type=int,default=4)
    args=p.parse_args();directory=args.directory.resolve();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    a=json.loads((directory/'display.anim.json').read_text())
    view=json.loads((directory/'duty_source.anim.json').read_text())
    result=json.loads((directory/'RESULT.json').read_text())
    require_current_hand_model(a);require_current_hand_model(view)
    if a.get('speed',1.)!=1. or a['hand_scale']!=.7284:raise ValueError('Unchanged original clock/anatomy required')
    i,side=args.segment,args.side
    if not 0<=i<len(a['frames'])-1:raise ValueError('Two available native endpoints required')
    if len(result['records'])<=i+1 or not all(result['records'][n]['report']['accepted'] for n in (i,i+1)):
        raise ValueError('Both endpoints must have accepted solver geometry')
    rigs={s:HandRig(s) for s in 'LR'};rig=rigs[side];skin=Skin(side,scale=.7284);surface,_=surface_geometry(skin)
    ends=[copy.deepcopy(a['frames'][n]) for n in (i,i+1)]
    endpoint_actions=[reconcile_frame(a,view,f,side,skin,surface) for f in ends]
    rows=[r for r in view['key_action_ledger']['records'] if r['source']['source_id']==args.source_id and r['hand']==side]
    if len(rows)!=1:raise ValueError('Unique original source voice required')
    source=rows[0]['source'];cutoff=float(source['end']-.02)
    # One microsecond inside the unchanged held gate avoids declaring an idle
    # site an action pass. This is not a shifted source gate.
    event_t=cutoff-view['start']-1e-6
    fraction=(event_t-ends[0]['t'])/(ends[1]['t']-ends[0]['t'])
    if not 0<fraction<1:raise ValueError('Original held boundary must lie inside this native segment')
    base=interpolate_complete_frame(*ends,fraction,rigs)
    duties=[d for d in original_duties(view,base,side) if d['source_id']==args.source_id]
    if len(duties)!=1 or not duties[0]['assigned'] or duties[0]['digit'] is None:
        raise ValueError('Event must retain unambiguous original owned held duty')
    digit,pitch=duties[0]['digit'],duties[0]['pitch']
    x=pose_vector(rig,base['hands'][side]);lo,hi=rig.lo.copy(),rig.hi.copy()
    dofs=[(b,d) for c in rig.chains for b,d,*_ in c.dofs]
    free=np.array([int(b.split('-')[0][-1])==digit for b,_ in dofs])
    # Tighten a local experimental instance; never broaden anatomical limits or
    # mutate the shared rig/model. Non-contact coordinates stay exactly fixed.
    rig.lo[~free]=x[6:][~free];rig.hi[~free]=x[6:][~free]
    candidate=copy.deepcopy(base);candidate['keys'][str(pitch)]=1.
    dt=min(event_t-ends[0]['t'],ends[1]['t']-event_t)
    report,hand=restore_pose(rig,skin,surface,candidate['hands'][side],
        scene_from_animation(a,candidate,music_desk=True),candidate['body']['shoulders'][side],
        pose_vector(rig,ends[0]['hands'][side]),pose_vector(rig,ends[1]['hands'][side]),dt,
        previous_hand=ends[0]['hands'][side],following_hand=ends[1]['hands'][side],
        allow_wrist=False,allow_rotation=False,iterations=50,passes=args.passes,
        feasibility_iterations=100,rolling_contacts=[(digit,pitch)],skin_pair_mode='complete_interior',
        rolling_depth_ranges={digit:piano.contact_depth_ranges(candidate['hands'][side],a['contact_depth_policy'])[digit]})
    if report['accepted']:
        candidate['hands'][side]=hand
    elif 'numerical_iterate' in report:
        candidate=reconstruct_boundary(dict(frames=[candidate]),report,rig,candidate)
    candidate['body']['elbows'][side]=candidate['hands'][side]['elbow']
    rig.lo,rig.hi=lo,hi
    y=pose_vector(rig,candidate['hands'][side])
    if not np.allclose(y[:3],x[:3],rtol=0.,atol=1e-12) or not np.array_equal(candidate['hands'][side]['root']['rot'],base['hands'][side]['root']['rot']):
        raise ValueError('Frozen event wrist was altered')
    if not np.allclose(y[6:][~free],x[6:][~free],rtol=0.,atol=1e-12):
        raise ValueError('A non-selected digit was altered')
    if not np.array_equal(candidate['hands']['L' if side=='R' else 'R'],base['hands']['L' if side=='R' else 'R']):
        raise ValueError('Other hand altered')
    event_action=reconcile_frame(a,view,candidate,side,skin,surface)
    patched=[ends[0],candidate,ends[1]]
    native_rates=[rates(*ends,side,rig)];event_rates=[rates(u,v,side,rig) for u,v in zip(patched,patched[1:])]
    sites=set(np.linspace(ends[0]['t'],ends[1]['t'],9).tolist()+[event_t])
    # Also probe both sides of the exact eligibility cutoff, without forcing
    # either side to inherit a mislabeled action obligation.
    for t in (cutoff-view['start']-1e-5,cutoff-view['start']+1e-5):
        if ends[0]['t']<t<ends[1]['t']:sites.add(t)
    audits=[]
    for t in sorted(sites):
        native=interpolate_complete_frame(*ends,(t-ends[0]['t'])/(ends[1]['t']-ends[0]['t']),rigs)
        u,v=(patched[:2] if t<=event_t else patched[1:])
        altered=interpolate_complete_frame(u,v,(t-u['t'])/(v['t']-u['t']),rigs)
        row=dict(t=t,absolute_time=view['start']+t)
        for name,f in [('native',native),('event_knot',altered)]:
            vertices=surface[0]@skin.from_frame(f['hands'][side])
            row[name]=evaluate_vertices(view,f,side,vertices,skin,surface)
        audits.append(row)
        print(json.dumps(dict(t=t,held=row['event_knot']['eligible'],native_clear=row['native']['sampled_action_clear'],event_clear=row['event_knot']['sampled_action_clear'],event_geometry=row['event_knot']['geometry_clear'],event_depths=[d['independent_skin_depth'] for d in row['event_knot']['obligations']])),flush=True)
    out.mkdir(parents=True,exist_ok=False)
    display=copy.deepcopy(a);display['frames']=patched
    display.update(diagnostic_only=True,performance_accepted=False,diagnostic_scope='Nonuniform digit-only collocation; NOT native 24fps playback or a performance')
    publish(out/'event_path.anim.json',display)
    files=[Path(__file__),directory/'display.anim.json',directory/'RESULT.json',directory/'duty_source.anim.json',ROOT/'lab/short_hand_window_action.py',ROOT/'lab/short_hand_playing_audit.py',ROOT/'lab/native_joint_path_audit.py',ROOT/'blockout/rig/skin_contact.py',ROOT/'blockout/rig/motion.py',ROOT/'blockout/skin_action.py']
    clear=bool(report['accepted'] and event_action['audit']['sampled_action_clear']
        and all(r['clear'] for r in event_rates) and all(r['event_knot']['geometry_clear']
        and r['event_knot']['front_region_contacts_clear']
        and all(d['fulfilled'] for d in r['event_knot']['obligations']) for r in audits))
    publish(out/'RESULT.json',dict(schema='short-hand-digit-only-release-event/v1',status='reported',side=side,segment=i,source_id=args.source_id,digit=digit,pitch=pitch,physical_end=source['end'],held_cutoff=cutoff,event_absolute_time=view['start']+event_t,event_fraction=fraction,solver_report=report,event_action=event_action,endpoint_actions=endpoint_actions,native_rates=native_rates,event_rates=event_rates,records=audits,input_sha256={str(f.relative_to(ROOT)):sha(f) for f in files},sampled_event_geometry_and_eligible_duties_clear=clear,original_native_endpoints_unchanged=True,other_event_digits_and_wrist_frozen=True,native_replay_validated=False,continuous_time_certified=False,actual_blender_audited=False,naturalness_validated=False,performance_accepted=False,rig_promoted=False))
    print('DIGIT_EVENT_SAMPLED_CLEAR; NOT_NATIVE_OR_PERFORMANCE_ACCEPTANCE' if clear else 'DIGIT_EVENT_SAMPLED_FAIL; PERFORMANCE_NOT_ACCEPTED',flush=True)
    return clear

if __name__=='__main__':raise SystemExit(0 if main() else 2)
