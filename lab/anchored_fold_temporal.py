"""C2 bell correction of measured fold, retaining warm material thumb trajectory.

The SAME scale, original key commands, duty ledger and 40–45 clock are retained.
No baseline drift is hidden: anchor follows warm thumb, not a stationary world
point. This is a 0.208s diagnostic; root translation depends on skinned material,
and coordinate derivatives/continuous clearance remain separate measurements.
"""
import copy,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
import numpy as np
from scipy.spatial.transform import Rotation
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from blockout.rig.skin_contact import pose_vector
from blockout.rig.motion import interpolate_complete_frame
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano import hand_frame
from lab.anchored_roll_fold_trial import emit
from lab.native_joint_path_trial import publish,sha
from lab.native_joint_path_audit import evaluate_vertices,summarize
FOLDER=ROOT/'artifacts/realism/anchored_fold_temporal_20261013_v2'
SOURCE=ROOT/'artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json'
def init(source):
    global WORKER
    skin=Skin('R',scale=.7284);WORKER=(source,skin,catmull_clark(len(skin.vertices),skin.faces,2,limit=True))
def measure(task):
    variant,index,frame,anchor_error=task;source,skin,surface=WORKER
    r=evaluate_vertices(source,frame,'R',np.asarray(surface[0]@skin.from_frame(frame['hands']['R'])),skin,surface)
    row=dict(variant=variant,site=index,time=frame['t'],anchor_displacement_from_warm_mm=anchor_error,**r);publish(FOLDER/'sites'/f'{variant}_{index}.json',row)
    print(variant,index,r['sampled_action_clear'],r['instrument']['maximum_penetration_mm'],flush=True);return row

def main():
    FOLDER.mkdir(exist_ok=True);a=json.loads(SOURCE.read_text());rigs={s:HandRig(s) for s in ('L','R')};rig=rigs['R'];skin=Skin('R',scale=.7284);op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    warm=ROOT/'artifacts/realism/surface_contact_20261013/dense_budget';p=json.loads((warm/'PROTOCOL.json').read_text());z=np.asarray(json.loads((warm/'PARAMETERS.json').read_text())['parameters']);path=DutySpline(rig,[a['frames'][i] for i in p['frames']],p['controls'],p['mode'])
    measured=ROOT/'artifacts/realism/anchored_roll_fold_solve_20261013';b=json.loads((measured/'display.anim.json').read_text());qtarget=pose_vector(rig,b['frames'][1]['hands']['R'])[6:]
    v=np.asarray(op@skin.from_frame(b['frames'][0]['hands']['R']));weights=np.asarray(op@skin.weights);ids=np.flatnonzero(weights[:,skin.bone_index['finger1-3']]>.8);anchor_id=int(ids[np.argmin(v[ids,2])])
    times=np.linspace(path.start,path.end,13)
    publish(FOLDER/'PROTOCOL.json',dict(status='reported',source_sha256=sha(SOURCE),warm_sha256=sha(warm/'PARAMETERS.json'),pose_sha256=sha(measured/'display.anim.json'),times=times.tolist(),duration_seconds=path.end-path.start,correction='64*u^3*(1-u)^3: zero correction and first/second jets at both endpoints; maxima1. Convex blend to bounded static target, no joint clipping',prior_refused='v1 additive static delta violated anatomy at a neighboring time; no animation emitted or accepted',thumb_anchor_id=anchor_id,anchor_scope='Same material point follows original warm trajectory, not a stationary world point or whole contact patch',scope='13 off-grid physical times x2 variants; unchanged source obligations/key commands and .7284 anatomy, no full-path/naturalness acceptance',code_sha256=sha(Path(__file__)),rig_promoted=False))
    tasks=[];display=copy.deepcopy(a);display['frames']=[];display.pop('qa',None);invariants=[]
    for index,t in enumerate(times):
        u=(t-path.start)/(path.end-path.start);alpha=64*u**3*(1-u)**3;f=path.at(float(t),z)
        i=min(int(np.searchsorted([r['t'] for r in a['frames']],t,side='right')-1),len(a['frames'])-2);frac=(t-a['frames'][i]['t'])/(a['frames'][i+1]['t']-a['frames'][i]['t']);ctx=interpolate_complete_frame(a['frames'][i],a['frames'][i+1],float(frac),rigs);f['hands']['L']=ctx['hands']['L'];f['body']['elbows']['L']=ctx['body']['elbows']['L']
        h=f['hands']['R'];q=pose_vector(rig,h)[6:];pos=np.asarray(h['wrist']);R=np.asarray(h['root']['rot']);shoulder=np.asarray(f['body']['shoulders']['R']);_,M=hand_frame(pos,np.asarray(h['fingers'])[1:,0],'R');roll=np.arctan2(M[0,2],np.linalg.norm(M[0,:2]));D=Rotation.from_rotvec([0,0,alpha*np.deg2rad(4)]).as_matrix()@Rotation.from_rotvec(M[1]*(alpha*.5*roll)).as_matrix()
        g=copy.deepcopy(f);anchor=np.asarray(op@skin.from_frame(h))[anchor_id]
        if alpha:
            newq=(1-alpha)*q+alpha*qtarget
            if np.any(newq<rig.lo-1e-10) or np.any(newq>rig.hi+1e-10):raise ValueError('Temporal fold anatomy violation')
            test=emit(rig,h,newq,D@R,pos,shoulder);tv=np.asarray(op@skin.from_frame(test));g['hands']['R']=emit(rig,h,newq,D@R,pos+anchor-tv[anchor_id],shoulder);g['body']['elbows']['R']=g['hands']['R']['elbow']
        err=1000*np.linalg.norm(np.asarray(op@skin.from_frame(g['hands']['R']))[anchor_id]-anchor)
        if g['keys']!=f['keys'] or g['hands']['L']!=f['hands']['L']:raise AssertionError('Context changed')
        invariants.append(dict(site=index,alpha=alpha,anchor_error_mm=float(err),key_commands_equal=True,complete_left_equal=True))
        for n,frame in [('warm',f),('fold',g)]:
            tasks.append((n,index,frame,0. if n=='warm' else float(err)))
            if index in (0,3,6,9,12):display['frames'].append(frame)
    publish(FOLDER/'display.anim.json',display)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=3,initializer=init,initargs=(a,)) as pool:rows=list(pool.map(measure,tasks))
    publish(FOLDER/'RESULT.json',dict(status='reported',summary={n:summarize([r for r in rows if r['variant']==n]) for n in ('warm','fold')},records=rows,invariants=invariants,scope='13 physical-time samples only. Algebraically C2 correction is not a source jet, clearance or comfort certificate',rig_promoted=False,performance_accepted=False));print('TEMPORAL_FOLD_DIAGNOSTIC_REPORTED',flush=True)
if __name__=='__main__':main()
