"""Temporal interior persistence of static thumb repair. No source join acceptance."""
import copy,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.c2_path import C2HandPath
from blockout.rig.idle_rest import static_idle_rest_seed
from blockout.rig.motion import interpolate_complete_frame
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.native_joint_path_trial import publish,sha
from lab.native_joint_path_audit import evaluate_vertices,summarize
from lab.skin_action_trial import original_duties,original_releases
FOLDER=ROOT/'artifacts/realism/idle_thumb_window_20261013_v2'
SOURCE=ROOT/'artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json'
def initialize(source):
    global WORKER
    skin=Skin('L',scale=.7284);WORKER=(source,skin,catmull_clark(len(skin.vertices),skin.faces,2,limit=True))
def measure(task):
    name,index,u,frame=task;source,skin,surface=WORKER;op,_=surface
    r=evaluate_vertices(source,frame,'L',np.asarray(op@skin.from_frame(frame['hands']['L'])),skin,surface)
    row=dict(variant=name,native_index=index,fraction=u,time=frame['t'],**r)
    publish(FOLDER/'sites'/f'{name}_{index}_{u:.3f}.json',row)
    print(name,index,u,'crossings',r['self_intersections'],'instrument',r['instrument']['instrument_clear'],flush=True);return row

def main():
    FOLDER.mkdir(exist_ok=True);a=json.loads(SOURCE.read_text());rigs={s:HandRig(s) for s in ('L','R')};indices=list(range(40,46));native=[a['frames'][i] for i in indices];candidate=[static_idle_rest_seed(rigs['L'],f,held_duties=original_duties(a,f,'L'),release_duties=original_releases(a,f,'L'),thumb_only=True) for f in native]
    publish(FOLDER/'PROTOCOL.json',dict(status='reported',source_sha256=sha(SOURCE),side='L',native_indices=indices,fractions=[i/8 for i in range(8)],sites_per_variant=41,physical_duration_seconds=native[-1]['t']-native[0]['t'],comparison='C2 original thumb vs C2 constant calibrated rest thumb; identical remaining coordinates',scope='Idle interior only; rejoining clipped source endpoints is impossible without extending repair. No source-boundary, full two-hand or naturalness acceptance.',effective_rest=rigs['L'].q_rest.tolist(),comfort_sha256=sha(ROOT/'blockout/rig/comfort.json'),calibration_environment={k:os.environ.get(k) for k in ('RIG_COMFORT','RIG_CAL','RIG_CAL_PARTS','HAND_SCALE')},code_sha256=sha(Path(__file__)),seed_sha256=sha(ROOT/'blockout/rig/idle_rest.py'),rig_promoted=False))
    paths={'control':C2HandPath(rigs['L'],native),'thumb_rest':C2HandPath(rigs['L'],candidate)};rows=[];tasks=[];display=copy.deepcopy(a);display['frames']=[];display.pop('qa',None);site_map=[];invariants=[]
    sites=[(i,u/8) for i in indices[:-1] for u in range(8)]+[(45,0.)]
    for index,u in sites:
        time=a['frames'][index]['t'] if not u else a['frames'][index]['t']+u*(a['frames'][index+1]['t']-a['frames'][index]['t'])
        context=copy.deepcopy(a['frames'][index]) if not u else interpolate_complete_frame(a['frames'][index],a['frames'][index+1],u,rigs)
        pair={}
        for name,path in paths.items():
            f=copy.deepcopy(context);pf=path.at(time);f['hands']['L']=pf['hands']['L'];f['body']['shoulders']['L']=pf['body']['shoulders']['L'];f['body']['elbows']['L']=pf['body']['elbows']['L'];tasks.append((name,index,u,f));pair[name]=f
            if (index,u) in [(40,0.),(42,.5),(45,0.)]:site_map.append(dict(frame=len(display['frames']),variant=name,native_index=index,fraction=u));display['frames'].append(f)
        left,right=pair.values();q=lambda f:np.array([f['hands']['L']['angles'][b][d] for ch in rigs['L'].chains for b,d,*_ in ch.dofs])
        if (left['hands']['R']!=right['hands']['R'] or left['keys']!=right['keys'] or not np.allclose(q(left)[4:],q(right)[4:],atol=1e-12,rtol=0)):raise AssertionError('Nonthumb/context invariant changed')
        invariants.append(dict(index=index,fraction=u,maximum_nonthumb_joint_delta=float(np.max(abs(q(left)[4:]-q(right)[4:]))),root_delta_m=float(np.linalg.norm(np.array(left['hands']['L']['wrist'])-right['hands']['L']['wrist'])),complete_other_hand_equal=True))
    publish(FOLDER/'display.anim.json',display);publish(FOLDER/'DISPLAY_SITES.json',site_map)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=4,initializer=initialize,initargs=(a,)) as pool:rows=list(pool.map(measure,tasks))
    rates={n:float(np.max(abs(5*np.diff(p.curve.controls[:,:,6:26],axis=1)/np.diff(p.curve.times)[:,None,None]))) for n,p in paths.items()}
    publish(FOLDER/'RESULT.json',dict(status='reported',summary={n:summarize([r for r in rows if r['variant']==n]) for n in paths},records=rows,invariants=invariants,paths={n:dict(join_residuals=p.curve.join_residuals(),joint_rate_hull_bound_rad_s=rates[n],arm_regularity=p.arm_regularity) for n,p in paths.items()},scope='41 declared selected-hand sites, no source joins or continuous clearance proof. Actual Blender confirmation separate.',performance_accepted=False,rig_promoted=False))
    print('IDLE_THUMB_TEMPORAL_INTERIOR_REPORTED',flush=True)
if __name__=='__main__':main()
