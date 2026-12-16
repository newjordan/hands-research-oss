"""Static thumb-material-anchored inward-turn/fold ablation; NOT connected motion."""
import copy,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
import numpy as np
from scipy.spatial.transform import Rotation
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from blockout.rig.skin_contact import pose_vector,continuous_elbow
from blockout.piano import hand_frame
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.native_joint_path_trial import publish,sha
from lab.native_joint_path_audit import evaluate_vertices
from lab.skin_action_trial import original_duties,original_releases
FOLDER=ROOT/'artifacts/realism/anchored_roll_fold_20261013'

def emit(rig,hand,q,R,pos,shoulder):
    h=copy.deepcopy(hand);x=np.r_[pos,np.zeros(3),q];_,_,pts=rig.points(x,R)
    h.update(wrist=pos.tolist(),elbow=continuous_elbow(shoulder,pos,np.asarray(hand['elbow'])).tolist(),angles=rig.angles(x),fingers=np.asarray(pts).tolist(),pads=np.asarray(rig.effectors(pts,rig._rots)).tolist())
    h['root'].update(pos=pos.tolist(),rot=R.tolist());return h

def main():
    FOLDER.mkdir(exist_ok=True);source=ROOT/'artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json';a=json.loads(source.read_text());warm=ROOT/'artifacts/realism/surface_contact_20261013/dense_budget'
    p=json.loads((warm/'PROTOCOL.json').read_text());z=np.asarray(json.loads((warm/'PARAMETERS.json').read_text())['parameters']);rig=HandRig('R');path=DutySpline(rig,[a['frames'][i] for i in p['frames']],p['controls'],p['mode']);f=path.at(a['frames'][42]['t'],z);h=f['hands']['R']
    holds=original_duties(a,f,'R');releases=original_releases(a,f,'R')
    if not any(d['digit']==1 for d in holds) or releases:raise ValueError('Requires original held thumb and no pending releases at this diagnostic site')
    publish(FOLDER/'PROTOCOL.json',dict(status='reported',scope='4 static native42 normal-size material-anchor controls; not continuous performance',variants=['warm','half_roll','half_roll_inward','half_roll_inward_fold'],roll_fraction_removed=.5,inward_world_yaw_degrees=4,free_fold_degrees=dict(mcp=2,pip=5,dip=3),thumb_q_unchanged=True,source_sha256=sha(source),warm_sha256=sha(warm/'PARAMETERS.json'),acceptance='Existing BOTH/MIXED self and full instrument gates, original duties and unchanged skin travel gate. Single material point anchoring does not prove contact-patch persistence.',rig_promoted=False))
    skin=Skin('R',scale=.7284);surface=catmull_clark(len(skin.vertices),skin.faces,2,limit=True);op,faces=surface
    vertices=np.asarray(op@skin.from_frame(h));weights=np.asarray(op@skin.weights);ids=np.flatnonzero(weights[:,skin.bone_index['finger1-3']]>.8)
    anchor_id=int(ids[np.argmin(vertices[ids,2])]);anchor=vertices[anchor_id].copy();q=pose_vector(rig,h)[6:];R=np.asarray(h['root']['rot']);pos=np.asarray(h['root']['pos']);shoulder=np.asarray(f['body']['shoulders']['R'])
    _,M=hand_frame(h['wrist'],np.asarray(h['fingers'])[1:,0],'R');roll=float(np.arctan2(M[0,2],np.linalg.norm(M[0,:2])));level=Rotation.from_rotvec(M[1]*(.5*roll)).as_matrix();yaw=Rotation.from_rotvec([0,0,np.deg2rad(4)]).as_matrix()
    display=copy.deepcopy(a);display['frames']=[];display.pop('qa',None);rows=[]
    for name,D,fold in [('warm',np.eye(3),False),('half_roll',level,False),('half_roll_inward',yaw@level,False),('half_roll_inward_fold',yaw@level,True)]:
        vq=q.copy()
        if fold:
            held={d['digit'] for d in holds}
            for ch,start in zip(rig.chains,rig.sl[:-1]):
                if ch.f in held:continue
                for j,(bone,dof,*_) in enumerate(ch.dofs):
                    if dof=='flex':
                        amount=2 if bone.endswith('-1') else 5 if bone.endswith('-2') else 3
                        vq[start+j]=min(rig.hi[start+j],vq[start+j]+np.deg2rad(amount))
        g=copy.deepcopy(f)
        if name!='warm':
            test=emit(rig,h,vq,D@R,pos,shoulder);tv=np.asarray(op@skin.from_frame(test));new_pos=pos+anchor-tv[anchor_id]
            g['hands']['R']=emit(rig,h,vq,D@R,new_pos,shoulder);g['body']['elbows']['R']=g['hands']['R']['elbow']
        v=np.asarray(op@skin.from_frame(g['hands']['R']));result=evaluate_vertices(a,g,'R',v,skin,surface)
        _,m=hand_frame(g['hands']['R']['wrist'],np.asarray(g['hands']['R']['fingers'])[1:,0],'R')
        row=dict(variant=name,time=f['t'],anchor_vertex_id=anchor_id,anchor_displacement_mm=float(1000*np.linalg.norm(v[anchor_id]-anchor)),thumb_coordinates_unchanged=bool(np.array_equal(vq[:rig.sl[1]],q[:rig.sl[1]])),roll_degrees=float(np.rad2deg(np.arctan2(m[0,2],np.linalg.norm(m[0,:2])))),pinky_index_mcp_height_mm=float(1000*(np.asarray(g['hands']['R']['fingers'])[4,0,2]-np.asarray(g['hands']['R']['fingers'])[1,0,2])),root_displacement_mm=float(1000*np.linalg.norm(np.asarray(g['hands']['R']['wrist'])-pos)),original_key_commands_unchanged=g['keys']==f['keys'],action=result,static_only=True)
        rows.append(row);display['frames'].append(g);print(json.dumps(row),flush=True)
    display['experiment_scope']='STATIC thumb material point anchor; no naturalness/force/path acceptance';publish(FOLDER/'display.anim.json',display)
    publish(FOLDER/'RESULT.json',dict(status='reported',records=rows,source_sha256=sha(source),code_sha256=sha(Path(__file__)),rig_promoted=False,performance_accepted=False))
if __name__=='__main__':main()
