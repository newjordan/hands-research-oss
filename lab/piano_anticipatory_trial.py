"""Research-only anticipatory index preparation, retaining saved thumb knot jets.

Inserted knots reconstruct polynomial pieces, so no bit-identical thumb path is
claimed and a screen survivor must be reclassified over its complete horizon.
Native screening proposes trajectories; only the existing closed-time interval
bundle may certify one. Source times, duties and physical limits are immutable.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path

import numpy as np

from blockout.rig.interval_entry import certify_entry_path
from lab.piano_handoff_trial import put, archive
from lab.piano_interval_thumb_trial import native_margin
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff, derivative, value


def jets(c, t):
    ts = np.array(c['times'])
    if t in ts:
        j = int(np.flatnonzero(ts == t)[0])
        return tuple(np.array(c[k][j]) for k in ('coordinates','velocities','accelerations'))
    i = min(max(int(np.searchsorted(ts, t, side='right'))-1, 0),len(ts)-2)
    if t >= ts[-1]:
        return np.array(c['coordinates'][-1]), np.array(c['velocities'][-1]), np.array(c['accelerations'][-1])
    h = ts[i+1]-ts[i]
    co = power_coeff(*[np.array(c[k][j]) for j in (i,i+1)
                        for k in ('coordinates','velocities','accelerations')], h)
    u = (t-ts[i])/h
    return value(co,u), value(derivative(co)/h,u), value(derivative(derivative(co))/h**2,u)


def combine(g, saved, target, edge_offset, edge_v, edge_a, direction):
    start = saved['times'][0]; end = g.by_id[16].start
    edge = end-g.spec.attack_lead
    sl = slice(3+g.rig.sl[1],3+g.rig.sl[2])
    old = np.array(saved['coordinates'][0])[sl]
    target = np.array(target)[sl]
    zero = np.zeros(4)
    e = target+edge_offset*direction
    idx = dict(times=[start,edge,end], coordinates=[old,e,target],
               velocities=[zero,edge_v*direction,zero],
               accelerations=[zero,edge_a*direction,zero])
    ts = sorted(set(saved['times']+[edge,end,end+.001]))
    q=[];v=[];a=[]
    for t in ts:
        qq,vv,aa=jets(saved,t); iq,iv,ia=jets(idx,t)
        qq[sl],vv[sl],aa[sl]=iq,iv,ia
        # Preserve bit-identical wrist and exact zero wrist jets.
        qq[:3]=saved['coordinates'][0][:3]; vv[:3]=0.;aa[:3]=0.
        q.append(qq.tolist());v.append(vv.tolist());a.append(aa.tolist())
    return dict(schema='anticipatory-index-proposal/v1',times=ts,roles=[[15,0],[16,1]],
                coordinates=q,velocities=v,accelerations=a,
                proposal=dict(edge_offset=edge_offset,edge_velocity=edge_v,
                              edge_acceleration=edge_a,direction=direction.tolist()))


def screen(g,c,samples=33):
    fail=Counter();peakv=peaka=0.
    q,v,a=(np.array(c[k]) for k in ('coordinates','velocities','accelerations'))
    ts=np.array(c['times']);roles=tuple(map(tuple,c['roles']))
    for i,h in enumerate(np.diff(ts)):
        co=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
        dc=derivative(co)/h; dd=derivative(dc)/h
        for u in np.linspace(0,1,samples):
            t=ts[i] if u==0 else ts[i+1] if u==1 else ts[i]+h*u
            pose=value(co,u);vv=value(dc,u);aa=value(dd,u)
            active=tuple((s,f) for s,f in roles if g.by_id[s].start<=t<=g.by_id[s].end)
            fail.update(g.geometry_reasons(t,pose,active,roles))
            if native_margin(g,pose)<-1e-9:fail['thumb facing']+=1
            if np.any(pose<np.array(g.limits.lower)-1e-12) or np.any(pose>np.array(g.limits.upper)+1e-12):fail['position']+=1
            if np.any(abs(vv)>g.limits.speed):fail['speed']+=1
            if np.any(abs(aa)>g.limits.acceleration):fail['acceleration']+=1
            peakv=max(peakv,float(max(abs(vv[3:]))));peaka=max(peaka,float(max(abs(aa[3:]))))
    return dict(failures=dict(fail),peak_joint_speed=peakv,peak_joint_acceleration=peaka)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=False)
    if any(k.startswith('RIG_') or k in ('PIANO_OVR','HAND_MODEL') for k in os.environ):
        raise ValueError('refuse model overrides')
    root=Path('artifacts/realism')
    cp=root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    pp=root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json'
    ep=root/'piano_handoff_20261015_iteration26_v3/ENDPOINT_SEARCH.json'
    saved=json.loads(cp.read_text());g=graph_from_protocol(json.loads(pp.read_text()))
    target=json.loads(ep.read_text())['survivors'][0]['q']
    attempts=[];winner=None
    directions=[np.array(x,float) for x in ([0,-1,-1,-1],[0,0,-1,-1],[0,-1,0,0],[0,0,0,-1],[0,0,-1,0])]
    for direction in directions:
        for e in (.02,.04,.06,.08,.10):
            for ev,ea in ((0.,0.),(-2.,80.),(-3.,120.),(-4.,160.),(-5.,190.)):
                c=combine(g,saved,target,e,ev,ea,direction)
                r=screen(g,c)
                attempts.append(dict(proposal=c['proposal'],**r))
                if not r['failures']:
                    winner=c;break
            if winner:break
        print('DIRECTION',direction.tolist(),'attempts',len(attempts),'survivor',winner is not None,flush=True)
        put(out/f'SEARCH_{len(attempts):03d}.json',dict(attempts=attempts))
        if winner:break
    if winner:
        put(out/'CANDIDATE.json',winner)
        cert=certify_entry_path(g,*[winner[k] for k in ('times','roles','coordinates','velocities','accelerations')])
        put(out/'CERTIFICATE.json',cert)
        print('ANTICIPATORY_INTERVAL_RESULT',cert['status'],cert['evaluated_cells'],flush=True)
    else:
        put(out/'BLOCKER.json',dict(status='inconclusive',reason='finite anticipatory family has no native-screen survivor; not impossibility',performance_accepted=False))
        print('ANTICIPATORY_SCREEN_NO_SURVIVOR',len(attempts),flush=True)
    archive(out,[cp,pp,ep])


if __name__=='__main__':
    main()
