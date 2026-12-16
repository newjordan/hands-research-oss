"""Independent tangent/rest-landing replay with analytic matrix sample jets.

No import of the candidate classifier or its Jet2 sample helper. Same frozen rig
constants, not an independent physical model. Rebuild covers and scalar theorem.
"""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import numpy as np
from blockout.rig.interval_contact import ContactIntervals
from lab.piano_contact_pose_trial import PROTOCOL
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_normal_contact_trial import put,sha


def frac(raw):
    a,b,c,_=map(int,raw)
    return Fraction((-1)**a*b)*Fraction(2)**c


def run(bundle,out):
    if out.exists():raise FileExistsError(out)
    sources=json.loads((bundle/'SOURCES.json').read_text());bindings=0
    for p,h in sources.items():
        if sha(Path(p))!=h or sha(bundle/'sources'/h)!=h:raise ValueError('source mismatch '+p)
        bindings+=2
    data=json.loads((bundle/'INPUT.json').read_text())
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()))
    c=ContactIntervals(g.rig,g.rotation,g.keyboard,dps=80);iv,s=c.iv,c.s;n=len(data['reference'])
    def load(raw):
        a,b=map(frac,raw)
        x,y=iv.mpf(a.numerator)/a.denominator,iv.mpf(b.numerator)/b.denominator
        if x.a!=x.b or y.a!=y.b:raise ValueError('insufficient precision')
        return iv.mpf([x.a,y.b])
    def samples(box,direction):
        ch=g.rig.chains[0];W=c.array(c.bases[0][0]);H=c.array(c.bases[0][1])+iv.matrix(box[:3])
        dW,ddW=iv.matrix(3,3),iv.matrix(3,3);dH,ddH=iv.matrix(direction[:3]),iv.matrix(3,1)
        k=0
        for i,bone in enumerate(ch.bones):
            off=c.array(ch.off[i]);H,dH,ddH=H+W*off,dH+dW*off,ddH+ddW*off
            R,dR,ddR=c.array(ch.rel[i]),iv.matrix(3,3),iv.matrix(3,3)
            nd=sum(x[0]==bone for x in ch.dofs)
            for j in range(nd):
                q,v=box[3+k+j],direction[3+k+j];x,y,z=map(float,ch.dofs[k+j][2])
                K=c.array([[0,-z,y],[z,0,-x],[-y,x,0]]);KK=K*K
                A=c.rotation(ch.dofs[k+j][2],q)
                B=(iv.cos(q)*K+iv.sin(q)*KK)*v
                C=(-iv.sin(q)*K+iv.cos(q)*KK)*v*v
                R,dR,ddR=R*A,dR*A+R*B,ddR*A+2*dR*B+R*C
            k+=nd
            W,dW,ddW=W*R,dW*R+W*dR,ddW*R+2*dW*dR+W*ddR
        answer=[];angles=np.linspace(-math.acos(.15),math.acos(.15),9)
        for u in (.55,.7,.85,1.):
            w,zp,zm=map(s,ch._sect_at(2,min(u,.95)))
            for sn,cs in zip(np.sin(angles),np.cos(angles)):
                local=iv.matrix([s(sn)*w,s(ch.L[2])*s(u),(zp-zm)/2+s(cs)*(zp+zm)/2*s(ch.palm_sign[2])])
                answer.append(((H+W*local)[2],(dH+dW*local)[2],(ddH+ddW*local)[2]))
        return answer
    def soft(points):
        z0,v0=points[0][:2];pairs=[(s(1),s(0))]
        for z,v,_ in points[1:]:
            w=iv.exp(-(z-z0)/s(.0015));pairs.append((w,-w*(v-v0)/s(.0015)))
        total=sum(w for w,dw in pairs);dtotal=sum(dw for w,dw in pairs)
        num=sum(w*(p[0]-z0) for (w,dw),p in zip(pairs,points))
        dnum=sum(dw*(p[0]-z0)+w*(p[1]-v0) for (w,dw),p in zip(pairs,points))
        return z0+num/total,v0+dnum/total-num*dtotal/total**2
    q=[s(x) for x in data['reference']];zero=[s(0)]*n;initial=samples(q,zero);height=soft(initial)[0]
    gradients=[];sample_grad=[]
    for j in range(3,7):
        d=zero.copy();d[j]=s(1);p=samples(q,d);gradients.append(soft(p)[1]);sample_grad.append([v for z,v,a in p])
    results=[]
    for name,brief in json.loads((bundle/'RESULT.json').read_text())['grades'].items():
        grade=json.loads((bundle/(name+'.json')).read_text());T=float(grade['duration'])
        if name.startswith('actual30') and Fraction(T)<Fraction(data['onset'])-Fraction(data['permission']):raise ValueError('rounded horizon')
        M=s(g.limits.root_acceleration)+sum(s(g.limits.acceleration[j])*iv.mpf([0,max(abs(d.a),abs(d.b))]) for j,d in enumerate(gradients,3))
        linear=s(grade['initial_normal_speed_cap'])*s(T)/2+M*s(T)**2/4
        key=g.keyboard[data['policy']['pitch']]
        required=height-s(key['top'])+s(data['policy']['minimum_depth'])*s(.010)*(s(key['y0'])+s(key['l'])-s(data['policy']['hitpad'][1]))/s(key['l'])-s(1e-9)
        for field,value in [('linear_stroke_exact',linear),('required_stroke_exact',required)]:
            saved=load(grade[field])
            if not saved.a<=value.a<=value.b<=saved.b:raise ValueError('scalar theorem mismatch '+field)
        box=[load(x)for x in grade['initial_box_exact']]
        for j in range(3,7):
            A,V,t=map(Fraction,(g.limits.acceleration[j],g.limits.speed[j],T))
            radius=A*t*t/2 if t<=V/A else V*t-V*V/(2*A)
            lo=max(Fraction(g.limits.lower[j]),Fraction(data['reference'][j])-radius)
            hi=min(Fraction(g.limits.upper[j]),Fraction(data['reference'][j])+radius)
            if not frac(grade['initial_box_exact'][j][0])<=lo<=hi<=frac(grade['initial_box_exact'][j][1]):raise ValueError('tube containment')
        splits={v['route']:v for v in grade['splits']};leaves={v['route']:v for v in grade['leaves']}
        if len(splits)!=len(grade['splits']) or len(leaves)!=len(grade['leaves']) or splits.keys()&leaves.keys():raise ValueError('duplicate route')
        stack=[('',box)];visited=set();count=0;unresolved=0;slacks=[];not_nested=0;max_upper_difference=0.
        while stack:
            route,cell=stack.pop();visited.add(route)
            if route in splits:
                branch=splits[route];j=branch['coordinate'];cut=load(branch['midpoint_exact'])
                if not cell[j].a<cut.a==cut.b<cell[j].b:raise ValueError('invalid branch')
                a,b=cell.copy(),cell.copy();a[j]=iv.mpf([cell[j].a,cut.b]);b[j]=iv.mpf([cut.a,cell[j].b])
                stack.extend([(route+'L',a),(route+'R',b)]);continue
            if route not in leaves:raise ValueError('coverage gap')
            leaf=leaves[route]
            if leaf['status']=='unresolved':unresolved+=1;continue
            delta=[x-y for x,y in zip(cell,q)]
            domain=[iv.mpf([min(x.a,y.a),max(x.b,y.b)])for x,y in zip(cell,q)]
            whole=samples(domain,delta);upper=[]
            for i,point in enumerate(whole):
                first=sum((gradients[k]-sample_grad[k][i])*delta[3+k] for k in range(4))
                upper.append((height-initial[i][0]+first-point[2]/2).b)
            remainder=iv.mpf([max(upper),max(upper)]);slack=required-linear-remainder
            if slack.a<=0:
                # Trial may intersect Taylor with a direct sample hull. Rebuild
                # that independent interval FK to retain exactly that tightening.
                endpoints=samples(cell,zero)
                pad_lower=min(p[0].a for p in endpoints)
                direct=height+sum(d*(cell[j]-q[j])for j,d in enumerate(gradients,3))-iv.mpf([pad_lower,pad_lower])
                remainder=iv.mpf([min(remainder.b,direct.b),min(remainder.b,direct.b)])
                slack=required-linear-remainder
            if slack.a<=0:raise ValueError('replay does not exclude '+name+':'+route)
            # Candidate enclosure may be wider; only replay positivity and an
            # upper-bound comparison are required, never interval equality.
            stored=load(leaf['remainder_upper_exact'])
            if remainder.b>stored.b:
                not_nested+=1;max_upper_difference=max(max_upper_difference,float((remainder-stored).b))
            stored_slack=load(leaf['slack_lower_exact'])
            if stored_slack.a<=0:raise ValueError('saved leaf not excluded')
            # Check consistency against the stored theorem inputs separately.
            old_required=load(grade['required_stroke_exact']);old_linear=load(grade['linear_stroke_exact'])
            if stored_slack.b>(old_required-old_linear-stored).b:raise ValueError('inconsistent saved slack')
            count+=1;slacks.append(float(slack.a))
        if visited!=splits.keys()|leaves.keys():raise ValueError('unreachable certificate row')
        if (count!=grade['excluded_leaves'] or unresolved!=grade['unresolved_leaves'] or
                (grade['status']=='certified_infeasible')!=(unresolved==0)):raise ValueError('grade mismatch')
        results.append(dict(name=name,excluded_leaf_checks=count,unresolved_leaves=unresolved,coverage_nodes=len(visited),minimum_replayed_slack_m=min(slacks)if slacks else None,non_nested_upper_bounds=not_nested,maximum_upper_bound_difference_m=max_upper_difference))
        print(name,count,unresolved,flush=True)
    out.mkdir(parents=True)
    result=dict(schema='tangent-landing-independent-replay/v1',results=results,source_bindings=bindings,source_mismatches=0,arithmetic_mismatches=0,coverage_gaps=0,
                limitations=['same nominal frozen geometry','terminal coordinate rest only','not an accepted performance'])
    put(out/'AUDIT.json',result)
    put(out/'REPLAY_BINDINGS.json',{str(p):sha(p)for p in [Path(__file__),Path('blockout/rig/interval_contact.py'),bundle/'INPUT.json',bundle/'RESULT.json',bundle/'SOURCES.json']})
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.bundle,a.out)
