"""Fixed-wrist extension: release thumb before its actual permission closes.

Preserves the certified moving-entry prefix through source16 onset, reconstructs
its existing index path, and optimizes a continuation up to just before source17
starts. This intentionally does NOT claim the source16 closed end or source17.
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from blockout.rig.interval_entry import certify_entry_path
from lab.piano_moving_arrival_trial import MovingIndex
from lab.piano_moving_arrival_refine import replay
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff,derivative,value
from lab.piano_motion_grades import metrics
from lab.piano_handoff_trial import put,archive


def eval_jets(c,t):
    ts=np.array(c['times']);q,v,a=(np.array(c[k])for k in('coordinates','velocities','accelerations'))
    if t in ts:
        j=list(ts).index(t);return q[j].copy(),v[j].copy(),a[j].copy()
    i=max(0,min(len(ts)-2,int(np.searchsorted(ts,t,side='right')-1)))
    h=ts[i+1]-ts[i];p=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
    return tuple(value(x,(t-ts[i])/h)for x in(p,derivative(p)/h,derivative(derivative(p))/h**2))


class ReleaseExtension:
    def __init__(self,g,c):
        self.g,self.c=g,c;self.start=g.by_id[16].start;self.cut=c['times'][-1]
        self.edge=g.by_id[15].end+g.spec.release_tail;self.end=g.by_id[17].start-1e-6
        self.base,self.v0,self.a0=eval_jets(c,self.cut);self.lo=np.array(g.limits.lower)[7:11];self.hi=np.array(g.limits.upper)[7:11]
        self.times=np.array([self.cut,self.edge,self.end])
    def unpack(self,z):
        x=np.asarray(z[:24]).reshape(3,2,4)
        q=np.vstack((self.base[7:11],x[0]));v=np.vstack((self.v0[7:11],x[1]*12));a=np.vstack((self.a0[7:11],x[2]*200))
        amp=float(z[24]);return q,v,a,amp
    def candidate(self,z):
        iq,iv,ia,amp=self.unpack(z)
        # Start the scalar lift at the original source16 onset and finish before
        # thumb permission expires; thereafter hover. Times remain musical clocks.
        end_lift=self.edge-.001
        direction=np.array([-1.,1.,1.,1.]);d=end_lift-self.start
        lift=power_coeff(np.zeros(4),np.zeros(4),np.zeros(4),amp*direction,np.zeros(4),np.zeros(4),d)
        dl,ddl=derivative(lift)/d,derivative(derivative(lift))/d**2
        ts=sorted(set(self.c['times'])|set(self.times.tolist())|{end_lift})
        qs=[];vs=[];aas=[]
        thumb=np.array(self.c['coordinates'][-1])[3:7]
        for t in ts:
            q,v,a=eval_jets(self.c,t)
            if t>=self.start:
                if t>=end_lift:q[3:7]=thumb+amp*direction;v[3:7]=0.;a[3:7]=0.
                else:
                    u=(t-self.start)/d;q[3:7]=thumb+value(lift,u);v[3:7]=value(dl,u);a[3:7]=value(ddl,u)
            if t>=self.cut:
                i=0 if t<self.edge else 1;h=self.times[i+1]-self.times[i];p=power_coeff(iq[i],iv[i],ia[i],iq[i+1],iv[i+1],ia[i+1],h)
                u=(t-self.times[i])/h;q[7:11]=value(p,u);v[7:11]=value(derivative(p)/h,u);a[7:11]=value(derivative(derivative(p))/h**2,u)
            qs.append(q.tolist());vs.append(v.tolist());aas.append(a.tolist())
        return dict(schema='moving-entry-thumb-release-extension/v1',times=ts,roles=self.c['roles'],coordinates=qs,
            velocities=vs,accelerations=aas,performance_accepted=False,physical_note_on_certified=False,full_handoff_certified=False,
            not_checked_source17_gap=float(self.g.by_id[17].start-self.end))
    def residual(self,z):
        c=self.candidate(z);ts=np.array(c['times']);q,v,a=(np.array(c[k])for k in('coordinates','velocities','accelerations'))
        res=[]
        for i,h in enumerate(np.diff(ts)):
            if ts[i+1]<=self.start:continue
            p=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h);dp,ddp=derivative(p)/h,derivative(derivative(p))/h**2
            for u in np.linspace(0,1,13):
                t=ts[i] if u==0 else ts[i+1]if u==1 else ts[i]+h*u
                x=value(p,u);vv,aa=value(dp,u),value(ddp,u)
                rr,rp,pads,ss,_=self.g._geometry(x)
                # All below are proposal residuals; discontinuous native gates can
                # reject or stall a proposal but cannot admit it.
                keys=[69 if t<=self.edge else None,71,None,None,None]
                depths={}
                from blockout import piano
                from blockout.rig_qa import key_surface
                for f,pitch in enumerate(keys):
                    if pitch is not None:
                        k=self.g.keyboard[pitch];depths[pitch]=float(np.clip((k['top']-pads[f][2])/(k['top']-key_surface(k,pads[f][1],1)),0,1))
                env=np.array(piano._key_env(depths,[k is not None for k in keys],rig=self.g.rig,pressing_keys=keys)(ss,rr,rp))
                res.extend(np.maximum(env-.0002,0)/.0003)
                pad=pads[1];k=self.g.keyboard[71];yl,yh=piano.hitpad(71,1,False)
                res.extend([max(abs(pad[0]-k['x'])-(k['w']/2-k['gap']-.0004),0)/.0003,
                    max(yl+.0004-pad[1],0)/.0003,max(pad[1]-(yh-.0004),0)/.0003,
                    max(pad[2]-key_surface(k,pad[1],.82),0)/.0003])
                if t>=self.edge:res.append(max(.0002-pads[0][2],0)/.0003)
                else:res.append(0.)
                res.extend(np.maximum(np.array(self.g.limits.lower)-x,0)/.001)
                res.extend(np.maximum(x-np.array(self.g.limits.upper),0)/.001)
                res.extend(np.maximum(abs(vv)-11.8,0)*2)
                res.extend(np.maximum(abs(aa)-193.,0)/3)
                res.extend(aa*.00001)
        return np.asarray(res)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--max-nfev',type=int,default=200);p.add_argument('--certify',action='store_true');a=p.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284' or any(k.startswith('RIG_')or k in('HAND_MODEL','PIANO_OVR')for k in os.environ):raise ValueError('frozen scale/no overrides')
    if not 1<=a.max_nfev<=2000:raise ValueError('bounded optimization')
    a.out.mkdir(parents=True,exist_ok=False)
    root=Path('artifacts/realism');proto=root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json';g=graph_from_protocol(json.loads(proto.read_text()));c=json.loads(a.candidate.read_text());r=ReleaseExtension(g,c)
    qend=np.clip(r.base[7:11]+r.v0[7:11]*(r.end-r.cut)*.5,r.lo+1e-5,r.hi-1e-5)
    z=np.r_[np.vstack((qend,qend)).ravel(),np.zeros(16),.16]
    bounds=(np.r_[np.tile(r.lo,2),np.full(16,-1.),.08],np.r_[np.tile(r.hi,2),np.full(16,1.),.28])
    opt=least_squares(r.residual,np.clip(z,bounds[0]+1e-9,bounds[1]-1e-9),bounds=bounds,max_nfev=a.max_nfev,
        ftol=1e-10,xtol=1e-10,gtol=1e-10,x_scale='jac',diff_step=1e-6)
    c=r.candidate(opt.x);put(a.out/'CANDIDATE.json',c);diag=replay(g,c)
    put(a.out/'OPTIMIZATION.json',dict(cost=float(opt.cost),nfev=int(opt.nfev),proposal_vector=opt.x.tolist(),native_replay=diag,
        scipy_status=int(opt.status),performance_accepted=False))
    print('RELEASE_EXTENSION_NATIVE',opt.cost,opt.nfev,json.dumps(diag),flush=True)
    if a.certify:
        grade=certify_entry_path(g,c['times'],c['roles'],c['coordinates'],c['velocities'],c['accelerations']);put(a.out/'RESULT.json',grade)
        print('RELEASE_EXTENSION_CONTINUOUS',grade['status'],grade['evaluated_cells'],flush=True)
    put(a.out/'MOTION_METRICS.json',metrics(c,np.array(g.limits.speed),np.array(g.limits.acceleration)))
    archive(a.out,[proto,a.candidate,Path(__file__),Path('lab/piano_moving_arrival_refine.py'),Path('lab/piano_motion_grades.py')])


if __name__=='__main__':main()
