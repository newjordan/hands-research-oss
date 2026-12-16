"""Off-collocation audit of an additive C2 idle-abduction correction.

No optimizer; frozen 2 degree magnitude from the native static witnesses. Original
source ownership, every other joint, keys, wrist and body retained. Both hands
interpolate through complete-frame context. No continuous-time/style certificate.
"""
import copy,json,os,sys
from pathlib import Path
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[n]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_complete_frame
from blockout.rig.skin_contact import pose_vector
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.mesh_self import quad_self_intersections
from lab.skin_audit import hand_audit,quad_triangles
from lab.native_relaxation_trial import rebuild
from lab.contact_feasibility_trial import save,sha
from lab.skin_action_trial import original_duties,original_releases

ART=ROOT/'artifacts/realism/two_hand_context_20261013'
SOURCE=ROOT/'artifacts/realism/c2_contact_20261013/challenge30_final_source.anim.json'


def offset(time,first,last,ramp=.25):
    """Two-degree plateau, quintic C2 zero-offset joins at cropped boundaries."""
    u=max(0.,min(1.,(time-first)/ramp,(last-time)/ramp))
    return np.deg2rad(2.)*(10*u**3-15*u**4+6*u**5)


def correction(frame,rig,first,last):
    hand=frame['hands']['L'];q=pose_vector(rig,hand)[6:]
    if hand['assigned_keys'][2] is not None:raise ValueError('Idle correction cannot move an assigned finger')
    q[rig.sl[2]]+=offset(frame['t'],first,last)
    if np.any(q<rig.lo-1e-9)or np.any(q>rig.hi+1e-9):raise ValueError('Offset violates native anatomy')
    candidate=copy.deepcopy(frame);candidate['hands']['L']=rebuild(rig,hand,q)
    if candidate['hands']['L']['root']!=hand['root']or candidate['hands']['L']['elbow']!=hand['elbow']:
        raise ValueError('Offset changed wrist or arm')
    return candidate


def audit(source,frame,skin,surface):
    op,faces=surface;v=op@skin.from_frame(frame['hands']['L'])
    scene=scene_from_animation(source,frame,music_desk=True)
    ins=hand_audit(v,quad_triangles(faces),scene);slf=quad_self_intersections(v,faces)
    return dict(instrument=ins,self_intersections=slf['unexpected_surface_intersections'],
        degenerate=slf['degenerate_triangles'],clear=bool(ins['instrument_clear']and slf['surface_intersection_clear']))


def main():
    source=json.loads(SOURCE.read_text());rigs={s:HandRig(s)for s in ('L','R')}
    skin=Skin('L',scale=.7284);surface=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    first,last=source['frames'][0]['t'],source['frames'][-1]['t']
    metadata=dict(status='reported',source_sha256=sha(SOURCE),
        inputs_sha256={p.relative_to(ROOT).as_posix():sha(p)for p in [Path(__file__),ROOT/'blockout/rig/motion.py',
            ROOT/'lab/native_relaxation_trial.py',ROOT/'artifacts/realism/two_hand_context_20261013/abduction_measurements.json']},
        offset_degrees=2.,ramp_seconds=.25,intervals=[29,30,41,42,53,54],fractions=[.25,.5,.75],
        scope='LEFT skin/solid off-collocation; both hands context, NOT interhand audited',
        performance_accepted=False,rig_promoted=False,comfort_validated=False,continuous_time_certified=False)
    save(ART/'abduction_path_manifest.json',metadata)
    animation=copy.deepcopy(source)
    for i,f in enumerate(source['frames']):
        if any(d['digit']==3 for d in original_duties(source,f,'L')):
            raise ValueError('Original source duty owns correction digit')
        animation['frames'][i]=correction(f,rigs['L'],first,last)
    animation['experiment_provenance']=dict(status='diagnostic_only',scope='C2 additive LEFT idle offset; total path still linear',
        performance_accepted=False,rig_promoted=False)
    save(ART/'abduction_c2offset.anim.json',animation)
    rows=[];sample_frames=[]
    for i in metadata['intervals']:
        for u in metadata['fractions']:
            a,b=source['frames'][i:i+2];baseline=interpolate_complete_frame(a,b,u,rigs)
            candidate=correction(baseline,rigs['L'],first,last)
            for duty in original_duties(source,candidate,'L'):
                if duty['digit']==3:raise ValueError('Midpoint original duty owns idle finger')
                d=duty['digit']-1
                if baseline['hands']['L']['fingers'][d]!=candidate['hands']['L']['fingers'][d]:
                    raise ValueError('Idle correction altered an original held digit')
            control=audit(source,baseline,skin,surface);trial=audit(source,candidate,skin,surface)
            row=dict(interval=i,fraction=u,t=candidate['t'],control=control,candidate=trial,
                original_duties=original_duties(source,candidate,'L'),original_releases=original_releases(source,candidate,'L'))
            rows.append(row);sample_frames.append(candidate)
            save(ART/f'offset_interval{i}_{int(u*100)}.json',row)
            print(json.dumps(dict(interval=i,fraction=u,control_self=control['self_intersections'],
                candidate_self=trial['self_intersections'],candidate_penetration_mm=trial['instrument']['maximum_penetration_mm'],
                candidate_clear=trial['clear'])),flush=True)
    diagnostic=copy.deepcopy(source);diagnostic['frames']=sample_frames
    diagnostic['experiment_provenance']=dict(scope='18 real-time off-collocation samples; not playback frames',
        performance_accepted=False,rig_promoted=False)
    save(ART/'abduction_offcollocation.anim.json',diagnostic)
    summary=dict(samples=len(rows),control_clear=sum(r['control']['clear']for r in rows),
        candidate_clear=sum(r['candidate']['clear']for r in rows),
        maximum_penetration_mm=max(r['candidate']['instrument']['maximum_penetration_mm']for r in rows),
        maximum_self_intersections=max(r['candidate']['self_intersections']for r in rows))
    save(ART/'abduction_path_measurements.json',dict(**metadata,records=rows,summary=summary,
        full_window_audited=False,source_joins_audited=False,source_hold_actuation_repaired=False))
    print(json.dumps(summary),flush=True)
    print('OFFCOLLOCATION_CLEARANCE_ONLY; PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')

if __name__=='__main__':main()
