"""Lab rest-coordinate PIP blend reparameterization, without asset mutation.

An explicit correction to posed base skin, not changed global weights. Applies
only to unprotected middle/ring collar vertices; reference bind points preserved
at zero bend. Recomputes proximal/distal blend from rest axial coordinate.
"""
import numpy as np


def axial_reblend(skin, hand, base, digit, protected, width=.008, center=0., mix=1.):
    if digit not in (3,4) or not np.isfinite(width) or width<=0 or not 0<=mix<=1:
        raise ValueError('Bounded local reblend parameters required')
    proximal=skin.bone_index[f'finger{digit}-1'];distal=skin.bone_index[f'finger{digit}-2']
    ownership=skin.weights[:,proximal]+skin.weights[:,distal]
    rest=skin.local[:,distal]*skin.sk.scale
    allowed=(ownership>.999)&(abs(rest[:,1]-center)<2*width)
    allowed[np.asarray(protected,int)]=False
    t=np.clip(.5+.5*(rest[:,1]-center)/width,0.,1.)
    target=t*t*(3-2*t)
    # Soft compact blending to the unchanged distal boundary.
    envelope=np.clip(2-abs(rest[:,1]-center)/width,0.,1.)
    envelope=envelope**3*(10-15*envelope+6*envelope**2)*mix
    matrices=skin.transforms(hand['root']['rot'],hand['root']['pos'],hand['angles'],hand['elbow'])
    posed=[]
    for i in (proximal,distal):
        posed.append(skin.local[:,i]@matrices[i,:3,:3].T+matrices[i,:3,3])
    delta=target-skin.weights[:,distal]
    result=np.asarray(base).copy()
    result[allowed]+=envelope[allowed,None]*delta[allowed,None]*(posed[1]-posed[0])[allowed]
    return result
