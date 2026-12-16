"""Off-grid, paired audit of the actual native collision-aware perturbation."""
import copy,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
import numpy as np
from lab.free_thumb_collision_path import OUT,emit,gate,joint_vector,context,invariants
from lab.free_thumb_transfer import SOURCE,init
from lab.native_joint_path_audit import evaluate_vertices,summarize
from lab.native_joint_path_trial import sha,publish
STATE=None

def initialize(source,offset):
    global STATE
    init(source)
    from lab import free_thumb_transfer as t
    STATE=(source,np.asarray(offset),t.WORKER[1],t.WORKER[2],t.WORKER[3])

def emitted_frame(source,site,offset,rigs):
    from blockout.rig.motion import interpolate_complete_frame
    if abs(site-round(site))<1e-12:return emit(rigs['L'],source,float(round(site)),offset)
    i=int(np.floor(site))
    frames=[emit(rigs['L'],source,float(j),offset) for j in (i,i+1)]
    return interpolate_complete_frame(*frames,float(site-i),rigs)


def measure(task):
    kind,site=task;source,offset,rigs,skin,surface=STATE;rig=rigs['L']
    f=emitted_frame(source,site,offset if kind=='candidate' else np.zeros_like(offset),rigs)
    baseline=emitted_frame(source,site,np.zeros_like(offset),rigs);invariants(baseline,f,rig)
    v=surface[0]@skin.from_frame(f['hands']['L'])
    row=dict(treatment=kind,site=site,gate=gate(site),**evaluate_vertices(source,f,'L',v,skin,surface))
    path=OUT/'audit_sites_v3'/f'{kind}_{site:g}.json'
    if path.exists():
        if json.loads(path.read_text())!=row:raise ValueError('Immutable measurement differs on retry')
    else:publish(path,row)
    print(json.dumps(dict(treatment=kind,site=site,self=row['self_intersections'],penetration_mm=row['instrument']['maximum_penetration_mm'],geometry_clear=row['geometry_clear'])),flush=True)
    return row

def motion(source,offset,rigs):
    times=np.arange(60,74.00001,1/32)/source['fps']
    qs={k:np.array([joint_vector(rigs['L'],emitted_frame(source,t*source['fps'],offset if k=='candidate' else np.zeros_like(offset),rigs)['hands']['L'])[:4] for t in times]) for k in ('source','candidate')}
    rows={};dt=times[1]-times[0]
    for k,q in qs.items():
        x=np.rad2deg(q);rows[k]={}
        for order,unit in [(1,'deg/s'),(2,'deg/s2'),(3,'deg/s3')]:
            d=np.diff(x,n=order,axis=0)/dt**order
            rows[k][unit]=dict(max_abs=float(abs(d).max()),rms=float(np.sqrt(np.mean(d*d))))
    perturbation=np.rad2deg(qs['candidate']-qs['source'])
    rows['perturbation_only']={f'order{n}':float(abs(np.diff(perturbation,n=n,axis=0)/dt**n).max()) for n in (1,2,3)}
    rows['scope']='same-clock numerical joint derivatives. No human comfort/naturalness threshold; C2 perturbation does not fix discontinuous source.'
    return rows

def main():
    source=json.loads(SOURCE.read_text());off=json.loads((OUT/'OFFSET.json').read_text())['offset_rad']
    pins={str(p.relative_to(ROOT)):sha(p) for p in [SOURCE,OUT/'OFFSET.json',OUT/'candidate.anim.json',Path(__file__),ROOT/'lab/free_thumb_collision_path.py',ROOT/'lab/native_joint_path_audit.py']}
    (OUT/'audit_sites_v3').mkdir(exist_ok=True)
    sites=np.arange(60,74.00001,.25).tolist();tasks=[(k,s) for k in ('source','candidate') for s in sites]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=6,initializer=initialize,initargs=(source,off)) as pool:records=list(pool.map(measure,tasks))
    rows={k:[r for r in records if r['treatment']==k] for k in ('source','candidate')};paired=[]
    for b,c in zip(rows['source'],rows['candidate']):
        same_obligations=[(d['role'],d['source_id'],d['pitch'],d['digit']) for d in b['obligations']]==[(d['role'],d['source_id'],d['pitch'],d['digit']) for d in c['obligations']]
        no_lost_duty=same_obligations and all(not x['fulfilled'] or y['fulfilled'] for x,y in zip(b['obligations'],c['obligations']))
        paired.append(dict(site=b['site'],self_change=c['self_intersections']-b['self_intersections'],penetration_change_mm=c['instrument']['maximum_penetration_mm']-b['instrument']['maximum_penetration_mm'],geometry_regression=b['geometry_clear'] and not c['geometry_clear'],duties_no_regression=no_lost_duty))
    init(source)
    from lab import free_thumb_transfer as t
    derivatives=motion(source,np.asarray(off),t.WORKER[1])
    geometric_no_regression=all(p['self_change']<=0 and p['penetration_change_mm']<=.001 and not p['geometry_regression'] for p in paired)
    duties_no_regression=all(p['duties_no_regression'] for p in paired)
    local_gain=geometric_no_regression and duties_no_regression and sum(r['self_intersections'] for r in rows['candidate'])<sum(r['self_intersections'] for r in rows['source'])
    if any(sha(ROOT/p)!=h for p,h in pins.items()):raise ValueError('Pinned audit input changed')
    publish(OUT/'AUDIT.json',dict(status='reported',input_sha256=pins,sites=sites,records=records,summary={k:summarize(v) for k,v in rows.items()},paired=paired,geometric_no_regression=bool(geometric_no_regression),duties_no_regression=bool(duties_no_regression),local_gain_without_regression=bool(local_gain),motion=derivatives,scope='57 independent native/off-grid sites, not continuous collision proof; LH only, no two-hand transfer or naturalness acceptance. .001mm comparison slack is numerical comparison, not relaxed physical clear gate.',performance_accepted=False,rig_promoted=False))
    print('INDEPENDENT_DENSE_AUDIT',json.dumps(dict(local_gain_without_regression=bool(local_gain),summary={k:summarize(v) for k,v in rows.items()})),flush=True)

if __name__=='__main__':main()
