"""Independent static and temporal-neighbour audit of the phase/skin witness.

This reports failure as data, not an optimizer success certificate. No mutation
of the candidate or source score; skin-derived key scenes are separate artifacts.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np

from blockout.mesh_self import quad_self_intersections
from blockout.skin import Skin
from blockout.rig.pose_io import require_current_hand_model, animation_hand_scale
from blockout.rig.skin_contact import pose_vector
from blockout.performer import UPPER_ARM, FOREARM
from lab.piano_random_probe import piano
from lab.piano_phase_skin_refit import evaluate as hard_audit
from lab.piano_phase_skin_refit import duties
from lab.short_hand_continuous_skin_repair import surface_geometry


def audit(source, candidate, frame_id, side):
    require_current_hand_model(source)
    require_current_hand_model(candidate)
    assert source['key_action_ledger'] == candidate['key_action_ledger']
    assert source['scheduled_note_events'] == candidate['scheduled_note_events']
    assert source['fingering'] == candidate['fingering']
    assert source['start'] == candidate['start'] and source['fps'] == candidate['fps']
    assert source['speed'] == candidate['speed']
    assert source['keyboard'] == candidate['keyboard']
    assert animation_hand_scale(source) == animation_hand_scale(candidate)
    assert len(source['frames']) == len(candidate['frames'])
    for i,(a,b) in enumerate(zip(source['frames'],candidate['frames'])):
        assert a['t']==b['t'] and a['keys']==b['keys']
        if i!=frame_id:
            assert a==b
        else:
            for s in a['hands']:
                if s!=side:
                    assert a['hands'][s]==b['hands'][s]
            assert a['body']['shoulders']==b['body']['shoulders']
    skin = Skin(side, scale=animation_hand_scale(source))
    surface, distal = surface_geometry(skin)
    rig = piano._rig(side)
    rows = {}
    for name, animation in [('baseline', source), ('candidate', candidate)]:
        frame = animation['frames'][frame_id]
        h = frame['hands'][side]
        vertices = surface[0] @ skin.from_frame(h)
        contact = hard_audit(animation, frame, side, h, skin, surface, distal)
        print('ACTION_AUDITED', name, flush=True)
        self_result = quad_self_intersections(vertices, surface[1])
        print('SELF_AUDITED', name, flush=True)
        q = pose_vector(rig, h)[6:]
        neighbors = []
        for j in (frame_id-1, frame_id+1):
            if 0 <= j < len(animation['frames']):
                other = animation['frames'][j]['hands'][side]
                oq = pose_vector(rig, other)[6:]
                neighbors.append(dict(frame=j,
                    joint_speed_max_rad_s=float(abs(q-oq).max()*animation['fps']),
                    wrist_speed_m_s=float(np.linalg.norm(np.array(h['wrist'])-other['wrist'])*animation['fps'])))
        bounds = dict(max_excess_deg=float(np.rad2deg(np.maximum(np.maximum(rig.lo-q, q-rig.hi),0.)).max()))
        required = duties(source, source['start']+frame['t'], side)
        held_ok = bool(required) and all(any(
            row['digit']==f+1 and row['pitch']==p and row['supported'] and row['depth']>=.8
            for row in contact['per_digit']) for f,p in required)
        expected = {p for _,p in required}
        unintended = {p:d for p,d in contact['actions'].items() if int(p) not in expected and d>=.5}
        shoulder = np.asarray(frame['body']['shoulders'][side])
        elbow, wrist = np.asarray(h['elbow']), np.asarray(h['wrist'])
        arm_error = float(max(abs(np.linalg.norm(elbow-shoulder)-UPPER_ARM),
                              abs(np.linalg.norm(wrist-elbow)-FOREARM))*1000)
        gates = dict(original_held_skin_depth_at_least_0_8=held_ok,
                     no_unintended_half_travel_keys=not unintended,
                     instrument_triangle_clear=contact['achieved_scene']['triangle_box_pairs']==0,
                     instrument_penetration_within_0_01mm=contact['achieved_scene']['max_penetration_mm']<=.01,
                     self_surface_crossing_clear=self_result['surface_intersection_clear'],
                     joint_bounds_preserved=bounds['max_excess_deg']<=1e-7,
                     arm_lengths_preserved=arm_error<=.01)
        rows[name] = dict(contacts=contact, self_intersections=self_result,
                         temporal_neighbors=neighbors, joint_bounds=bounds,
                         static_gates=gates, selected_hand_static_admission=all(gates.values()),
                         unintended_half_travel_keys=unintended, arm_length_error_mm=arm_error,
                         neighbor_joint_speed_within_limit=all(n['joint_speed_max_rad_s']<=piano.JOINT_SPEED_MAX for n in neighbors))
    return dict(status='reported', frame=frame_id, side=side, time=source['start']+source['frames'][frame_id]['t'],
                score_preserved=True, rows=rows, promoted=False,
                naturalness_reviewed=False, continuous_clearance=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--frame',type=int,default=18)
    p.add_argument('--side',choices=['L','R'],default='R')
    a=p.parse_args()
    source=json.loads(a.source.read_text()); candidate=json.loads(a.candidate.read_text())
    result=audit(source,candidate,a.frame,a.side)
    result['source_sha256']=hashlib.sha256(a.source.read_bytes()).hexdigest()
    result['candidate_sha256']=hashlib.sha256(a.candidate.read_bytes()).hexdigest()
    with a.out.open('x') as f: json.dump(result,f,indent=2);f.write('\n')
    for name, animation in [('baseline',source),('candidate',candidate)]:
        diagnostic=copy.deepcopy(animation)
        # An actual skin-derived scene, not the optimizer's hypothetical proposal.
        diagnostic['frames'][a.frame]['keys']=result['rows'][name]['contacts']['actions']
        camera=json.loads(Path('artifacts/realism/idle_velocity_visual_20261015_v4/baseline.camera.json').read_text())
        diagnostic['frames'][a.frame]['body']['eye']=camera['frames'][a.frame]['body']['eye']
        diagnostic['frames'][a.frame]['body']['cam_fwd']=camera['frames'][a.frame]['body']['cam_fwd']
        diagnostic['frames'][a.frame]['body']['cam_up']=camera['frames'][a.frame]['body']['cam_up']
        # Other hand unchanged; root and arms unchanged except the explicit candidate hand.
        path=a.out.with_name(a.out.stem+'.'+name+'.achieved.camera.json')
        with path.open('x') as f: json.dump(diagnostic,f)
    print('PHASE_SKIN_INDEPENDENT_AUDIT_REPORTED',str(a.out),flush=True)


if __name__=='__main__': main()
