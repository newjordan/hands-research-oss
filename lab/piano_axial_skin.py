"""Lab-only Skin evaluator with explicit PIP weight deltas; source asset unchanged.

Distal L2 stencil controls are excluded algebraically. This is the exact same
linear deformation as piano_joint_axial_reblend's posed correction, so existing
contact solvers may evaluate it without black-box finite-difference overhead.
"""
import numpy as np
from blockout.skin import Skin
from lab.short_hand_continuous_skin_repair import surface_geometry


class AxialSkin(Skin):
    def __init__(self,side,scale=None,asset=None,width=.012,center=-.003):
        super().__init__(side,scale=scale,**({} if asset is None else {'asset':asset}))
        if side!='R':raise ValueError('Measured lab reblend currently only validated on R')
        (op,_),distal=surface_geometry(self)
        self.contact_indices=np.unique(np.concatenate([x[0] for x in distal.values()]))
        self.protected_indices=np.unique(op[self.contact_indices].indices)
        original=self.weights.copy()
        for digit in (3,4):
            i1=self.bone_index[f'finger{digit}-1'];i2=self.bone_index[f'finger{digit}-2']
            s=self.local[:,i2,1]*self.sk.scale
            mask=(self.weights[:,i1]+self.weights[:,i2]>.999)&(abs(s-center)<2*width)
            mask[self.protected_indices]=False
            u=np.clip(.5+.5*(s-center)/width,0,1);w=u*u*(3-2*u)
            envelope=np.clip(2-abs(s-center)/width,0,1)
            envelope=envelope**3*(10-15*envelope+6*envelope**2)
            delta=envelope*(w-self.weights[:,i2]);delta[~mask]=0.
            self.weights[:,i1]-=delta;self.weights[:,i2]+=delta
        if not np.array_equal(self.weights[self.protected_indices],original[self.protected_indices]):
            raise ValueError('Protected weights changed')
        if np.min(self.weights)<-1e-10 or not np.allclose(self.weights.sum(1),1.,atol=1e-12):
            raise ValueError('Invalid normalized lab weights')
        self.weighted_local=self.local*self.weights[:,:,None]
        self.lab_policy=dict(width_m=width,center_m=center,protected_controls=len(self.protected_indices),production=False)
