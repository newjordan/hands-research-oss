"""One-DOF idle separation sweep: no root, flexion, contact or timing changes.

At each fixed native challenge pose, shift LEFT middle-finger abduction toward
its measured rest coordinate by a fixed positive degree budget. Complete skin
and solid audits decide feasibility, never the tube proxy. Original source-held
fingers cannot move. This is static clearance research, not a playing trajectory.
"""
import copy,json,os,sys
from pathlib import Path
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import pose_vector
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.mesh_self import quad_self_intersections
from lab.skin_audit import hand_audit,quad_triangles
from lab.native_relaxation_trial import rebuild,action_audit
from lab.skin_action_trial import original_duties
from lab.contact_feasibility_trial import save,sha

ART=ROOT/'artifacts/realism/two_hand_context_20261013'
SOURCE=ROOT/'artifacts/realism/c2_contact_20261013/challenge30_final_source.anim.json'


def main():
    source=json.loads(SOURCE.read_text());rig=HandRig('L');skin=Skin('L',scale=.7284)
    surface=catmull_clark(len(skin.vertices),skin.faces,2,limit=True);op,faces=surface
    manifest=dict(status='reported',source_sha256=sha(SOURCE),code_sha256=sha(Path(__file__)),
        control='Only idle left middle abduction; all wrist/flexion/other joints native exact',
        offsets_deg=[2.,4.,6.,8.,10.,12.,14.],frames=[30,42,54],
        hand_scale=.7284,performance_accepted=False,rig_promoted=False,comfort_validated=False)
    save(ART/'abduction_manifest.json',manifest)
    rows=[];accepted=[]
    for index in manifest['frames']:
        native=source['frames'][index];hand=native['hands']['L'];x=pose_vector(rig,hand)
        if 3 in {d['digit']for d in original_duties(source,native,'L')} or hand['assigned_keys'][2] is not None:
            raise ValueError('One-DOF target must be unassigned and not an original held owner')
        for budget in manifest['offsets_deg']:
            q=x[6:].copy();coordinate=rig.sl[2]
            q[coordinate]=min(q[coordinate]+np.deg2rad(budget),rig.q_rest[coordinate],rig.hi[coordinate])
            frame=copy.deepcopy(native);frame['hands']['L']=rebuild(rig,hand,q)
            vertices=op@skin.from_frame(frame['hands']['L'])
            scene=scene_from_animation(source,frame,music_desk=True)
            instrument=hand_audit(vertices,quad_triangles(faces),scene)
            # Full mesh self audit, unchanged face exclusions, both/mixed choices.
            audit=quad_self_intersections(vertices,faces)
            speeds=[float(np.max(abs(q-pose_vector(rig,source['frames'][j]['hands']['L'])[6:]))*source['fps'])
                    for j in (index-1,index+1)]
            correction=np.rad2deg(q[coordinate]-x[6+coordinate])
            valid=(instrument['instrument_clear'] and audit['surface_intersection_clear'] and max(speeds)<=12.)
            row=dict(frame=index,budget_deg=budget,actual_correction_deg=float(correction),
                instrument=instrument,self_intersections=audit['unexpected_surface_intersections'],
                degenerate_triangles=audit['degenerate_triangles'],two_sided_native_joint_speed_rad_s=max(speeds),
                sampled_clearance_feasible=bool(valid),source_held_fingers_exact=True,native_root_exact=True)
            rows.append(row);save(ART/f'abduction_{index}_{int(budget)}.json',row)
            print(json.dumps({k:row[k]for k in ('frame','budget_deg','self_intersections','sampled_clearance_feasible')}),flush=True)
            if valid:
                row['action_audit']=action_audit(source,frame,'L',skin,surface)
                accepted.append(dict(frame=index,correction_deg=float(correction),diagnostic_frame=frame))
                break
    diagnostic=copy.deepcopy(source)
    for r in accepted: diagnostic['frames'][r['frame']]=r['diagnostic_frame']
    diagnostic['experiment_provenance']=dict(scope='Isolated left idle-abduction clearance witnesses, not a playing path',
        original_key_states_retained=True,performance_accepted=False,rig_promoted=False)
    save(ART/'abduction_native.anim.json',diagnostic)
    save(ART/'abduction_measurements.json',dict(**manifest,records=rows,
        feasible_static_witnesses=[{k:r[k]for k in ('frame','correction_deg')}for r in accepted],
        clearance_claim_scope='Static full skin/solid samples only; original held-key actuation not repaired'))
    print('STATIC_CLEARANCE_WITNESSES',len(accepted),'OF',len(manifest['frames']))
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')

if __name__=='__main__':main()
