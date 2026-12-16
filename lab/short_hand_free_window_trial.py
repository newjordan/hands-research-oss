"""Restore a short-hand boundary against explicit proposed free-digit neighbors.

Not a performance substitution: replacing a following pose is allowed ONLY in a
fresh window candidate, whose actual adjacent frames must subsequently be solved
and audited. The original source duties, scale, clock and joint/rate bounds remain.
This tests the stale free-digit following-pose obstruction; never calls a relaxed
original endpoint pass accepted playing.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout import midi, piano
from blockout.piano_geometry import scene_from_animation
from blockout.rig.hand import HandRig
from blockout.rig.pose_io import require_current_hand_model
from blockout.rig.skin_contact import pose_vector, restore_pose
from blockout.skin import Skin
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import evaluate_vertices
from lab.short_hand_continuous_skin_repair import surface_geometry, original_duties
from lab.short_hand_feasibility_trial import SOURCE, reconstruct_boundary
from lab.short_hand_playing_audit import physical_gate_view


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--side', choices=('L', 'R'), default='R')
    p.add_argument('--free-digits', default='1,4')
    p.add_argument('--rest', choices=('zero', 'comfort'), default='zero')
    p.add_argument('--frames', type=int, default=3)
    p.add_argument('--passes', type=int, default=4)
    p.add_argument('--iterations', type=int, default=50)
    p.add_argument('--feasibility', type=int, default=100)
    p.add_argument('--free-policy', choices=('strict','when-unheld'), default='strict',
                   help='Experimental window proposal; never reset a held digit')
    args = p.parse_args()
    digits = set(map(int,args.free_digits.split(',')))
    if not digits or not digits <= {1,2,3,4,5} or min(args.frames,args.passes,args.iterations,args.feasibility)<1:
        p.error('Nonempty legal digits and positive budgets required')
    if args.out.exists():
        p.error('Exclusive output directory required')
    a = json.loads((SOURCE/'performance.anim.json').read_text())
    require_current_hand_model(a)
    if not 2<=args.frames<=len(a['frames']):
        p.error('At least two original frames required')
    side = args.side
    rig, skin = HandRig(side), Skin(side,scale=.7284)
    surface,_ = surface_geometry(skin)
    notes=[midi.Note(*r) for r in json.loads((SOURCE/'notes.json').read_text())]
    view=physical_gate_view(a,notes)
    proposal=copy.deepcopy(a)
    proposal['frames']=proposal['frames'][:args.frames]
    dofs=[(b,d) for c in rig.chains for b,d,*_ in c.dofs]
    rest=np.clip(np.zeros(len(dofs)) if args.rest=='zero' else rig.q_rest,rig.lo,rig.hi)
    original={}
    for i,frame in enumerate(proposal['frames']):
        duties=[(d['digit'],d['pitch']) for d in original_duties(view,frame,side)]
        held={d for d,_ in duties}
        if None in held:
            raise ValueError('Original physical duty owner must be known')
        if digits & held and args.free_policy=='strict':
            raise ValueError(f'Proposed free digit is held in frame {i}: {held & digits}')
        original[i]=copy.deepcopy(frame['hands'][side]['angles'])
        state=pose_vector(rig,frame['hands'][side])
        for j,(bone,dof) in enumerate(dofs):
            if int(bone.split('-')[0][-1]) in digits-held:
                state[j+6]=rest[j]
        h=frame['hands'][side]
        _,_,points=rig.points(state,np.asarray(h['root']['rot']))
        h.update(angles=rig.angles(state),fingers=np.asarray(points).tolist(),
                 pads=np.asarray(rig.effectors(points,rig._rots)).tolist())
    protocol=dict(schema='short-hand-proposed-free-window/v1',side=side,
                  source_clock_preserved=True,anatomy='short-fingers-v1',hand_scale=.7284,
                  free_digits=sorted(digits),proposed_rest=args.rest,window_frames=args.frames,
                  free_policy=args.free_policy,held_digits_never_reposed_in_initialization=True,
                  original_following_replaced=True,following_is_unvalidated_window_candidate=True,
                  strict_frame_step_sec=1./a['fps'],max_joint_speed_rad_s=12.,
                  feasibility=args.feasibility,iterations=args.iterations,passes=args.passes,
                  scope='fresh proposed-window boundary; all neighbors must be independently repaired',
                  input_sha256={f.relative_to(ROOT).as_posix():sha(f) for f in
                      [Path(__file__),SOURCE/'performance.anim.json',SOURCE/'KEY_PLAN.json',
                       ROOT/'blockout/rig/skin_contact.py',ROOT/'blockout/hand_model/skin_bind.npz']})
    args.out.mkdir(parents=True,exist_ok=False)
    publish(args.out/'PROTOCOL.json',protocol)
    publish(args.out/'initial_window.anim.json',proposal)
    records=[]
    # One actual chronological pass. No acceptance of a boundary skips the next
    # frame: the following reference is always saved in the proposed window.
    for i,frame in enumerate(proposal['frames']):
        duties=[(d['digit'],d['pitch']) for d in original_duties(view,frame,side)]
        previous=proposal['frames'][i-1]['hands'][side] if i else None
        following=proposal['frames'][i+1]['hands'][side] if i+1<args.frames else None
        for digit,pitch in duties:
            frame['keys'][str(pitch)]=1.
        report,h=restore_pose(rig,skin,surface,frame['hands'][side],
            scene_from_animation(a,frame,music_desk=True),frame['body']['shoulders'][side],
            None if previous is None else pose_vector(rig,previous),
            None if following is None else pose_vector(rig,following),1./a['fps'],
            iterations=args.iterations,passes=args.passes,feasibility_iterations=args.feasibility,
            previous_hand=previous,following_hand=following,allow_rotation=False,
            rolling_contacts=duties,skin_pair_mode='complete_interior',
            rolling_depth_ranges={d:piano.contact_depth_ranges(frame['hands'][side],a['contact_depth_policy'])[d]
                                  for d,_ in duties})
        if report['accepted']:
            frame['hands'][side]=h
            frame['body']['elbows'][side]=h['elbow']
        elif 'numerical_iterate' in report:
            # Original anatomy/rotation invariants; explicit candidate coordinate
            # origin is THIS proposed frame, not necessarily original frame0.
            frame=reconstruct_boundary(dict(frames=[copy.deepcopy(frame)]),report,rig,frame)
        vertices=surface[0]@skin.from_frame(frame['hands'][side])
        audit=evaluate_vertices(view,frame,side,vertices,skin,surface)
        records.append(dict(frame=i,report=report,independent_cpu=audit))
        publish(args.out/f'FRAME_{i}.json',records[-1])
        print(json.dumps(dict(frame=i,geometry_accepted=report['accepted'],duty_clear=audit['sampled_action_clear'],
            self_intersections=audit['self_intersections'],key_triangles=audit['instrument']['triangle_intersections'])),flush=True)
        proposal['frames'][i]=frame
        if not report['accepted']:
            break
    result=dict(status='reported',protocol=protocol,records=records,
                completed_native_frames=len(records),
                unsolved_native_frames=list(range(len(records),args.frames)),
                geometry_accepted_frames=sum(r['report']['accepted'] for r in records),
                independent_original_duty_clear_frames=sum(r['independent_cpu']['sampled_action_clear'] for r in records),
                full_window_clear=len(records)==args.frames and all(r['independent_cpu']['sampled_action_clear'] for r in records),
                performance_accepted=False,rig_promoted=False,continuous_time_certified=False,
                original_following_preserved=False,naturalness_validated=False)
    # Unsolved tail proposals must not masquerade as reconstructed playback.
    # The complete initial window remains in initial_window.anim.json.
    proposal['frames']=proposal['frames'][:len(records)]
    proposal.update(diagnostic_only=True,performance_accepted=False,
        diagnostic_scope='Proposed free-digit window; native contact/speed and complete geometry unvalidated until independent checks')
    publish(args.out/'display.anim.json',proposal)
    publish(args.out/'duty_source.anim.json',view)
    publish(args.out/'MANIFEST.json',dict(side=side))
    publish(args.out/'RESULT.json',result)
    print('WINDOW_CPU_PASS; PERFORMANCE_NOT_ACCEPTED' if result['full_window_clear'] else 'WINDOW_CPU_FAIL; PERFORMANCE_NOT_ACCEPTED',flush=True)
    return result['full_window_clear']


if __name__=='__main__':
    raise SystemExit(0 if main() else 2)
