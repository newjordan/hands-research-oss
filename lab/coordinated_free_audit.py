"""Independent off-grid geometry/action of serialized C2 free-digit evaluator.

Replays spline coefficients from PATH.json (NOT linearly interpolated native
poses). Source gate/contact tolerance and source clock are unchanged.
"""
import copy,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
import numpy as np
from scipy.interpolate import BSpline
from blockout.rig.coordinated_free_path import CoordinatedFreePath,joint_vector,correction_gate
from lab.coordinated_free_trial import OUT
from lab.free_thumb_transfer import SOURCE,init,protected
from lab.native_joint_path_audit import evaluate_vertices,summarize
from lab.native_joint_path_trial import publish,sha
STATE=None


def initialize(source,descriptors):
    global STATE
    init(source)
    from lab import free_thumb_transfer as t
    rigs,skin,surface=t.WORKER[1:];paths={}
    for name,d in descriptors.items():
        if d['source_sha256']!=sha(SOURCE):raise ValueError('Source hash differs')
        p=CoordinatedFreePath(source,rigs,digits=tuple(d['digits']),begin=d['begin'],end=d['end'])
        if p.spline.t.tolist()!=d['spline_knots'] or p.spline.c.tolist()!=d['spline_coefficients'] or p.indices.tolist()!=d['joint_indices']:
            raise ValueError('Serialized path coefficients do not reproduce generator')
        p.spline=BSpline(np.array(d['spline_knots']),np.array(d['spline_coefficients']),d['spline_degree'])
        paths[name]=(p,np.array(d['offset_rad']))
    STATE=(source,rigs,skin,surface,paths)


def frame(kind,site):
    source,rigs,skin,surface,paths=STATE
    p,z=paths['coordinated' if kind=='source' else kind]
    if kind=='source':return p.source_frame(site)
    f=p.at(site,z);b=p.source_frame(site);h,o=f['hands']['L'],b['hands']['L']
    unaffected=np.setdiff1d(np.arange(20),p.indices)
    if (f['hands']['R']!=b['hands']['R'] or f['body']!=b['body'] or f['keys']!=b['keys'] or h['root']!=o['root'] or h['wrist']!=o['wrist'] or h['elbow']!=o['elbow'] or h['activation']!=o['activation'] or h['assigned_keys']!=o['assigned_keys'] or not np.array_equal(joint_vector(rigs['L'],h)[unaffected],joint_vector(rigs['L'],o)[unaffected])):
        raise ValueError('Protected source state changed')
    if p.begin<site<p.end and any(d['digit'] is None or d['digit'] in p.digits for d in protected(source,b,'L')):
        raise ValueError('Source duty guard violated')
    return f


def measure(task):
    kind,site=task;source,rigs,skin,surface,paths=STATE
    f=frame(kind,site);v=surface[0]@skin.from_frame(f['hands']['L'])
    r=dict(treatment=kind,site=site,time=f['t'],**evaluate_vertices(source,f,'L',v,skin,surface))
    publish(OUT/'audit_sites'/f'{kind}_{site:g}.json',r)
    print(json.dumps(dict(treatment=kind,site=site,self=r['self_intersections'],pen_mm=r['instrument']['maximum_penetration_mm'],clear=r['geometry_clear'])),flush=True)
    return r


def motion():
    source,rigs,skin,surface,paths=STATE
    times=np.arange(60,74.00001,1/32)/source['fps'];dt=times[1]-times[0];result={}
    # Compare the same EIGHT joint channels in all arms (not 4 vs 8).
    ids=paths['coordinated'][0].indices
    for k in ('source','thumb','coordinated'):
        q=np.rad2deg(np.array([joint_vector(rigs['L'],frame(k,float(t*source['fps']))['hands']['L'])[ids] for t in times]))
        result[k]={f'order{n}':dict(max_abs=float(abs(np.diff(q,n=n,axis=0)/dt**n).max()),rms=float(np.sqrt(np.mean((np.diff(q,n=n,axis=0)/dt**n)**2)))) for n in (1,2,3)}
    result['scope']='Matched eight selected joint channels at dt=1/768s, deg/s^n. Numerical derivatives are engineering diagnostics, not a human comfort threshold. Context/root remain source interpolation.'
    jets={}
    for name,(p,z) in paths.items():
        left=p.q[p.begin,p.indices]-p.q[p.begin-1,p.indices];right=p.q[p.end+1,p.indices]-p.q[p.end,p.indices]
        jets[name]=dict(left_velocity_mismatch_rad_per_site=float(abs(p.spline(p.begin,1)-left).max()),right_velocity_mismatch_rad_per_site=float(abs(p.spline(p.end,1)-right).max()),left_acceleration_rad_per_site2=float(abs(p.spline(p.begin,2)).max()),right_acceleration_rad_per_site2=float(abs(p.spline(p.end,2)).max()),native_spline_interpolation_error_rad=float(abs(p.spline(np.arange(p.begin,p.end+1))-p.q[p.begin:p.end+1,p.indices]).max()))
    result['boundary_jets']=jets
    return result


def main():
    source=json.loads(SOURCE.read_text());descriptors={k:json.loads((OUT/k/'PATH.json').read_text()) for k in ('thumb','coordinated')}
    inputs=[SOURCE,Path(__file__),ROOT/'blockout/rig/coordinated_free_path.py',ROOT/'lab/native_joint_path_audit.py']+[OUT/k/n for k in descriptors for n in ('PATH.json','PROTOCOL.json','native.anim.json')]
    pins={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    sites=np.arange(60,74.00001,.25).tolist();tasks=[(k,s) for k in ('source','thumb','coordinated') for s in sites]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=6,initializer=initialize,initargs=(source,descriptors)) as pool:rows=list(pool.map(measure,tasks))
    by={k:[r for r in rows if r['treatment']==k] for k in ('source','thumb','coordinated')};paired={}
    for k in ('thumb','coordinated'):
        paired[k]=[]
        for b,c in zip(by['source'],by[k]):
            obligations_same=[(d['role'],d['source_id'],d['pitch'],d['digit']) for d in b['obligations']]==[(d['role'],d['source_id'],d['pitch'],d['digit']) for d in c['obligations']]
            duties_no_regression=obligations_same and all(not x['fulfilled'] or y['fulfilled'] for x,y in zip(b['obligations'],c['obligations']))
            paired[k].append(dict(site=b['site'],self_change=c['self_intersections']-b['self_intersections'],penetration_change_mm=c['instrument']['maximum_penetration_mm']-b['instrument']['maximum_penetration_mm'],geometry_regression=b['geometry_clear'] and not c['geometry_clear'],duties_no_regression=duties_no_regression))
    initialize(source,descriptors);derivatives=motion()
    summary={k:summarize(r) for k,r in by.items()}
    decisions={}
    for k in ('thumb','coordinated'):
        geom=all(p['self_change']<=0 and p['penetration_change_mm']<=.001 and not p['geometry_regression'] for p in paired[k]);duty=all(p['duties_no_regression'] for p in paired[k])
        motion_gate=all(derivatives[k][f'order{n}']['rms']<=derivatives['source'][f'order{n}']['rms']*1.001 for n in (1,3))
        gain=summary[k]['geometry_clear']>summary['source']['geometry_clear'] and summary[k]['total_self_intersections']<summary['source']['total_self_intersections']
        decisions[k]=dict(geometric_no_regression=bool(geom),duties_no_regression=bool(duty),motion_no_regression=bool(motion_gate),local_gain_without_regression=bool(geom and duty and motion_gate and gain))
    if any(sha(ROOT/n)!=h for n,h in pins.items()):raise ValueError('Audit inputs changed')
    publish(OUT/'AUDIT.json',dict(status='reported',input_sha256=pins,sites=sites,records=rows,summary=summary,paired=paired,motion=derivatives,decisions=decisions,scope='57 paired native/off-grid left-hand sites for actual serialized evaluator. No whole-score/interhand/continuous clearance/comfort acceptance. .001mm pairing slack is numerical, NOT relaxed clear gate.',performance_accepted=False,rig_promoted=False))
    print('SERIALIZED_C2_PATH_AUDIT_REPORTED',json.dumps(dict(summary=summary,decisions=decisions)),flush=True)
    return decisions
if __name__=='__main__':main()
