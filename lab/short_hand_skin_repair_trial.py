"""One frozen actual-skin contact repair; no promotion or pose substitution on failure."""
import copy
import json
import os
from pathlib import Path
import sys
import time
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout import midi
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import pose_vector,restore_pose
from blockout.rig.playing_posture import audit_playing_posture
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.skin_action import skin_key_action
from lab.native_joint_path_audit import evaluate_vertices
from lab.normal_hand_delivery import save,sha
from lab.short_hand_playing_audit import physical_gate_view


def main():
    directory=ROOT/'artifacts/realism/short_hand_playing_pedal_v2'
    path=directory/'performance.anim.json'
    a=json.loads(path.read_text())
    notes=[midi.Note(*r) for r in json.loads((directory/'notes.json').read_text())]
    # Stronger capture evidence supersedes the old whole-score plan. This
    # isolated duty is unchanged; do not relabel the earlier continuous solve.
    old_plan=a['physical_key_plan']
    revised=json.loads((directory/'KEY_PLAN_CAPTURE_v3.json').read_text())
    time0=a['start']+a['frames'][0]['t']
    for old,new in zip(old_plan['groups'],revised['groups']):
        if old['start']<=time0<max(old['end'],new['end']):
            if (old['start'],old['end'],old['source_ids']) != (new['start'],new['end'],new['source_ids']):
                raise ValueError('The isolated contact duty changed under revised capture evidence')
    duty_source={**a,'physical_key_plan':revised}
    view=physical_gate_view(duty_source,notes)
    frame=copy.deepcopy(a['frames'][0]);side='L';hand=frame['hands'][side]
    rig=HandRig(side);skin=Skin(side,scale=.7284)
    surface=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    # Full key travel is an explicit required boundary condition for this
    # contact feasibility trial, never exported as a skin-derived command.
    duties=[(f+1,p) for f,p in enumerate(hand['assigned_keys']) if p is not None and hand['activation'][f]>=.7]
    boundary=copy.deepcopy(frame)
    boundary['keys'].update({str(p):1. for _,p in duties})
    scene=scene_from_animation(a,boundary,music_desk=True)
    next_hand=a['frames'][1]['hands'][side]
    start=time.monotonic()
    report,candidate=restore_pose(rig,skin,surface,hand,scene,frame['body']['shoulders'][side],
        None,pose_vector(rig,next_hand),1./a['fps'],allow_wrist=True,allow_rotation=False,
        max_joint_speed=12.,max_wrist_speed=.8,wrist_range=.035,iterations=50,passes=2,
        following_hand=next_hand,max_root_speed=4.,max_elbow_speed=4.,triangle_mode='sat',
        rolling_contacts=duties,skin_pair_mode='complete_interior')
    frame['hands'][side]=candidate
    vertices=np.asarray(surface[0]@skin.from_frame(candidate))
    # A skin repair changes actual hinge travel. The proposed full-travel scene
    # is not an achieved command: infer it from the immutable repaired surface.
    weights=np.asarray(surface[0]@skin.weights)
    diagonals=[np.concatenate([surface[1][:,[0,1,2]],surface[1][:,[0,2,3]]]),
               np.concatenate([surface[1][:,[0,1,3]],surface[1][:,[1,2,3]]])]
    actions=[]
    for digit,pitch in duties:
        ids=np.flatnonzero(weights[:,skin.bone_index[f'finger{digit}-3']]>.2)
        mapping=np.full(len(vertices),-1,dtype=int);mapping[ids]=np.arange(len(ids))
        triangles=mapping[np.concatenate([t[np.isin(t,ids).all(1)] for t in diagonals])]
        action=skin_key_action(vertices[ids],lambda d,p=pitch:scene_from_animation(a,
            dict(frame,keys={**frame['keys'],str(p):d}),music_desk=True),pitch,triangles=triangles)
        frame['keys'][str(pitch)]=action.depth
        actions.append(dict(digit=digit,pitch=pitch,depth=action.depth,supported=action.supported,
            reason=action.reason))
    audit=evaluate_vertices(view,frame,side,vertices,skin,surface)
    posture=audit_playing_posture({**a,'frames':[frame]})
    save(directory/'SINGLE_CONTACT_SKIN_ACTION_REPAIR.json',dict(source_sha256=sha(path),side=side,frame=0,
        unchanged_hand_model=True,unchanged_wrist_attitude=True,required_full_travel_keys=duties,
        required_key_depths_are_boundary_conditions_not_actuation_proof=True,report=report,
        audit=audit,posture=posture,skin_derived_actions=actions,
        revised_plan_sha256=sha(directory/'KEY_PLAN_CAPTURE_v3.json'),
        original_full_animation_release_evidence_superseded=True,
        original_continuous_history_unvalidated=True,seconds=time.monotonic()-start,
        performance_accepted=False,naturalness_validated=False))
    if report['accepted'] and audit['sampled_action_clear'] and posture['passed']:
        save(directory/'single_contact_candidate.anim.json',{**duty_source,'frames':[frame],
            'performance_accepted':False,'scope':'one repaired sample, not a continuous performance'})
    print('SHORT_HAND_SINGLE_CONTACT_REPAIR',json.dumps(dict(accepted=report['accepted'],
        sampled_action_clear=audit['sampled_action_clear'],posture=posture['passed'])),flush=True)


if __name__=='__main__':main()
