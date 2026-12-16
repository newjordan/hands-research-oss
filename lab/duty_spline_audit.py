"""Independent full-surface/action sampling of an emitted DutySpline (not solver slacks).

Uses BOTH plus MIXED quad diagonals, independent key depth, original duties,
polynomial derivatives and off-collocation sites. Samples never certify full time.
"""
import argparse
import copy

import json
import os
from pathlib import Path
import sys
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.c2_path import C2HandPath
from blockout.rig.duty_spline import DutySpline
from blockout.skin import Skin
from blockout.subdivision import catmull_clark

from lab.native_joint_path_audit import evaluate_vertices
from lab.native_joint_path_trial import publish, sha


def audit_one(animation,frame,side,skins,operators):
    skin=skins[side];operator,faces=operators[side]
    vertices=np.asarray(operator@skin.from_frame(frame['hands'][side]))
    # Reuse the existing stricter physical-action evaluator, unchanged. Fixed
    # commanded depth must agree with independently inverted skin depth at .001;
    # both fixed-diagonal support tests are retained. No key-state rewriting.
    result=evaluate_vertices(animation,frame,side,vertices,skin,(operator,faces))
    return dict(time=frame['t'],geometry_clear=result['geometry_clear'],
        maximum_penetration_mm=result['instrument']['maximum_penetration_mm'],
        worst_solid=result['instrument'].get('worst_solid'),
        combined_both_mixed_intersections=result['self_intersections'],
        holds=[dict(duty=d,derived_depth=d.get('independent_skin_depth'),fulfilled=d['fulfilled'])
               for d in result['obligations'] if d['role']=='held'],
        releases=[dict(duty=d,fulfilled=d['fulfilled']) for d in result['obligations'] if d['role']=='release'],
        eligible=result['eligible'],sampled_playing_clear=result['sampled_action_clear'],
        action=result)


def summarize(records):
    return dict(samples=len(records),geometry_clear=sum(r['geometry_clear'] for r in records),
          sampled_playing_clear=sum(r['sampled_playing_clear'] for r in records),
          maximum_penetration_mm=max(r['maximum_penetration_mm'] for r in records),
          maximum_intersections=max(r['combined_both_mixed_intersections'] for r in records),
          holds=sum(len(r['holds']) for r in records),fulfilled_holds=sum(x['fulfilled'] for r in records for x in r['holds']),
          releases=sum(len(r['releases']) for r in records),fulfilled_releases=sum(x['fulfilled'] for r in records for x in r['releases']))


def derivatives(path,z):
    # Fifth-degree coordinates have quadratic jerk: Gauss3 integrates its square
    # exactly (degree 4). Maximum absolute of each quadratic is at endpoints or
    # its stationary point. Include both one-sided jerk limits at spline knots.
    lo,hi=path.breaks[:-1],path.breaks[1:]
    roots,weights=np.polynomial.legendre.leggauss(3)
    moment=np.zeros(path.width);peaks=np.zeros(path.width)
    for a,b in zip(lo,hi):
        for u,w in zip((roots+1)/2,weights/2):
            jerk=path.coordinates(float(a+(b-a)*u),z,3)[:path.width]
            moment+=(b-a)*w*jerk**2
        # Three interior values determine quadratic coefficients without knot ambiguity.
        values=np.array([path.coordinates(float(a+(b-a)*u),z,3)[:path.width] for u in (.2,.5,.8)])
        co=np.linalg.solve(np.array([[u*u,u,1] for u in (.2,.5,.8)]),values)
        candidates=[co[2],co.sum(0)]
        u=np.divide(-co[1],2*co[0],out=np.zeros(path.width),where=abs(co[0])>1e-12)
        stationary=co[0]*u*u+co[1]*u+co[2]
        candidates.append(np.where((u>0)&(u<1),stationary,0.))
        peaks=np.maximum(peaks,np.max(np.abs(candidates),axis=0))
    rms=np.sqrt(moment/(path.end-path.start))
    return dict(joint_jerk_rms_rad_s3=float(np.sqrt(np.mean(rms[6:]**2))),
         joint_jerk_peak_rad_s3=float(np.max(peaks[6:])),
         root_jerk_rms_m_s3=float(np.sqrt(np.mean(rms[:3]**2))),
         root_jerk_peak_m_s3=float(np.max(peaks[:3])),
         wrist_rotation_chart_jerk_rms_rad_s3=float(np.sqrt(np.mean(rms[3:6]**2))),
         metric='Selected-hand polynomial coordinates; exact integrated squared jerk and per-channel absolute quadratic extrema; NOT all40 finite differences or clinical comfort')


def initialize_worker(animation,side):
    global WORKER
    skin=Skin(side,scale=.7284)
    WORKER=(animation,side,{side:skin},
            {side:catmull_clark(len(skin.vertices),skin.faces,2,limit=True)})


def measure_site(task):
    label,index,fraction,frame=task
    animation,side,skins,operators=WORKER
    record=audit_one(animation,frame,side,skins,operators)
    record.update(native_index=index,fraction=fraction)
    return label,index,fraction,record


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('experiment',type=Path)
    p.add_argument('--output',default='AUDIT.json')
    p.add_argument('--workers',type=int,default=4,choices=range(1,9))
    p.add_argument('--sample-plan',type=Path,help='Frozen independent extra native fractions; isolated cache, not solver collocation')
    args=p.parse_args();folder=args.experiment.resolve();folder.relative_to(ROOT)
    protocol=json.loads((folder/'PROTOCOL.json').read_text())
    result=json.loads((folder/'PARAMETERS.json').read_text())
    source=ROOT/protocol['source']
    if sha(source)!=protocol['source_sha256']:
        raise ValueError('Input changed after preregistration')
    differences=[]
    for file,digest in protocol['code_sha256'].items():
        frozen=folder/'source_snapshot'/file
        pinned=frozen if frozen.exists() else ROOT/file
        if sha(pinned)!=digest:
            raise ValueError('Pinned solver-time code/input differs: '+file)
        if sha(ROOT/file)!=digest:
            differences.append(dict(path=file,pinned_sha256=digest,live_sha256=sha(ROOT/file)))
    animation=json.loads(source.read_text());side=protocol['side']
    path=DutySpline(HandRig(side),[animation['frames'][i] for i in protocol['frames']],protocol['controls'],protocol.get('mode','correction'))
    z=np.asarray(result['parameters']);certificate=path.certificate(z)
    if not (certificate['continuous_sufficient_kinematic_bounds'] and
            certificate['continuous_joint_rate_bound']):
        publish(folder/args.output,dict(schema='duty-spline-surface-audit/v1',status='failed',
             reason='Continuous native/chart/reach emission guard fails; infeasible proposal not rendered',
             certificate=certificate,rig_promoted=False))
        print('NO_VALID_EMISSION',flush=True);return
    skins={s:Skin(s,scale=.7284) for s in (side,)}
    ops={s:catmull_clark(len(skins[s].vertices),skins[s].faces,2,limit=True) for s in skins}
    sites=[(i,0.) for i in protocol['frames']]
    sites.extend((i,u) for i in protocol['frames'][:-1] for u in protocol['independent_audit_fractions'])
    sample_plan=None
    cache_name='audit_sites'
    filename=lambda k,i,u:f'{k}_{i}_{u:.6f}.json'
    if args.sample_plan:
        plan_path=args.sample_plan.resolve();plan_path.relative_to(ROOT)
        plan=json.loads(plan_path.read_text())
        if plan['source_sha256']!=protocol['source_sha256'] or plan['frames']!=protocol['frames']:
            raise ValueError('Independent sample plan must retain frozen source/window')
        fractions=plan['fractions']
        if not fractions or any(not np.isfinite(u) or not 0.<u<1. for u in fractions) or len(set(fractions))!=len(fractions):
            raise ValueError('Distinct finite independent interior fractions required')
        sites=[(i,0.) for i in protocol['frames']]
        sites.extend((i,u) for i in protocol['frames'][:-1] for u in fractions)
        sample_plan=dict(path=plan_path.relative_to(ROOT).as_posix(),sha256=sha(plan_path),fractions=fractions)
        cache_name='audit_sites_'+sha(plan_path)[:16]
        filename=lambda k,i,u:f'{k}_{i}_{u:.12f}.json'
    records={k:[] for k in ('unconstrained_c2','contact_c2')}
    tasks=[]
    for k,parameters in (('unconstrained_c2',path.seed),('contact_c2',z)):
        for i,u in sites:
            site_path=folder/cache_name/filename(k,i,u)
            t=float(animation['frames'][i]['t']+u*(animation['frames'][i+1]['t']-animation['frames'][i]['t'])) if u else float(animation['frames'][i]['t'])
            frame=path.at(t,parameters)
            if site_path.exists():
                payload=json.loads(site_path.read_text())
                if payload['source_sha256']!=sha(source) or payload['parameters_sha256']!=sha(folder/'PARAMETERS.json') or payload['protocol_sha256']!=sha(folder/'PROTOCOL.json'):
                    raise ValueError('Archived independent site input mismatch')
                record=payload['record']
            else:
                tasks.append((k,i,u,frame))
                continue
            records[k].append(record)
            print(k,i,u,record['sampled_playing_clear'],record['maximum_penetration_mm'],flush=True)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize_worker,
                             initargs=(animation,side)) as executor:
        for k,i,u,record in executor.map(measure_site,tasks):
            publish(folder/cache_name/filename(k,i,u),
                dict(schema='duty-spline-independent-site/v1',status='reported',
                    source_sha256=sha(source),protocol_sha256=sha(folder/'PROTOCOL.json'),
                    parameters_sha256=sha(folder/'PARAMETERS.json'),record=record))
            records[k].append(record)
            print(k,i,u,record['sampled_playing_clear'],record['maximum_penetration_mm'],flush=True)
    for value in records.values():
        value.sort(key=lambda r:(r['native_index'],r['fraction']))
    summaries={k:summarize(v) for k,v in records.items()}
    report=dict(schema='duty-spline-surface-audit/v1',status='reported',
         protocol_sha256=sha(folder/'PROTOCOL.json'),parameters_sha256=sha(folder/'PARAMETERS.json'),
         audit_code_sha256=sha(Path(__file__)),source_sha256=sha(source),summary=summaries,
         archived_generation_live_differences=differences,
         records=records,certificate=certificate,sample_plan=sample_plan,
         derivatives={k:derivatives(path,v) for k,v in [('unconstrained_c2',path.seed),('contact_c2',z)]},
         sampled_verdict='SAMPLED_PLAYING_CLEAR' if summaries['contact_c2']['sampled_playing_clear']==len(sites) else 'SAMPLED_PLAYING_FAIL',
         scope='Selected hand only, full level2 BOTH/MIXED interior skin and instrument; exact native+noncollocation sites; no interhand/body or continuous-time surface certificate',
         continuous_skin_clearance=False,whole_path_performance_accepted=False,comfort_validated=False,rig_promoted=False)
    publish(folder/args.output,report)
    print(json.dumps(dict(summary=summaries,derivatives=report['derivatives'],verdict=report['sampled_verdict'])),flush=True)


if __name__=='__main__':
    main()
