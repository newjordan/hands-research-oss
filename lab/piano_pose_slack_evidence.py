"""Independent candidate replay and evidence inventory; not performance acceptance."""
import argparse
import json
from pathlib import Path
import numpy as np
from blockout import piano
from blockout.contact import on_key
from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_context_preparation_audit import value, differentiate, scalar_extrema, vector_peak
from lab.piano_interval_contact_trial import digest


def audit(root, out, samples=513):
    out.mkdir(parents=True, exist_ok=False)
    patch = json.loads((root/'PATCH.json').read_text())
    proto = json.loads((root/'PROTOCOL.json').read_text())
    trial = json.loads((root/'RESULT.json').read_text())
    selected = trial['trials'][trial['selected_trial']]
    for p, h in trial['input_hashes'].items():
        assert digest(p) == h and digest(root/'source_snapshot'/h) == h
    g = graph_from_protocol(proto)
    q, v, a, ts = [np.asarray(patch[k], float) for k in ('coordinates', 'velocities', 'accelerations', 'times')]
    roles = tuple(map(tuple, patch['roles']))
    assert all(np.isfinite(x).all() for x in (q,v,a,ts)) and np.all(np.diff(ts)>0)
    seedpath = next(Path(p) for p in trial['input_hashes'] if p.endswith('all_digits/PATCH.json'))
    seed = json.loads(seedpath.read_text())
    np.testing.assert_array_equal(ts, seed['times'])
    assert roles == tuple(map(tuple, seed['roles']))
    np.testing.assert_array_equal(v[[0,-1]], np.zeros_like(v[[0,-1]]))
    np.testing.assert_array_equal(a[[0,-1]], np.zeros_like(a[[0,-1]]))
    if trial['schema']=='piano-anchored-bump-trial/v1':
        for name,actual in (('coordinates',q),('velocities',v),('accelerations',a)):
            np.testing.assert_array_equal(actual[[0,-1]],np.asarray(seed[name])[[0,-1]])
    else:
        np.testing.assert_allclose(q-np.asarray(seed['coordinates']), np.asarray(selected['offset'])[None,:]+np.zeros_like(q), atol=1e-15, rtol=0)
    lower, upper = np.asarray(g.limits.lower), np.asarray(g.limits.upper)
    speed, acc = np.asarray(g.limits.speed), np.asarray(g.limits.acceleration)
    summaries, failures, all_coeff = [], [], []
    for s, h in enumerate(np.diff(ts)):
        c = np.zeros((6,q.shape[1])); c[0]=q[s]; c[1]=h*v[s]; c[2]=h*h*a[s]/2
        rhs=np.array([q[s+1]-c[:3].sum(0), h*v[s+1]-c[1]-2*c[2], h*h*a[s+1]-2*c[2]])
        c[3:] = np.linalg.solve(np.array([[1.,1.,1.],[3.,4.,5.],[6.,12.,20.]]),rhs)
        all_coeff.append(c)
        pl, ph, _=scalar_extrema(c)
        detail=dict(segment=s, position_margin=float(np.min(np.minimum(pl-lower,upper-ph))), dimensionless_jerk=0., native_sites=0, minimum_contact=float('inf'), maximum_environment=0., minimum_self=float('inf'))
        for order, bounds, name in ((1,speed,'speed'),(2,acc,'acceleration')):
            d=differentiate(c,order)/h**order; dl,dh,_=scalar_extrema(d)
            detail[name+'_utilization']=float(np.max(np.maximum(abs(dl),abs(dh))/bounds))
            detail['wrist_'+name+'_utilization']=vector_peak(d)/(g.limits.root_speed if order==1 else g.limits.root_acceleration)
        j=differentiate(c,3)/h**3
        for k in range(q.shape[1]):
            squared=np.polynomial.polynomial.polymul(j[:,k],j[:,k])/(upper[k]-lower[k])**2
            detail['dimensionless_jerk'] += float(h*(ts[-1]-ts[0])**5*np.sum(squared/np.arange(1,len(squared)+1)))
        events=[z for d in g.duties for t in (d.start,d.end,d.start-g.spec.attack_lead,d.end+g.spec.release_tail) for z in (np.nextafter(t,-np.inf),t,np.nextafter(t,np.inf))]
        fractions=sorted(set(np.linspace(0.,1.,samples))|{(t-ts[s])/h for t in events if ts[s]<t<ts[s+1]})
        for u in fractions:
            t=ts[s] if u==0 else ts[s+1] if u==1 else ts[s]+u*h
            pose=value(c,u)
            active=tuple((sid,f) for sid,f in roles if g.by_id[sid].start<=t<g.by_id[sid].end)
            why=g.geometry_reasons(t,pose,active,roles)
            if why: failures.append(dict(segment=s,time=float(t),reasons=list(why)))
            rr,rp,pads,sections,clearances=g._geometry(pose)
            detail['minimum_self']=min(detail['minimum_self'],float(min(clearances)))
            depths,keys={},[None]*5
            for sid,f in roles:
                duty=g.by_id[sid]; key=g.keyboard[duty.pitch]; pad=pads[f]
                if duty.start-g.spec.attack_lead<=t<=duty.end+g.spec.release_tail and pad_on_key(pad,key,g.keyboard):
                    depths[duty.pitch]=float(np.clip((key['top']-pad[2])/max(key['top']-key_surface(key,pad[1],1.),1e-9),0,1));keys[f]=duty.pitch
                if duty.start<=t<=duty.end:
                    assert on_key(duty.pitch,pad,g.keyboard),('strict ownership',s,t,f)
                    ylo,yhi=piano.hitpad(duty.pitch,f,False)
                    margin=min(pad[1]-ylo,yhi-pad[1],pad[2]-(key_surface(key,pad[1],1.)-g.spec.contact_tolerance),key_surface(key,pad[1],g.spec.minimum_hold_depth)-pad[2])
                    detail['minimum_contact']=min(detail['minimum_contact'],float(margin))
            residual=piano._key_env(depths,[p is not None for p in keys],rig=g.rig,pressing_keys=keys)(sections,rr,rp)
            detail['maximum_environment']=max(detail['maximum_environment'],float(max(residual)))
            detail['native_sites']+=1
        assert detail['position_margin']>=-1e-10 and detail['minimum_contact']>0
        assert all(detail[k]<=1 for k in ('speed_utilization','acceleration_utilization','wrist_speed_utilization','wrist_acceleration_utilization'))
        summaries.append(detail)
    assert not failures,failures[:5]
    total_jerk=sum(x['dimensionless_jerk'] for x in summaries)
    assert np.isclose(total_jerk,selected['dimensionless_jerk'],rtol=1e-7)
    files=[root/'PATCH.json',root/'PROTOCOL.json',root/'RESULT.json',Path(__file__),Path('lab/piano_pose_slack_trial.py')]
    hashes={str(p):digest(p) for p in files};(out/'source_snapshot').mkdir()
    for p,h in hashes.items():(out/'source_snapshot'/h).write_bytes(Path(p).read_bytes())
    result=dict(schema='piano-pose-slack-evidence/v1',status='reported',summaries=summaries,native_sites=sum(x['native_sites'] for x in summaries),native_failures=failures,dimensionless_jerk=total_jerk,baseline_jerk=trial['baseline']['dimensionless_jerk'],jerk_reduction_fraction=1-total_jerk/trial['baseline']['dimensionless_jerk'],input_hashes=hashes,performance_accepted=False,global_connected_phrase_accepted=False,continuous_geometry_certified=False)
    (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('input_hashes','summaries')},indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('out',type=Path);args=p.parse_args();audit(args.root,args.out)
