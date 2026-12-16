"""Opt-in non-thumb pad box mean enclosure for conditional reach classifiers.

The centered segment goes from a frozen represented center c to every x in Q.
Its direction x-c is interval-enclosed together with all points c+t(x-c),t in[0,1].
Thus pad(Q) is contained in pad(c)+Dpad(Q)*(Q-c), evaluated directionally without
assuming independent scalar derivative products are correlated. Intersect with
the existing natural extension, never replace failed checks by samples.

Exact-real frozen native model only; no hardware-roundoff or acoustic claim.
"""
import math

from .interval_arrival import ArrivalIntervals


class CenteredPadArrivalIntervals(ArrivalIntervals):
    def pad_directional(self, box, tangent, finger):
        """Enclose native elliptical pad and d pad/dt along any contained segment.

        tangent encloses dq/dt, not velocity per physical second. Thumb uses a
        different anatomical hemisphere formula and is deliberately unsupported.
        A support pole (squared norm contains zero) returns None for fallback.
        """
        if type(finger) is not int or not 1 <= finger < 5:
            raise ValueError('non-thumb native digit 1..4 required')
        n=3+len(self.rig.lo)
        if len(box)!=n or len(tangent)!=n:
            raise ValueError('complete pose and direction intervals required')
        if any(not(math.isfinite(float(v.a)) and math.isfinite(float(v.b))) for v in list(box)+list(tangent)):
            raise ValueError('finite interval coordinates and directions required')
        iv,s=self.iv,self.s;ch=self.rig.chains[finger]
        W=self.array(self.bases[finger][0]);H=self.array(self.bases[finger][1])+iv.matrix(box[:3])
        dW=iv.matrix(3,3);dH=iv.matrix(tangent[:3])
        start,end=3+self.rig.sl[finger],3+self.rig.sl[finger+1]
        q,dq=box[start:end],tangent[start:end];k=0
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
        P,D=[],[]
        for u in(.55,.7,.85,1.):
            w,zp,zm=map(s,ch._sect_at(2,min(u,.95)));height=(zp+zm)/2
            centre=H+W[:,1]*s(ch.L[2])*s(u)+W[:,2]*(zp-zm)/2
            dcentre=dH+dW[:,1]*s(ch.L[2])*s(u)+dW[:,2]*(zp-zm)/2
            bx,bz=W[2,0],W[2,2];dbx,dbz=dW[2,0],dW[2,2]
            norm=iv.sqrt((w*bx)**2+(height*bz)**2)
            if norm.a<=0:return None
            den=norm+s(1e-12)
            dden=(w*w*bx*dbx+height*height*bz*dbz)/norm
            cx,cz=w*w*bx/den,height*height*bz/den
            dcx=w*w*(dbx/den-bx*dden/(den*den))
            dcz=height*height*(dbz/den-bz*dden/(den*den))
            P.append(centre-W[:,0]*cx-W[:,2]*cz)
            D.append(dcentre-dW[:,0]*cx-W[:,0]*dcx-dW[:,2]*cz-W[:,2]*dcz)
        # Shift and centering reference are arbitrary CONSTANTS selected for this
        # enclosure, not functions to differentiate. Normalization cancels them.
        shift=min(p[2].a for p in P)
        weights=[iv.exp(-(p[2]-shift)/s(.0015)) for p in P]
        dw=[-w*d[2]/s(.0015) for w,d in zip(weights,D)]
        total,dt=sum(weights),sum(dw)
        ref=iv.matrix([s((float(P[0][j].a)+float(P[0][j].b))/2) for j in range(3)])
        zero=iv.matrix([0,0,0])
        N=sum((w*(p-ref) for w,p in zip(weights,P)),zero)
        dN=sum((v*(p-ref)+w*d for v,w,p,d in zip(dw,weights,P,D)),zero)
        return ref+N/total,(dN-(N/total)*dt)/total

    def pad(self,coordinate_box,finger):
        natural=super().pad(coordinate_box,finger)
        if finger==0:return natural
        s,iv=self.s,self.iv
        # A binary64 center is itself an exact-real constant. Any rounding that
        # places it just outside Q is handled by expanding the derivative domain
        # to hull(Q,c); direction remains the full outward Q-c. No clipping.
        center=[s((float(x.a)+float(x.b))/2) for x in coordinate_box]
        domain=[iv.mpf([min(x.a,c.a),max(x.b,c.b)])for x,c in zip(coordinate_box,center)]
        tangent=[x-c for x,c in zip(coordinate_box,center)]
        directional=self.pad_directional(domain,tangent,finger)
        if directional is None:return natural
        origin=super().pad(center,finger)
        mean=origin+directional[1]
        out=[]
        for a,b in zip(natural,mean):
            lo,hi=max(a.a,b.a),min(a.b,b.b)
            if lo>hi:raise ArithmeticError('disjoint natural and centered pad enclosures')
            out.append(iv.mpf([lo,hi]))
        return iv.matrix(out)
