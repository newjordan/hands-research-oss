"""Independent stroke-region replay using Jet2 FK, not the trial's pad derivative.

Checks exact rational rate radii, dyadic branch cover, every excluded leaf, and
all live/blob source bindings. Shared native constants: not an independent
physical model or hardware-roundoff proof. Never upgrades unresolved to feasible.
"""
import argparse
from fractions import Fraction
import json
import math
import numpy as np
from pathlib import Path

from blockout.rig.interval_pad_acceleration import PadAccelerationIntervals, Jet2, mm, mv, add
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_normal_contact_trial import put, sha, bounds
from lab.piano_contact_pose_trial import PROTOCOL


def fraction(raw):
    sign,man,exponent,_=map(int,raw)
    return Fraction((-1)**sign*man)*(Fraction(2)**exponent)


def exact_bound(x):
    return [fraction(a) for a in x]


def run(bundle,out):
    if out.exists():raise FileExistsError(out)
    sources=json.loads((bundle/'SOURCES.json').read_text())
    bindings=0
    for p,h in sources.items():
        if sha(Path(p))!=h or sha(bundle/'sources'/h)!=h:
            raise ValueError('source mismatch: '+p)
        bindings+=2
    data=json.loads((bundle/'INPUT.json').read_text())
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ci=PadAccelerationIntervals(g.rig,g.rotation,g.keyboard,dps=75)
    iv,s=ci.iv,ci.s
    def load(raw):
        a,b=exact_bound(raw)
        # Build exact represented dyadics, avoiding any binary64 conversion.
        low=iv.mpf(a.numerator)/a.denominator
        high=iv.mpf(b.numerator)/b.denominator
        if low.a!=low.b or high.a!=high.b:
            raise ValueError('audit precision insufficient for stored endpoint')
        return iv.mpf([low.a,high.b])
    def sample_jets(coords, velocity):
        def C(x): return Jet2(s(x),s(0),s(0))
        def M(x): return [[C(t) for t in row] for row in np.asarray(x)]
        def rotation(axis,angle):
            x,y,z=map(float,axis);K=M([[0,-z,y],[z,0,-x],[-y,x,0]]);KK=mm(K,K)
            sn,cs=angle.sin(iv),angle.cos(iv)
            return [[C(int(i==j))+sn*K[i][j]+(1-cs)*KK[i][j] for j in range(3)] for i in range(3)]
        ch=g.rig.chains[0];W=M(ci.bases[0][0]);H=[C(t) for t in ci.bases[0][1]]
        qs=[Jet2(x,v,s(0)) for x,v in zip(coords,velocity)];k=0
        for i,bone in enumerate(ch.bones):
            H=add(H,mv(W,[C(x) for x in ch.off[i]]));R=M(ch.rel[i])
            nd=sum(d[0]==bone for d in ch.dofs)
            for j in range(nd):R=mm(R,rotation(ch.dofs[k+j][2],qs[3+k+j]))
            k+=nd;W=mm(W,R)
        points=[]
        for u in (.55,.7,.85,1.):
            w,zp,zm=map(C,ch._sect_at(2,min(u,.95)))
            for sn,cs in zip(np.sin(np.linspace(-math.acos(.15),math.acos(.15),9)),
                             np.cos(np.linspace(-math.acos(.15),math.acos(.15),9))):
                p=[C(sn)*w,C(ch.L[2])*C(u),(zp-zm)/2+C(cs)*(zp+zm)/2*C(ch.palm_sign[2])]
                points.append(add(H,mv(W,p)))
        return points
    def pad_bound(box):
        zero=s(0);local=[zero]*3+box[3:]
        center=[(x.a+x.b)/2 for x in local]
        domain=[iv.mpf([min(c.a,x.a),max(c.b,x.b)]) for c,x in zip(center,local)]
        delta=[x-c for x,c in zip(local,center)];zeros=[zero]*len(local)
        # Separate Jet2 scalar/list FK. Mean-value sample hull and soft-pad
        # arithmetic are independently reconstructed, then intersected.
        dp=sample_jets(domain,delta);cp=sample_jets(center,zeros)
        npad=sample_jets(local,zeros);points=[]
        for d,c,n in zip(dp,cp,npad):
            points.append([iv.mpf([max(n[j].x.a,(c[j].x+d[j].v).a),
                                  min(n[j].x.b,(c[j].x+d[j].v).b)]) for j in range(3)])
        hull=[iv.mpf([min(p[j].a for p in points),max(p[j].b for p in points)]) for j in range(3)]
        directional=ci.pad_jet(domain,delta,zeros,0)
        origin=ci.pad_jet(center,zeros,zeros,0)
        natural=ci.pad_jet(local,zeros,zeros,0)
        answer=[]
        for j in range(3):
            mean=origin[j].x+directional[j].v
            lo,hi=max(natural[j].x.a,mean.a,hull[j].a),min(natural[j].x.b,mean.b,hull[j].b)
            if lo>hi:raise ArithmeticError('disjoint replay enclosures')
            answer.append(box[j]+iv.mpf([lo,hi]))
        return answer
    results=[]
    for name in ('actual_rest_rest','rest_rest_36ms','rest_rest_40ms','actual_rest_free'):
        grade=json.loads((bundle/(name+'.json')).read_text())
        T=Fraction(grade['duration'])
        actual=Fraction(data['onset'])-Fraction(data['permission'])
        if name.startswith('actual') and T<actual:
            raise ValueError('unsafe rounded horizon')
        box=[load(raw) for raw in grade['initial_box_exact']]
        for j in grade['free_endpoint_coordinates']:
            V=Fraction(data['limits']['speed'][j]);A=Fraction(data['limits']['acceleration'][j])
            if j<3:
                V=min(V,Fraction(data['limits']['root_speed']))
                A=min(A,Fraction(data['limits']['root_acceleration']))
            if grade['terminal_velocity_zero_assumed']:
                radius=A*T*T/4 if T<=2*V/A else V*T-V*V/A
            else:
                radius=A*T*T/2 if T<=V/A else V*T-V*V/(2*A)
            a,b=exact_bound(grade['displacement_radii_exact'][str(j)])
            if not a<=radius<=b:raise ValueError('rate radius containment')
            ref=Fraction(data['reference'][j])
            lower=max(Fraction(data['limits']['lower'][j]),ref-radius)
            upper=min(Fraction(data['limits']['upper'][j]),ref+radius)
            aa,bb=exact_bound(grade['initial_box_exact'][j])
            if not aa<=lower<=upper<=bb:raise ValueError('initial tube containment')
        splits={x['route']:x for x in grade['splits']}
        leaves={x['route']:x for x in grade['leaves']}
        if len(splits)!=len(grade['splits']) or len(leaves)!=len(grade['leaves']) or splits.keys()&leaves.keys():
            raise ValueError('duplicate branch')
        pending=[('',box)];visited=set();checks=0;upper_bounds=[]
        unresolved=0
        while pending:
            route,cell=pending.pop();visited.add(route)
            if route in splits:
                node=splits[route];j=node['coordinate']
                if j not in range(3,7):raise ValueError('unexpected split coordinate')
                cut=load([node['cut_exact'],node['cut_exact']])
                if not cell[j].a<cut.a==cut.b<cell[j].b:raise ValueError('noninterior split')
                left,right=cell.copy(),cell.copy()
                left[j],right[j]=iv.mpf([cell[j].a,cut.b]),iv.mpf([cut.a,cell[j].b])
                pending.extend([(route+'R',right),(route+'L',left)])
            elif route in leaves:
                leaf=leaves[route]
                if leaf['status']=='unresolved':unresolved+=1;continue
                if leaf['status']!='excluded':raise ValueError('unknown leaf status')
                pad=pad_bound(cell)
                margins,oc=ci.margins(pad,**data['policy'])
                reason=leaf['reason']
                if reason=='black_occlusion':
                    if not any(inside for _,inside in oc):raise ValueError('occlusion mismatch')
                elif reason not in margins or not margins[reason].b<0:
                    raise ValueError('exclusion mismatch at '+name+':'+route)
                else:
                    upper_bounds.append(bounds(margins[reason])[1])
                checks+=1
            else:raise ValueError('missing branch: '+route)
        if visited!=splits.keys()|leaves.keys():raise ValueError('unreachable branch')
        expected='unresolved' if unresolved else 'certified_infeasible'
        if grade['status']!=expected:raise ValueError('unsafe status')
        results.append(dict(name=name,status=expected,excluded_leaf_checks=checks,
            unresolved_leaves=unresolved,coverage_nodes=len(visited),
            least_negative_exclusion_upper_m=max(upper_bounds) if upper_bounds else None))
        print(json.dumps(results[-1]),flush=True)
    out.mkdir(parents=True)
    put(out/'AUDIT.json',dict(schema='stroke-reach-independent-replay/v1',
        source_binding_checks=bindings,source_mismatches=0,arithmetic_mismatches=0,
        coverage_gaps=0,results=results,performance_accepted=False,
        independent_physical_model=False,native_roundoff_certified=False))
    # Replay code was authored after the trial snapshot. Bind it explicitly.
    refs={str(Path(__file__).relative_to(Path.cwd())):sha(Path(__file__))}
    refs.update({str(p):sha(p) for p in bundle.glob('*.json')})
    put(out/'REPLAY_BINDINGS.json',refs)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--bundle',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    run(args.bundle,args.out)
