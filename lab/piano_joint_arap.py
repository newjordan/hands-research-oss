"""Local/global rest-metric ARAP probe with exact distal-control elimination.

Lab-only control mesh deformation, never a pose/asset/collision-policy change.
Positive uniform edge weights; smoothed valid skin initializes the iteration.
ARAP is not a volume constraint, so section and fold checks remain independent.
"""
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu


class LocalARAP:
    def __init__(self,reference,faces,free):
        self.reference=np.asarray(reference,float)
        self.free=np.asarray(sorted(set(map(int,free))),int)
        n=len(reference)
        if self.free.size==0 or self.free.min()<0 or self.free.max()>=n:raise ValueError('Nonempty valid free controls required')
        edges=set()
        for f in faces:
            for a,b in zip(f,np.roll(f,-1)):edges.add(tuple(sorted((int(a),int(b)))))
        # Only edges incident to permitted controls can affect the solution.
        self.edges=np.array(sorted(e for e in edges if e[0] in set(self.free) or e[1] in set(self.free)))
        self.a,self.b=self.edges.T;self.rest=self.reference[self.a]-self.reference[self.b]
        if np.any(np.linalg.norm(self.rest,axis=1)<1e-10):raise ValueError('Zero-length rest edge')
        incidence=coo_matrix((np.r_[np.ones(len(self.a)),-np.ones(len(self.a))],
            (np.r_[np.arange(len(self.a)),np.arange(len(self.a))],np.r_[self.a,self.b])),shape=(len(self.a),n)).tocsr()
        self.B=incidence;self.L=(incidence.T@incidence).tocsc();self.n=n
        self.fixed=np.setdiff1d(np.arange(n),self.free)

    def solve(self,initial,iterations=40,anchor=.05):
        if type(iterations)is not int or iterations<1 or not np.isfinite(anchor) or anchor<0:raise ValueError('Valid iterations/anchor required')
        initial=np.asarray(initial,float);x=initial.copy()
        if x.shape!=self.reference.shape or not np.isfinite(x).all():raise ValueError('Finite full initial mesh required')
        lu=splu(self.L[self.free][:,self.free]+diags(np.full(len(self.free),anchor)))
        fixed_term=self.L[self.free][:,self.fixed]@initial[self.fixed]
        history=[]
        for k in range(iterations):
            deformed=x[self.a]-x[self.b];outer=np.einsum('ni,nj->nij',deformed,self.rest)
            covariance=np.zeros((self.n,3,3));np.add.at(covariance,self.a,outer);np.add.at(covariance,self.b,outer)
            u,_,vt=np.linalg.svd(covariance);rotation=u@vt
            negative=np.linalg.det(rotation)<0;u[negative,:,-1]*=-1;rotation=u@vt
            targets=np.einsum('nij,nj->ni',.5*(rotation[self.a]+rotation[self.b]),self.rest)
            rhs=self.B.T@targets
            x[self.free]=lu.solve(rhs[self.free]-fixed_term+anchor*initial[self.free])
            if not np.array_equal(x[self.fixed],initial[self.fixed]):raise ValueError('Fixed controls moved')
            stretch=np.linalg.norm(x[self.a]-x[self.b],axis=1)/np.linalg.norm(self.rest,axis=1)
            history.append(dict(iteration=k,edge_ratio_min=float(stretch.min()),edge_ratio_max=float(stretch.max()),
                energy=float(np.square((x[self.a]-x[self.b])-targets).sum())))
        return x,history
