"""Chronological actual-short-skin repair; stops on the first failed physical gate.

Input is immutable. No candidate is a performance until every frame, transition,
interhand/body gate and motion/naturalness review passes. Fixed engineering rate
bounds are not measured human comfort. The source soundtrack/score stay intact.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import time

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout import midi,feeling
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import restore_pose,pose_vector
from blockout.rig.playing_posture import audit_playing_posture
from blockout.rig.skeleton import HAND_MODEL_ID
from blockout.rig.pose_io import require_current_hand_model
from blockout.piano_geometry import scene_from_animation
from blockout.skin_action import skin_key_action
from lab.short_hand_playing_audit import physical_gate_view,evaluate_vertices
from lab.skin_action_trial import original_duties
from lab.normal_hand_delivery import save,sha


def surface_geometry(skin):
    op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    weights=np.asarray(op@skin.weights)
    diagonals=[np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
               np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
    distal={}
    for digit in range(1,6):
        ids=np.flatnonzero(weights[:,skin.bone_index[f'finger{digit}-3']]>.2)
        mapping=np.full(op.shape[0],-1,dtype=int);mapping[ids]=np.arange(len(ids))
        triangles=mapping[np.concatenate([t[np.isin(t,ids).all(1)] for t in diagonals])]
        distal[digit]=(ids,triangles)
    return (op,faces),distal


def derive_actions(animation,frame,side,skin,surface,distal):
    """Infer hinge travel from fixed achieved skin, including release/preparation.

    Does not invent key motion from the score. Cross-hand pitches are combined
    only by achieved maximum; separate interhand contact checks remain required.
    """
    vertices=np.asarray(surface[0]@skin.from_frame(frame['hands'][side]))
    actions={}
    for digit,(ids,triangles) in distal.items():
        for key in animation['keyboard']:
            pitch=int(key['pitch'])
            half=float(key['w'])/2
            # Safe broad phase: entire distal surface AABB must overlap finite
            # key width/depth. Triangle interiors stay within their vertex AABB.
            v=vertices[ids]
            if v[:,0].max()<key['x']-half or v[:,0].min()>key['x']+half:
                continue
            if v[:,1].max()<key['y0'] or v[:,1].min()>.150:
                continue
            action=skin_key_action(v,lambda d,p=pitch:scene_from_animation(animation,
                dict(frame,keys={**frame['keys'],str(p):d}),music_desk=True),pitch,triangles=triangles)
            if action.depth>0:
                actions[str(pitch)]=max(actions.get(str(pitch),0.),action.depth)
    return actions


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--key-plan',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--iterations',type=int,default=50)
    parser.add_argument('--passes',type=int,default=3,
                        help='Witness-refresh passes; new final witnesses need another solve pass')
    parser.add_argument('--feasibility-iterations',type=int,default=0,
                        help='Opt-in bounded feasibility evaluations per pass; production unchanged')
    args=parser.parse_args()
    if args.iterations < 1 or args.passes < 1:
        parser.error('Positive iteration and witness-refresh budgets required')
    if args.feasibility_iterations < 0:
        parser.error('--feasibility-iterations must be nonnegative')
    source_path=args.source.resolve();directory=args.out.resolve()
    source=json.loads(source_path.read_text())
    require_current_hand_model(source)
    if not source.get('frames'):
        raise ValueError('At least one original short-hand frame required')
    if source['hand_scale']!=.7284 or source.get('speed',1.)!=1.:
        raise ValueError('Immutable physical clock and normal short-hand scale required')
    directory.mkdir(parents=True,exist_ok=False)
    music=ROOT/'examples/piano/knights_suite.mid'
    _,downbeats=midi.beats(str(music),1.)
    chart=feeling.Chart(str(music.with_suffix('.feeling.json')),downbeats)
    notes,_=feeling.perform(midi.read(str(music)),chart,0)
    if [[n.start,n.end,n.pitch,n.velocity,n.track] for n in notes] != json.loads((source_path.parent/'notes.json').read_text()):
        raise ValueError('Exact performed touch/timing attributes do not reproduce the source sound ledger')
    plan=json.loads(args.key_plan.read_text())
    # Recompile ownership/fingers: merely replacing a release plan in an old
    # animation would silently retain stale assignment/history. Changed gates
    # before this crop therefore disqualify an end-to-end history certificate.
    from blockout import piano
    # Match the frozen input's pedal profile, including ownership costs and
    # preparation/reset durations. A bare MIDI Note loses performed touch.
    piano.FREE_CONTROL=True
    piano.FINGER_CONTINUITY=True
    piano.SOLVED_FREE_CARRY=True
    piano.WRIST_CARRY=True
    piano.STRICT_HELD_ORDER=True
    piano.NATIVE_FREE_REST=True
    piano.SOLVED_CARRY_FIXED_WRIST=True
    piano.WRIST_MODEL=False
    piano.RIG_W={**piano.RIG_W,'free':.02}
    score=piano.compile_score(notes,key_action_plan=plan,preserve_source_holds=True)
    fresh={r['source']['source_id']:r for r in score.action_ledger['records']}
    old=source['physical_key_plan']['groups']
    changes=[a['group_id'] for a,b in zip(old,plan['groups']) if a['end']!=b['end']]
    for before in source['key_action_ledger']['records']:
        if before['source']['start']>=source['start']-.5 and before['source']['start']<source['start']+len(source['frames'])/source['fps']:
            after=fresh[before['source']['source_id']]
            if before['hand']!=after['hand'] or [r['finger'] for r in before['scheduled_actions']]!=[r['finger'] for r in after['scheduled_actions']]:
                raise ValueError('Revised release evidence changes visible/adjacent assignments; regenerate native solve')
    if 'contact_depth_policy' not in source:
        raise ValueError('Regenerate native solve with frozen front-key contact regions')
    animation=copy.deepcopy(source)
    animation['physical_key_plan']=plan
    view=physical_gate_view(animation,notes)
    animation['performance_accepted']=False
    animation['qa_from_source_stale_after_skin_repair']=animation.pop('qa',None)
    rigs={s:HandRig(s) for s in ('L','R')}
    skins={s:Skin(s,scale=.7284) for s in rigs}
    geometry={s:surface_geometry(skins[s]) for s in rigs}
    files=[Path(__file__),ROOT/'blockout/rig/skin_contact.py',ROOT/'blockout/skin_action.py',
           ROOT/'blockout/hand_model/skin_bind.npz',ROOT/'blockout/hand_model/skeleton.json']
    protocol=dict(source_sha256=sha(source_path),key_plan_sha256=sha(args.key_plan),
        hand_model_id=HAND_MODEL_ID,hand_scale=.7284,source_audio_unchanged=True,
        source_sound_ledger_unchanged=True,physical_gate_changes=changes,
        before_crop_release_history_requires_fresh_solve=bool(changes),
        wrist_attitude_locked=True,finite_skin_contact=True,chronological=True,
        contact_depth_policy=source['contact_depth_policy'],
        frames=len(animation['frames']),fps=animation['fps'],iterations=args.iterations,
        witness_refresh_passes=args.passes,
        feasibility_iterations=args.feasibility_iterations,
        rate_bounds=dict(joints_rad_s=12.,wrist_m_s=.8,wrist_rad_s=4.,elbow_rad_s=4.),
        code_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},
        performance_accepted=False,continuous_time_certified=False,naturalness_validated=False)
    save(directory/'PROTOCOL.json',protocol)
    rows=[];start=time.monotonic();failed=None
    for i,frame in enumerate(animation['frames']):
        reports={}
        # Both physical hand solutions share the same required held-key scene.
        proposed=copy.deepcopy(frame)
        duties={s:[(d['digit'],d['pitch']) for d in original_duties(view,frame,s)] for s in rigs}
        if any(digit is None for values in duties.values() for digit,_ in values):
            failed=dict(frame=i,reason='Unknown physical duty owner');break
        for values in duties.values():
            for digit,pitch in values:proposed['keys'][str(pitch)]=1.
        scene=scene_from_animation(animation,proposed,music_desk=True)
        for side,rig in rigs.items():
            before=None if i==0 else animation['frames'][i-1]['hands'][side]
            after=None if i+1==len(animation['frames']) else source['frames'][i+1]['hands'][side]
            prior=None if i<2 else animation['frames'][i-2]['hands'][side]['root']['pos']
            report,hand=restore_pose(rig,skins[side],geometry[side][0],frame['hands'][side],scene,
                frame['body']['shoulders'][side],None if before is None else pose_vector(rig,before),
                None if after is None else pose_vector(rig,after),1./animation['fps'],
                allow_wrist=True,allow_rotation=False,max_joint_speed=12.,max_wrist_speed=.8,
                wrist_range=.035,iterations=args.iterations,passes=args.passes,previous_hand=before,
                feasibility_iterations=args.feasibility_iterations,
                following_hand=after,preceding_wrist=prior,max_wrist_acceleration=10.,
                max_root_speed=4.,max_elbow_speed=4.,triangle_mode='sat',
                rolling_contacts=duties[side],skin_pair_mode='complete_interior',
                rolling_depth_ranges={digit: piano.contact_depth_ranges(
                    frame['hands'][side],source['contact_depth_policy'])[digit]
                    for digit,_ in duties[side]})
            reports[side]=report
            if not report.get('accepted'):
                failed=dict(frame=i,side=side,reason='Finite skin/temporal solver rejected',report=report)
                break
            frame['hands'][side]=hand
            frame['body']['elbows'][side]=hand['elbow']
        if failed is not None:break
        frame['keys']={}
        for side in rigs:
            actions=derive_actions(animation,frame,side,skins[side],*geometry[side])
            for key,depth in actions.items():frame['keys'][key]=max(frame['keys'].get(key,0.),depth)
        audits={}
        for side in rigs:
            surface=geometry[side][0]
            vertices=np.asarray(surface[0]@skins[side].from_frame(frame['hands'][side]))
            audits[side]=evaluate_vertices(view,frame,side,vertices,skins[side],surface)
        posture=audit_playing_posture(dict(hand_scale=.7284,frames=[frame]))
        clear=all(r['geometry_clear'] and (not r['eligible'] or r['sampled_action_clear']) for r in audits.values()) and posture['passed']
        row=dict(frame=i,time=source['start']+frame['t'],solver=reports,audits=audits,posture=posture,
                 sampled_frame_passed=clear,interhand_body_certified=False)
        rows.append(row);save(directory/'PROGRESS.json',rows)
        print('SHORT_HAND_CONTINUOUS_SAMPLE',json.dumps(dict(frame=i,passed=clear)),flush=True)
        if not clear:
            failed=dict(frame=i,reason='Independent skin/key/posture audit rejected');break
    save(directory/'RESULT.json',dict(protocol=protocol,records=rows,first_failure=failed,
        repaired_frames=sum(r['sampled_frame_passed'] for r in rows),seconds=time.monotonic()-start,
        all_sampled_frames_clear=failed is None,performance_accepted=False,
        remaining_gates=['fresh pre-crop history','interhand/body','all transition samples',
                         'continuous path/speed/acceleration/jerk','actual-render parity','naturalness review']))
    if failed is None:
        save(directory/'candidate.anim.json',animation)
    else:
        save(directory/'failed_numerical_iterate.anim.json',animation)
    print('SHORT_HAND_CONTINUOUS_RESULT',json.dumps(dict(first_failure=failed and {k:v for k,v in failed.items() if k!='report'},
        repaired_frames=sum(r['sampled_frame_passed'] for r in rows),performance_accepted=False)),flush=True)


if __name__=='__main__':main()
