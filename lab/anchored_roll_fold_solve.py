"""Static constrained thumb-anchor inward fold proposal; independent audit required.

Free digits and the thumb may articulate, but the same material anchor stays put.
This tests coordinated articulation rather than prescribing an isolated wrist roll.
No physical key, scale, source identity or acceptance gate is edited.
"""
import copy,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import pose_vector
from blockout.rig.skin_footprint import FiniteSkinFootprint
from blockout.rig.skin_pair_constraints import SkinPairConstraints
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano import hand_frame
from blockout.piano_geometry import scene_from_animation,triangle_box_margin
from lab.anchored_roll_fold_trial import emit
from lab.native_joint_path_trial import publish,sha
from lab.native_joint_path_audit import evaluate_vertices
from lab.skin_audit import quad_triangles
FOLDER=ROOT/'artifacts/realism/anchored_roll_fold_solve_20261013'
SOURCE=ROOT/'artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json'

class Problem:
    def __init__(self,source,frame):
        self.source,self.frame=source,frame;self.rig=HandRig('R');self.h=frame['hands']['R'];self.skin=Skin('R',scale=.7284)
        self.op,self.faces=catmull_clark(len(self.skin.vertices),self.skin.faces,2,limit=True);self.triangles=quad_triangles(self.faces)
        self.q=pose_vector(self.rig,self.h)[6:];self.pos=np.asarray(self.h['wrist']);self.R=np.asarray(self.h['root']['rot']);self.shoulder=np.asarray(frame['body']['shoulders']['R'])
        _,M=hand_frame(self.h['wrist'],np.asarray(self.h['fingers'])[1:,0],'R');self.roll=float(np.arctan2(M[0,2],np.linalg.norm(M[0,:2])))
        self.target_R=Rotation.from_rotvec([0,0,np.deg2rad(4)]).as_matrix()@Rotation.from_rotvec(M[1]*(.5*self.roll)).as_matrix()@self.R
        vertices=np.asarray(self.op@self.skin.from_frame(self.h));w=np.asarray(self.op@self.skin.weights)
        ids=np.flatnonzero(w[:,self.skin.bone_index['finger1-3']]>.8);self.anchor_id=int(ids[np.argmin(vertices[ids,2])]);self.anchor=vertices[self.anchor_id].copy()
        self.ids=np.flatnonzero(w[:,self.skin.bone_index['finger1-3']]>.2);mapping=np.full(len(w),-1,int);mapping[self.ids]=np.arange(len(self.ids))
        self.diagonals=[mapping[t[np.isin(t,self.ids).all(1)]] for t in (self.triangles,np.r_[self.faces[:,[0,1,3]],self.faces[:,[1,2,3]]])]
        self.scene=scene_from_animation(source,frame,music_desk=True);self.top=FiniteSkinFootprint(self.scene,60)
        self.pairs=SkinPairConstraints(self.op,self.faces,1e-5,'complete_interior');self.active=set();self.triangle_pairs=set();self.cache={}
        self.goal=self.q.copy()
        for ch,start in zip(self.rig.chains,self.rig.sl[:-1]):
            if ch.f==1:continue
            for j,(bone,dof,*_) in enumerate(ch.dofs):
                if dof=='flex':self.goal[start+j]+=np.deg2rad(2 if bone.endswith('-1') else 5 if bone.endswith('-2') else 3)
        delta=np.r_[np.full(4,np.deg2rad(8)),np.full(16,np.deg2rad(20))];self.bounds=(np.maximum(self.rig.lo,self.q-delta),np.minimum(self.rig.hi,self.q+delta))
        self.goal=np.clip(self.goal,*self.bounds);self.update(self.q)
    def geometry(self,q):
        if 'q' in self.cache and np.array_equal(q,self.cache['q']):return self.cache['geometry']
        h=emit(self.rig,self.h,q,self.target_R,self.pos,self.shoulder);v=np.asarray(self.op@self.skin.from_frame(h));pos=self.pos+self.anchor-v[self.anchor_id]
        h=emit(self.rig,self.h,q,self.target_R,pos,self.shoulder);base=self.skin.from_frame(h);v=np.asarray(self.op@base);self.cache={'q':q.copy(),'geometry':(h,base,v)};return h,base,v
    def update(self,q):
        h,base,v=self.geometry(q);dist,_=self.scene.closest(v);self.active.update(np.flatnonzero(dist<.003).tolist())
        from lab.contact_window_trial import site_witness
        result=site_witness((0,v,self.faces,self.source,self.frame));_,triangles,pairs,incident,margins,_,_=result
        self.triangle_pairs.update(triangles);self.pairs.pairs.update(pairs);self.pairs.incident.update(incident);self.pairs.margins.update(margins);self.pairs.build()
        self.stencil=self.op[sorted(self.active)];self.triangle_stencils={box:self.op[self.triangles[[ti for b,ti in sorted(self.triangle_pairs) if b==box]].ravel()] for box in sorted({b for b,_ in self.triangle_pairs})}
    def slacks(self,q):
        h,base,v=self.geometry(q);distance,_=self.scene.closest(self.stencil@base);r=[distance*1000.,self.pairs.evaluate(base)*1000.,self.top.held_slacks(v[self.ids],self.diagonals)*1000.]
        for box,stencil in self.triangle_stencils.items():
            triangle=(stencil@base).reshape(-1,3,3);local=(triangle-self.scene.origins[box])@self.scene.rotations[box];r.append(triangle_box_margin(local,self.scene.lower[box],self.scene.upper[box])*1000.)
        x=np.r_[h['wrist'],np.zeros(3),q];r.append(self.rig.finger_clearances(x,self.target_R)*1000.)
        r.append([25.-1000.*np.linalg.norm(np.asarray(h['wrist'])-self.pos)])
        return np.concatenate([np.ravel(a) for a in r])
    def residual(self,q):
        # Static preferred shape only. No temporal or comfort interpretation.
        return np.r_[100.*np.minimum(self.slacks(q),0.),.1*(q-self.goal)/np.deg2rad(10)]

def main():
    FOLDER.mkdir(exist_ok=True);a=json.loads(SOURCE.read_text());ref=ROOT/'artifacts/realism/anchored_roll_fold_20261013/display.anim.json';f=json.loads(ref.read_text())['frames'][0];p=Problem(a,f)
    publish(FOLDER/'PROTOCOL.json',dict(status='reported',scope='Static native42 pose only; coordinated free-digit + thumb articulation around same material point, no motion naturalness/comfort acceptance',source_sha256=sha(SOURCE),baseline_sha256=sha(ref),iterations_per_pass=60,passes=2,roll_fraction_removed=.5,inward_yaw_degrees=4,joint_deviation_limits_degrees=dict(thumb=8,free=20),root_range_mm=25,unchanged_key_depth=float(f['keys']['60']),code_sha256=sha(Path(__file__)),rig_promoted=False))
    q=p.q.copy();history=[]
    for i in range(2):
        start=time.monotonic();result=least_squares(p.residual,q,bounds=p.bounds,max_nfev=60,ftol=1e-8,xtol=1e-8,gtol=1e-8,x_scale=.1);q=result.x;p.update(q)
        h,base,v=p.geometry(q);action=evaluate_vertices(a,dict(f,hands={**f['hands'],'R':h}),'R',v,p.skin,(p.op,p.faces));record=dict(pass_index=i,nfev=result.nfev,elapsed_seconds=time.monotonic()-start,minimum_mixed_slack=float(p.slacks(q).min()),action=action)
        publish(FOLDER/f'PASS_{i}.json',record);history.append(record);print(json.dumps(record),flush=True)
    g=copy.deepcopy(f);g['hands']['R']=h;g['body']['elbows']['R']=h['elbow'];b=copy.deepcopy(a);b['frames']=[f,g];b.pop('qa',None);b['experiment_scope']='STATIC anchor-fold solve; no source-connected performance acceptance';publish(FOLDER/'display.anim.json',b)
    _,M=hand_frame(h['wrist'],np.asarray(h['fingers'])[1:,0],'R')
    publish(FOLDER/'RESULT.json',dict(status='reported',action=action,history=history,anchor_displacement_mm=float(1000*np.linalg.norm(v[p.anchor_id]-p.anchor)),roll_degrees=float(np.rad2deg(np.arctan2(M[0,2],np.linalg.norm(M[0,:2])))),thumb_joint_changes_degrees=np.rad2deg(q[:4]-p.q[:4]).tolist(),free_joint_changes_degrees=np.rad2deg(q[4:]-p.q[4:]).tolist(),root_displacement_mm=float(1000*np.linalg.norm(np.asarray(h['wrist'])-p.pos)),actual_blender_confirmed=False,performance_accepted=False,rig_promoted=False))
    print('STATIC_COORDINATED_FOLD_PROPOSAL_REPORTED',flush=True)
if __name__=='__main__':main()
