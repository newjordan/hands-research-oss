"""Independent exact-rational joint grades and high-precision composite witnesses.

Consumes saved POWER coefficients, not optimizer arrays or Family.path. Saved
binary64 coefficients/durations are exact reals here. This reports their tiny
join defects rather than asserting exact C2 by floating Hermite construction.
Wrist is reconstructed from the nominal nonlinear soft-pad model; it is never
passed to a quintic wrist classifier. No optimizer, no performance admission.
"""
import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from mpmath.ctx_iv import MPIntervalContext
from blockout.rig.interval_pad_acceleration import PadAccelerationIntervals
from blockout.rig.interval_upper import UpperKeyIntervals
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL


def exact(x):return F.from_float(float(x))
def deriv(c,h):return [F(i)*c[i]/h for i in range(1,len(c))]
def at(c,u):
    y=F(0)
    for a in c[::-1]:y=y*u+a
    return y

def power_bernstein(c):
    n=len(c)-1
    return [sum((c[k]*F(math.comb(i,k),math.comb(n,k)) for k in range(i+1)),F(0)) for i in range(n+1)]

def split(b):
    levels=[b]
    while len(levels[-1])>1:levels.append([(x+y)/2 for x,y in zip(levels[-1],levels[-1][1:])])
    return [r[0] for r in levels],[r[-1] for r in levels[::-1]]

def margin_grade(c,budget=4095,depth=20):
    stack=[(power_bernstein(c),0,F(0),F(1))];states=Counter();witness=None;cells=0
    while stack:
        b,d,lo,hi=stack.pop();cells+=1
        if min(b)>=0:states['certified']+=1;continue
        l,r=split(b);mid=l[-1]
        if mid<0:
            states['witnessed_violation']+=1
            if witness is None:witness=dict(fraction=str((lo+hi)/2),margin_exact=str(mid),margin=float(mid))
        elif d>=depth or cells>=budget:states['unresolved']+=1
        else:stack.extend([(r,d+1,(lo+hi)/2,hi),(l,d+1,lo,(lo+hi)/2)])
    return dict(status='witnessed_violation' if states['witnessed_violation'] else 'unresolved' if states['unresolved'] else 'certified',cells=cells,leaf_counts=dict(states),witness=witness)


def bounds(x):return [math.nextafter(float(x.a),-math.inf),math.nextafter(float(x.b),math.inf)]
def rat(iv,x):return iv.mpf(x.numerator)/iv.mpf(x.denominator)


def run(bundles,out):
    if out.exists():raise FileExistsError(out)
    if not bundles:raise ValueError('nonempty source bundles required')
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()));rows=[];bindings=0
    ci=PadAccelerationIntervals(g.rig,g.rotation,g.keyboard,dps=75)
    upper=UpperKeyIntervals(g.rig,g.rotation,g.keyboard,g.piano,dps=75);upper.allowed=(None,)*5
    from blockout.rig.interval_keybed import KeybedIntervals
    bed=KeybedIntervals(g.rig,g.rotation,g.keyboard,g.piano,dps=75)
    for bundle in bundles:
        sources=json.loads((bundle/'SOURCES.json').read_text())
        for p,h in sources.items():
            if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h or hashlib.sha256((bundle/'sources'/h).read_bytes()).hexdigest()!=h:
                raise ValueError('stale source: '+p)
            bindings+=1
        default_input=json.loads((bundle/'INPUT.json').read_text()) if (bundle/'INPUT.json').exists() else None
        for proposal in sorted(bundle.glob('PROPOSAL_*.json')):
            row=json.loads(proposal.read_text())
            inp=json.loads((bundle/row['input_file']).read_text()) if 'input_file' in row else default_input
            if inp is None:raise ValueError('missing bound proposal input')
            knots=inp.get('knots',[0.,inp['T'],inp['T']+inp['B']]);steps=[exact(float(b-a)) for a,b in zip(knots,knots[1:])]
            cs=[[[exact(x) for x in c] for c in np.array(part).T] for part in row['angular_coefficients']]
            ds=[[exact(x) for x in np.array(part)[:,0]] for part in row['depth_coefficients']]
            grades=[]
            for i,(channels,h) in enumerate(zip(cs,steps)):
                for j,c in enumerate(channels):
                    derivatives=[c,deriv(c,h),deriv(deriv(c,h),h)]
                    for k,(name,low,high) in enumerate([('position',g.limits.lower[3+j],g.limits.upper[3+j]),('speed',-12.,12.),('acceleration',-200.,200.)]):
                        for side in ('lower','upper'):
                            p=[(v if side=='lower' else -v) for v in derivatives[k]]
                            p[0]+= -exact(low) if side=='lower' else exact(high)
                            grades.append(dict(span=i,channel=3+j,predicate=name+'_'+side,**margin_grade(p)))
            # Join defects are computed on serialized coefficients, not guessed
            # from the common floating inputs used during synthesis.
            defects={}
            for k,name in enumerate(('position','speed','acceleration')):
                vals=[]
                for i in range(len(cs)-1):
                    for j in range(4):
                        l,r=cs[i][j],cs[i+1][j]
                        for _ in range(k):l=deriv(l,steps[i]);r=deriv(r,steps[i+1])
                        vals.append(abs(at(l,F(1))-r[0]))
                    l,r=ds[i],ds[i+1]
                    for _ in range(k):l=deriv(l,steps[i]);r=deriv(r,steps[i+1])
                    vals.append(abs(at(l,F(1))-r[0]))
                defects[name]=float(max(vals,default=F(0)))
            # Rational sample selection is independent from trial path and jets.
            # The interval computation below, NOT float peak picking, proves a
            # witness. Any one witness suffices to reject the whole trajectory.
            candidates=[]
            for i,(channels,h) in enumerate(zip(cs,steps)):
                for u in map(lambda n:F(n,64),range(65)):
                    A=[at(deriv(deriv(c,h),h),u) for c in channels]
                    candidates.append((max(map(abs,A)),i,u))
            _,i,u=max(candidates)
            def composite(i,u):
                h=steps[i];q=[ci.s(x) for x in inp['reference']];v=[ci.s(0)]*len(q);a=v.copy()
                q[:3]=[ci.s(0)]*3
                for j,c in enumerate(cs[i]):
                    q[3+j]=rat(ci.iv,at(c,u));v[3+j]=rat(ci.iv,at(deriv(c,h),u));a[3+j]=rat(ci.iv,at(deriv(deriv(c,h),h),u))
                d=rat(ci.iv,at(ds[i],u));dv=rat(ci.iv,at(deriv(ds[i],h),u));da=rat(ci.iv,at(deriv(deriv(ds[i],h),h),u))
                pad=ci.pad_jet(q,v,a,0)
                wp=[ci.s(inp['pad_xy'][0])-pad[0].x,ci.s(inp['pad_xy'][1])-pad[1].x,ci.s(g.keyboard[69]['top'])-d-pad[2].x]
                wv=[-pad[0].v,-pad[1].v,-dv-pad[2].v];wa=[-pad[0].a,-pad[1].a,-da-pad[2].a]
                if inp.get('depth_model')=='dimensionless_depth_times_actual_y_lever':
                    eq=[ci.s(x) for x in inp['reference']];eq[:3]=[ci.s(0)]*3
                    for j,c in enumerate(cs[0]):eq[3+j]=rat(ci.iv,c[0])
                    zero=[ci.s(0)]*len(eq);ep=ci.pad_jet(eq,zero,zero,0)
                    wx=ci.s(inp['pad_xy'][0])-ep[0].x;wy=ci.s(inp['pad_xy'][1])-ep[1].x
                    key=g.keyboard[69];ly=ci.s(.010)/ci.s(key['l'])
                    lever=ci.s(.010)*(ci.s(key['y0'])+ci.s(key['l'])-pad[1].x-wy)/ci.s(key['l'])
                    D,DV,DA=[x/ci.s(inp['travel']) for x in (d,dv,da)]
                    wp=[wx,wy,ci.s(key['top'])-D*lever-pad[2].x]
                    wv=[ci.s(0),ci.s(0),-DV*lever+D*ly*pad[1].v-pad[2].v]
                    wa=[ci.s(0),ci.s(0),-DA*lever+2*DV*ly*pad[1].v+D*ly*pad[1].a-pad[2].a]
                return q,wp,wv,wa
            q,wp,wv,wa=composite(i,u)
            norms=[ci.iv.sqrt(sum(x*x for x in a)) for a in (wv,wa)]
            witness=dict(span=i,fraction=str(u),wrist_speed_mps=bounds(norms[0]),wrist_acceleration_mps2=bounds(norms[1]),wrist_acceleration_violated=bool(norms[1].a>ci.s(15).b))
            # Full upper-key section margins at actual compensated entry, with
            # explicit no-permission left boundary policy and outward arithmetic.
            q,wp,_,_=composite(0,F(0));q[:3]=wp
            entry=[]
            for f in range(5):
                for name,value in upper.margins(q,f,g.spec.environment_tolerance).items():
                    if value.b<0:entry.append(dict(finger=f,section=name,margin_m=bounds(value)))
            environment=[]
            upper.allowed=(69,None,None,None,None)
            # Active local permission with pose-inferred moving keys at onset and held.
            for si,su in [(len(cs)-2,F(1)),(len(cs)-1,F(1,2)),(len(cs)-1,F(1))]:
                q,wp,_,_=composite(si,su);q[:3]=wp
                for f in range(5):
                    for family,margins in [('upper',upper.margins(q,f,g.spec.environment_tolerance)),('mechanical_bed',bed.margins(q,f,g.spec.environment_tolerance))]:
                        for name,value in margins.items():
                            if value.b<0:environment.append(dict(family=family,span=si,fraction=str(su),finger=f,section=name,margin_m=bounds(value)))
            upper.allowed=(None,)*5
            by={}
            for kind in ('position','speed','acceleration'):
                part=[r for r in grades if r['predicate'].startswith(kind)]
                by[kind]='witnessed_violation' if any(r['status']=='witnessed_violation' for r in part) else 'unresolved' if any(r['status']=='unresolved' for r in part) else 'certified'
            minimum=min((r['witness']['margin'] for r in grades if r['witness']),default=0)
            result=dict(proposal=str(proposal),proposal_sha256=hashlib.sha256(proposal.read_bytes()).hexdigest(),joint_grades=by,joint_subgrades=len(grades),exact_rational_cells=sum(r['cells'] for r in grades),joint_failure_witnesses=[r for r in grades if r['witness']],largest_join_defects=defects,exact_C2_of_saved_coefficients=not any(defects.values()),composite_wrist_witness=witness,no_permission_entry_section_violations=entry,permitted_onset_hold_section_violations=environment,input_sha256=hashlib.sha256((bundle/row.get('input_file','INPUT.json')).read_bytes()).hexdigest(),performance_accepted=False)
            print(proposal,by,'wrist',witness['wrist_acceleration_mps2'],'entry sections',len(entry),flush=True);rows.append(result)
    result=dict(schema='free-entry-independent-grades/v1',rows=rows,source_bindings=bindings,source_mismatches=0,arithmetic_mismatches=0,all_saved_proposals_rejected=all(any(v=='witnessed_violation' for v in r['joint_grades'].values()) or r['composite_wrist_witness']['wrist_acceleration_violated'] or r['no_permission_entry_section_violations'] or r['permitted_onset_hold_section_violations'] for r in rows),limitations=['serialized power coefficients have reported tiny floating join defects, not exact C2 certificates','wrist and envelope are point witnesses only','proxy geometry not hardware roundoff or uncertainty','not full passage or interhand admission'],performance_accepted=False)
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundles',nargs='+',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.bundles,a.out)
