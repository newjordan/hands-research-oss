"""Experimental bend-collar skin corrective; never enabled in production.

Explicit mesh deformation, NOT a collision-check exemption. Topology, bone pose,
hand dimensions, musical time, weights and distal contact patches remain intact.
A compact rest-space collar smooths compression folds. This may remove material
volume or soften a knuckle, so every proposed setting requires geometry + visual
review; a clear self-contact result is not anatomical acceptance.
"""
import numpy as np
from scipy.sparse import coo_matrix


class BendCollar:
    def __init__(self, skin, digit=3, radius=.009, protected_indices=None):
        if digit not in (2, 3, 4, 5) or not np.isfinite(radius) or radius<=0:
            raise ValueError('Non-thumb digit and finite positive collar radius required')
        self.skin=skin;self.digit=digit;self.radius=radius
        index=skin.bone_index[f'finger{digit}-2']
        y=skin.local[:,index,1]*skin.sk.scale
        ownership=skin.weights[:,[i for i,n in enumerate(skin.names) if n.startswith(f'finger{digit}-')]].sum(1)
        self.mask=np.where(np.abs(y)<radius,.5+.5*np.cos(np.pi*np.clip(y/radius,-1.,1.)),0.)*(ownership>.999)
        if protected_indices is not None:
            self.mask[np.asarray(protected_indices,dtype=int)]=0.
        edges=[]
        for face in skin.faces:
            for a,b in zip(face,np.roll(face,-1)):
                edges.extend(((a,b),(b,a)))
        edges=np.unique(edges,axis=0);degree=np.bincount(edges[:,0],minlength=len(skin.vertices))
        if np.any(degree==0):raise ValueError('Isolated skin vertex')
        self.adjacency=coo_matrix((1./degree[edges[:,0]],(edges[:,0],edges[:,1])),
            shape=(len(skin.vertices),len(skin.vertices))).tocsr()
        self.indices=np.flatnonzero(self.mask>0)

    def apply(self, vertices, angle_rad, iterations=12, strength=.5):
        if type(iterations) is not int or not 0<=iterations<=128 or not np.isfinite(strength) or not 0<=strength<=1:
            raise ValueError('Bounded smoothing iterations and strength required')
        base=np.asarray(vertices,float)
        if base.shape!=(len(self.skin.vertices),3) or not np.isfinite(base).all() or not np.isfinite(angle_rad):
            raise ValueError('Finite full base skin and bend angle required')
        # C2 activation: unchanged at and below 30 deg, full at 50 deg.
        u=np.clip((angle_rad-np.deg2rad(30.))/np.deg2rad(20.),0.,1.)
        activation=u**3*(10.-15.*u+6.*u*u)
        mask=(self.mask*activation*strength)[:,None]
        result=base.copy()
        for _ in range(iterations):result+=mask*(self.adjacency@result-result)
        if not np.array_equal(result[self.mask==0],base[self.mask==0]):
            raise ValueError('Corrective leaked outside its collar')
        return result


def corrected_skin(skin,hand,corrective=None,iterations=12,strength=.5):
    corrective=corrective or BendCollar(skin)
    angle=float(hand['angles'].get(f'finger{corrective.digit}-2',{}).get('flex',0.))
    return corrective.apply(skin.from_frame(hand),angle,iterations,strength)


def inflate_collar(skin,hand,vertices,collar,factor):
    """Lab radial volume-restoration probe, not volume preservation by fiat."""
    if not np.isfinite(factor) or not 1<=factor<=2:
        raise ValueError('Finite bounded radial inflation required')
    matrices=skin.transforms(hand['root']['rot'],hand['root']['pos'],hand['angles'],hand['elbow'])
    matrix=matrices[skin.bone_index[f'finger{collar.digit}-2']]
    local=(np.asarray(vertices)-matrix[:3,3])@matrix[:3,:3]
    radial=local.copy();radial[:,1]=0.
    displacement=(factor-1.)*collar.mask[:,None]*(radial@matrix[:3,:3].T)
    result=np.asarray(vertices)+displacement
    if not np.array_equal(result[collar.mask==0],np.asarray(vertices)[collar.mask==0]):
        raise ValueError('Inflation leaked outside collar')
    return result
