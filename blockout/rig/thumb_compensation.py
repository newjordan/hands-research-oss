"""Vectorized native thumb pad jets for opt-in coupled wrist compensation.

Same 36 positive softmin samples and frozen Chain constants as native effector.
No geometry changes, acceptance grades or finite-difference derivatives.
"""
import math
import numpy as np


def thumb_pad_jets(rig, rotation, q, v, a):
    q,v,a=map(lambda x:np.asarray(x,dtype=float),(q,v,a))
    if q.ndim!=2 or q.shape[1]!=4 or v.shape!=q.shape or a.shape!=q.shape:
        raise ValueError('matching [sites,4] finite thumb jets required')
    if not all(np.isfinite(x).all() for x in (q,v,a)):
        raise ValueError('finite thumb jets required')
    ch=rig.chains[0];N=len(q)
    R0,H0=rig.bases(rotation,np.zeros(3))[0]
    W=np.broadcast_to(R0,(N,3,3)).copy();dW=np.zeros_like(W);ddW=np.zeros_like(W)
    H=np.broadcast_to(H0,(N,3)).copy();dH=np.zeros_like(H);ddH=np.zeros_like(H)
    k=0
    for i,bone in enumerate(ch.bones):
        off=ch.off[i];H+=W@off;dH+=dW@off;ddH+=ddW@off
        R=np.broadcast_to(ch.rel[i],(N,3,3)).copy();dR=np.zeros_like(R);ddR=np.zeros_like(R)
        nd=sum(d[0]==bone for d in ch.dofs)
        for j in range(nd):
            x,y,z=ch.dofs[k+j][2];K=np.array([[0,-z,y],[z,0,-x],[-y,x,0.]])
            KK=K@K;theta=q[:,k+j,None,None];sn,cs=np.sin(theta),np.cos(theta)
            M=np.eye(3)+sn*K+(1-cs)*KK;M1=cs*K+sn*KK;M2=-sn*K+cs*KK
            dM=M1*v[:,k+j,None,None]
            ddM=M1*a[:,k+j,None,None]+M2*v[:,k+j,None,None]**2
            R,dR,ddR=R@M,dR@M+R@dM,ddR@M+2*dR@dM+R@ddM
        k+=nd
        W,dW,ddW=W@R,dW@R+W@dR,ddW@R+2*dW@dR+W@ddR
    local=[];angles=np.linspace(-math.acos(.15),math.acos(.15),9)
    for u in (.55,.7,.85,1.):
        w,zp,zm=ch._sect_at(2,min(u,.95))
        for sn,cs in zip(np.sin(angles),np.cos(angles)):
            local.append([sn*w,ch.L[2]*u,(zp-zm)/2+cs*(zp+zm)/2*ch.palm_sign[2]])
    local=np.asarray(local)
    P=H[:,None,:]+np.einsum('nij,sj->nsi',W,local)
    V=dH[:,None,:]+np.einsum('nij,sj->nsi',dW,local)
    A=ddH[:,None,:]+np.einsum('nij,sj->nsi',ddW,local)
    origin=P[:,:1,:];ov=V[:,:1,:];oa=A[:,:1,:]
    P,V,A=P-origin,V-ov,A-oa
    weights=np.exp(-(P[:,:,2]-np.min(P[:,:,2],axis=1,keepdims=True))/.0015)
    l1=-V[:,:,2]/.0015;l2=-A[:,:,2]/.0015
    wd=weights*l1;wdd=weights*(l1*l1+l2)
    S=weights.sum(axis=1)[:,None];Sd=wd.sum(axis=1)[:,None];Sdd=wdd.sum(axis=1)[:,None]
    mean=np.einsum('ns,nsi->ni',weights,P)/S
    rate=(np.einsum('ns,nsi->ni',weights,V)+np.einsum('ns,nsi->ni',wd,P)-Sd*mean)/S
    acc=(np.einsum('ns,nsi->ni',weights,A)+2*np.einsum('ns,nsi->ni',wd,V)+np.einsum('ns,nsi->ni',wdd,P)-2*Sd*rate-Sdd*mean)/S
    return mean+origin[:,0,:],rate+ov[:,0,:],acc+oa[:,0,:]
