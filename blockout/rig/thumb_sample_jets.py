"""Exact-real native thumb sample jets for one-sided Taylor pad bounds.

Positive softmin weights imply pad_z >= min(sample_z). No replacement of the
native contact surface: this is an outer bound only. Rotation axes stay frozen.
"""
import math
import numpy as np
from .interval_pad_acceleration import Jet2, mm, mv, add


def thumb_sample_jets(ci, coordinates, direction):
    s,iv=ci.s,ci.iv
    def C(x):return Jet2(s(x),s(0),s(0))
    def M(x):return [[C(t) for t in row] for row in np.asarray(x)]
    def rotation(axis,angle):
        x,y,z=map(float,axis);K=M([[0,-z,y],[z,0,-x],[-y,x,0]]);KK=mm(K,K)
        sn,cs=angle.sin(iv),angle.cos(iv)
        return [[C(int(i==j))+sn*K[i][j]+(1-cs)*KK[i][j] for j in range(3)] for i in range(3)]
    ch=ci.rig.chains[0];W=M(ci.bases[0][0]);H=[C(t) for t in ci.bases[0][1]]
    qs=[Jet2(x,v,s(0)) for x,v in zip(coordinates,direction)];H=add(H,qs[:3]);k=0
    for i,bone in enumerate(ch.bones):
        H=add(H,mv(W,[C(x) for x in ch.off[i]]));R=M(ch.rel[i])
        nd=sum(d[0]==bone for d in ch.dofs)
        for j in range(nd):R=mm(R,rotation(ch.dofs[k+j][2],qs[3+k+j]))
        k+=nd;W=mm(W,R)
    points=[]
    angles=np.linspace(-math.acos(.15),math.acos(.15),9)
    for u in (.55,.7,.85,1.):
        w,zp,zm=map(C,ch._sect_at(2,min(u,.95)))
        for sn,cs in zip(np.sin(angles),np.cos(angles)):
            p=[C(sn)*w,C(ch.L[2])*C(u),(zp-zm)/2+C(cs)*(zp+zm)/2*C(ch.palm_sign[2])]
            points.append(add(H,mv(W,p)))
    return points
