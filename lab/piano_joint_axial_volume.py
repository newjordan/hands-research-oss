"""Rest-referenced local volume compensation for the lab axial reblend.

Analytic curved-centerline Jacobian, not inflation about a shifted LBS surface.
Exact protected controls remain immutable. This is an engineering probe, not an
anatomical model or continuous/contact certificate.
"""
import numpy as np
from lab.piano_joint_axial_reblend import axial_reblend


def compensated_reblend(skin,hand,protected,width=.012,center=-.003,gain=1.):
    if not np.isfinite(gain) or not 0<=gain<=1.5:raise ValueError('Bounded compensation required')
    original=skin.from_frame(hand)
    result=original.copy()
    for digit in (3,4):
        result=axial_reblend(skin,hand,result,digit,protected,width=width,center=center)
    matrices=skin.transforms(hand['root']['rot'],hand['root']['pos'],hand['angles'],hand['elbow'])
    for digit in (3,4):
        i1,i2=(skin.bone_index[f'finger{digit}-{k}'] for k in (1,2))
        # Build the neutral point on the centerline in common asset coordinates.
        s=skin.local[:,i2,1]*skin.sk.scale
        bind=skin.bind[i2];world=bind[:3,3]+(s/skin.sk.scale)[:,None]*bind[:3,1]
        local1=(world-skin.bind[i1,:3,3])@skin.bind[i1,:3,:3]
        local2=(world-skin.bind[i2,:3,3])@skin.bind[i2,:3,:3]
        p1=local1@matrices[i1,:3,:3].T+matrices[i1,:3,3]
        p2=local2@matrices[i2,:3,:3].T+matrices[i2,:3,3]
        u=np.clip(.5+.5*(s-center)/width,0,1);w=u*u*(3-2*u);dw=3*u*(1-u)/width
        tangent=(1-w)[:,None]*(matrices[i1,:3,1]/skin.sk.scale)+w[:,None]*(matrices[i2,:3,1]/skin.sk.scale)+dw[:,None]*(p2-p1)
        stretch=np.linalg.norm(tangent,axis=1);tangent/=stretch[:,None]
        centerline=(1-w)[:,None]*p1+w[:,None]*p2
        radial=result-centerline;radial-=np.sum(radial*tangent,axis=1)[:,None]*tangent
        ownership=skin.weights[:,i1]+skin.weights[:,i2]
        # Same compact PIP region, smoothly zero outside the declared profile.
        selection=(ownership>.999)&(abs(s-center)<width)
        selection[np.asarray(protected,int)]=False
        factor=1+gain*(1/np.sqrt(np.maximum(stretch,.25))-1)
        result[selection]+=((factor-1)[:,None]*radial)[selection]
    if not np.array_equal(result[protected],original[protected]):raise ValueError('Distal support moved')
    return result
