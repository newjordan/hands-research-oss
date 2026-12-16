"""Opt-in contact-entry -> held-contact endpoint necessary-condition grade.

Full wrist translation and chosen digit endpoint are FREE inside rate tubes;
other digits are irrelevant to this pad predicate. Frozen rotation/model only.
Never returns feasible: any surviving box or resource limit is unresolved.
No motion construction, contact-policy change, or hardware-roundoff theorem.
"""
import math
import numpy as np

from .interval_contact import ContactIntervals
from .interval_contact_mean import MeanContactIntervals


class StrokeReachIntervals(MeanContactIntervals):
    @staticmethod
    def exact(box):
        return [[list(x) for x in v._mpi_] for v in box]

    def displacement(self, speed, acceleration, duration, end_rest):
        """Outward symmetric displacement radius from zero initial velocity.

        Rest/rest integrates min(A*t,A*(T-t),V); rest/free integrates min(A*t,V).
        The min of uncapped and capped formulas is NOT valid across the switch.
        """
        s = self.s
        V, A, T = map(s, (speed, acceleration, duration))
        if end_rest:
            threshold = 2*V/A
            slow, capped = A*T*T/4, V*T-V*V/A
        else:
            threshold = V/A
            slow, capped = A*T*T/2, V*T-V*V/(2*A)
        if T.b <= threshold.a:
            return slow
        if T.a >= threshold.b:
            return capped
        return self.iv.mpf([min(slow.a, capped.a), max(slow.b, capped.b)])

    def pad_derivative(self, box, tangent):
        """Factor moving distal origin and first sample before differentiating.

        Common translations cancel exactly from the normalized exponential
        weights. Keeping them in each exponent causes spurious interval width.
        This is the same frozen native soft pad, not a new contact model.
        """
        iv,s=self.iv,self.s
        ch=self.rig.chains[0]
        W=self.array(self.bases[0][0]);H=self.array(self.bases[0][1])+iv.matrix(box[:3])
        dW,dH=iv.matrix(3,3),iv.matrix(tangent[:3])
        q,dq=box[3:7],tangent[3:7]
        k=0
        for i,bone in enumerate(ch.bones):
            off=self.array(ch.off[i]);H,dH=H+W*off,dH+dW*off
            R,dR=self.array(ch.rel[i]),iv.matrix(3,3)
            nd=sum(d[0]==bone for d in ch.dofs)
            for j in range(nd):
                axis=ch.dofs[k+j][2];x,y,z=map(float,axis)
                K=self.array([[0,-z,y],[z,0,-x],[-y,x,0]])
                A=self.rotation(axis,q[k+j])
                dA=(iv.cos(q[k+j])*K+iv.sin(q[k+j])*(K*K))*dq[k+j]
                R,dR=R*A,dR*A+R*dA
            k+=nd;W,dW=W*R,dW*R+W*dR
        points,derivatives=[],[]
        angles=np.linspace(-math.acos(.15),math.acos(.15),9)
        for u in (.55,.7,.85,1.):
            w,zp,zm=map(s,ch._sect_at(2,min(u,.95)))
            center=W[:,1]*s(ch.L[2])*s(u)+W[:,2]*(zp-zm)/2
            dcenter=dW[:,1]*s(ch.L[2])*s(u)+dW[:,2]*(zp-zm)/2
            for sn,cs in zip(np.sin(angles),np.cos(angles)):
                points.append(center+s(sn)*w*W[:,0]+s(cs)*(zp+zm)/2*s(ch.palm_sign[2])*W[:,2])
                derivatives.append(dcenter+s(sn)*w*dW[:,0]+s(cs)*(zp+zm)/2*s(ch.palm_sign[2])*dW[:,2])
        p0,d0=points[0],derivatives[0]
        weights=[s(1)]+[iv.exp(-(p[2]-p0[2])/s(.0015)) for p in points[1:]]
        dw=[s(0)]+[-w*(d[2]-d0[2])/s(.0015) for w,d in zip(weights[1:],derivatives[1:])]
        total,dt=sum(weights),sum(dw)
        zero=iv.matrix([0,0,0])
        N=sum((w*(p-p0) for w,p in zip(weights[1:],points[1:])),zero)
        dN=sum((v*(p-p0)+w*(d-d0) for v,w,p,d in
                zip(dw[1:],weights[1:],points[1:],derivatives[1:])),zero)
        return H+p0+N/total,dH+d0+(dN-(N/total)*dt)/total

    def centered_thumb_pad(self, box):
        """Intersect natural extension with a centered analytic mean enclosure.

        Strip wrist translation BEFORE the softmin arithmetic. It is exactly
        additive in the represented real model, not a relaxed numerical shift.
        """
        zero, iv, s = self.s(0), self.iv, self.s
        local = [zero]*3+box[3:]
        center = [s((float(x.a)+float(x.b))/2) for x in local]
        domain = [iv.mpf([min(x.a,c.a), max(x.b,c.b)])
                  for x,c in zip(local,center)]
        tangent = [x-c for x,c in zip(local,center)]
        _, derivative = self.pad_derivative(domain,tangent)
        zeros=[zero]*len(local)
        origin = self.pad_derivative(center,zeros)[0]
        natural = self.pad_derivative(local,zeros)[0]
        out = []
        for j in range(3):
            mean = origin[j]+derivative[j]
            lo,hi = max(natural[j].a,mean.a),min(natural[j].b,mean.b)
            if lo > hi:
                raise ArithmeticError('disjoint native thumb enclosures')
            out.append(box[j]+iv.mpf([lo,hi]))
        return iv.matrix(out)

    def thumb_support_hull(self, box):
        """Hull of positive-weight pad points with analytic centered enclosures.

        Differentiate the frozen Rodrigues formula itself (no unit-axis shortcut).
        Mean-value slopes are enclosed along the full angular box and intersected
        with direct point extensions. This avoids softmin dependency entirely.
        """
        iv,s=self.iv,self.s;ch=self.rig.chains[0]
        center=[s((float(v.a)+float(v.b))/2) for v in box]
        domain=[iv.mpf([min(x.a,c.a),max(x.b,c.b)]) for x,c in zip(box,center)]
        tangent=[x-c for x,c in zip(box,center)]
        def samples(coords,velocity=None):
            W=self.array(self.bases[0][0]);H=self.array(self.bases[0][1])
            dW=iv.matrix(3,3);dH=iv.matrix([0,0,0]);k=0
            for i,bone in enumerate(ch.bones):
                off=self.array(ch.off[i]);H=H+W*off;dH=dH+dW*off
                R=self.array(ch.rel[i]);dR=iv.matrix(3,3)
                nd=sum(d[0]==bone for d in ch.dofs)
                for j in range(nd):
                    axis=ch.dofs[k+j][2];q=coords[3+k+j]
                    M=self.rotation(axis,q)
                    x,y,z=map(float,axis);K=self.array([[0,-z,y],[z,0,-x],[-y,x,0]])
                    dM=(iv.cos(q)*K+iv.sin(q)*(K*K))*(velocity[3+k+j] if velocity else s(0))
                    dR=dR*M+R*dM;R=R*M
                k+=nd;dW=dW*R+W*dR;W=W*R
            points=[];angles=np.linspace(-math.acos(.15),math.acos(.15),9)
            for u in (.55,.7,.85,1.):
                w,zp,zm=map(s,ch._sect_at(2,min(u,.95)))
                for sn,cs in zip(np.sin(angles),np.cos(angles)):
                    local=iv.matrix([s(sn)*w,s(ch.L[2])*s(u),(zp-zm)/2+s(cs)*(zp+zm)/2*s(ch.palm_sign[2])])
                    points.append((H+W*local,dH+dW*local))
            return points
        direct=samples(domain,tangent);origin=samples(center)
        ranges=[]
        for (p,dp),(p0,_) in zip(direct,origin):
            ranges.append([iv.mpf([max(p[j].a,(p0[j]+dp[j]).a),
                                  min(p[j].b,(p0[j]+dp[j]).b)]) for j in range(3)])
        return iv.matrix([box[j]+iv.mpf([min(p[j].a for p in ranges),max(p[j].b for p in ranges)]) for j in range(3)])

    def classify(self, reference, duration, pitch, hitpad, minimum_depth,
                 contact_tolerance, limits, *, end_rest=True,
                 max_cells=8191, max_depth=36):
        """Exclude all thumb+translated-wrist held endpoints from a REST entry.

        Each coordinate displacement tube is necessary. Wrist also obeys the
        Euclidean root speed/acceleration bounds; their omitted correlations only
        enlarge this box. Initial full velocity is zero. With end_rest=True all
        endpoint velocities are zero; with False no terminal velocity is assumed.
        All other-digit endpoint coordinates are fixed for evaluation ONLY: thumb
        FK is independent of them, so the result imposes no other-digit dynamics.
        """
        n=3+len(self.rig.lo)
        ref=np.asarray(reference,float)
        ll,uu,vv,aa=[np.asarray(getattr(limits,k),float) for k in
                      ('lower','upper','speed','acceleration')]
        if (any(a.shape!=(n,) or not np.isfinite(a).all() for a in (ref,ll,uu,vv,aa))
                or np.any(ll>uu) or np.any(ref<ll) or np.any(ref>uu)
                or np.any(vv<=0) or np.any(aa<=0)
                or not math.isfinite(duration) or duration<=0
                or type(end_rest) is not bool
                or type(max_cells) is not int or max_cells<1
                or type(max_depth) is not int or not 0<=max_depth<=64
                or pitch not in self.keyboard or len(hitpad)!=2
                or not all(math.isfinite(x) for x in hitpad) or hitpad[0]>hitpad[1]
                or not math.isfinite(minimum_depth) or not 0<=minimum_depth<=1
                or not math.isfinite(contact_tolerance) or contact_tolerance<0
                or not math.isfinite(limits.root_speed) or limits.root_speed<=0
                or not math.isfinite(limits.root_acceleration) or limits.root_acceleration<=0):
            raise ValueError('finite in-limit thumb reference, policy, rates and budgets required')
        s,iv=self.s,self.iv
        ids=list(range(3))+list(range(3+self.rig.sl[0],3+self.rig.sl[1]))
        box=[s(x) for x in ref]
        radii={}
        for j in ids:
            V=min(vv[j],limits.root_speed) if j<3 else vv[j]
            A=min(aa[j],limits.root_acceleration) if j<3 else aa[j]
            r=self.displacement(float(V),float(A),duration,end_rest)
            radii[str(j)]=self.exact([r])[0]
            box[j]=iv.mpf([max(s(ll[j]).a,(s(ref[j])-r).a),
                           min(s(uu[j]).b,(s(ref[j])+r).b)])
        # Use translation equivariance to avoid branching in x/y/z. For each
        # angular cell, a necessary pad box includes the ENTIRE wrist tube.
        angular=ids[3:]
        initial=self.exact(box)
        stack,leaves,splits,evaluated=[(box,0,'')],[],[],0
        while stack:
            cell,depth,route=stack.pop()
            leaf=dict(route=route,depth=depth)
            if evaluated>=max_cells:
                leaves.append(dict(**leaf,status='unresolved',reason='cell_budget'))
                continue
            evaluated+=1
            hull=self.thumb_support_hull(cell)
            margins,occlusions=self.margins(hull,pitch,hitpad,minimum_depth,contact_tolerance)
            if not any(val.b<0 for val in margins.values()):
                pad=self.centered_thumb_pad(cell)
                pad=self.iv.matrix([self.iv.mpf([max(hull[j].a,pad[j].a),min(hull[j].b,pad[j].b)]) for j in range(3)])
                margins,occlusions=self.margins(pad,pitch,hitpad,minimum_depth,contact_tolerance)
            failing=[name for name,val in margins.items() if val.b<0]
            if failing or any(inside for _,inside in occlusions):
                reason=failing[0] if failing else 'black_occlusion'
                bound=self.exact([margins[reason]])[0] if failing else None
                leaves.append(dict(**leaf,status='excluded',reason=reason,margin_exact=bound))
            elif depth>=max_depth:
                leaves.append(dict(**leaf,status='unresolved',reason='depth_budget'))
            else:
                choices=[]
                for j in angular:
                    mid=(cell[j].a+cell[j].b)/2
                    cut=mid.a
                    if cell[j].a<cut<cell[j].b:
                        choices.append((j,cut))
                if not choices:
                    leaves.append(dict(**leaf,status='unresolved',reason='precision_limit'))
                    continue
                j,cut=max(choices,key=lambda v:cell[v[0]].delta.b)
                left,right=cell.copy(),cell.copy()
                left[j],right[j]=iv.mpf([cell[j].a,cut]),iv.mpf([cut,cell[j].b])
                splits.append(dict(route=route,coordinate=j,cut_exact=list(cut._mpi_[0])))
                stack.extend([(right,depth+1,route+'R'),(left,depth+1,route+'L')])
        return dict(schema='thumb-stroke-endpoint-reach/v1',
            status='certified_infeasible' if all(x['status']=='excluded' for x in leaves) else 'unresolved',
            duration=duration,initial_velocity_zero_assumed=True,
            terminal_velocity_zero_assumed=end_rest,reference=ref.tolist(),
            pitch=pitch,hitpad=list(hitpad),minimum_depth=minimum_depth,
            contact_tolerance=contact_tolerance,initial_box_exact=initial,
            displacement_radii_exact=radii,evaluated_cells=evaluated,
            excluded_leaves=sum(x['status']=='excluded' for x in leaves),
            unresolved_leaves=sum(x['status']=='unresolved' for x in leaves),
            leaves=leaves,splits=splits,free_endpoint_coordinates=ids,
            other_digits_irrelevant_to_thumb_pad=True,rotation_assumed_fixed=True,
            wrist_correlations_omitted=True,performance_accepted=False,
            native_roundoff_certified=False,contact_trajectory_certified=False)
