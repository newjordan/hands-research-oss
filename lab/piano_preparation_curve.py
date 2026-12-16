"""Lab-only C2 native ring detour with in-path triangle/key guards.

Exact saved joint/root endpoints, unchanged source/skin/keyboard. The polynomial is evaluated
in source time; optimizer status never admits a path. Independent complete-skin
samples and visual/source-join gates remain necessary; no CCD claim.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np
from numpy.polynomial import Polynomial as P
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation, triangle_box_margin
from blockout.rig.skin_contact import pose_vector, continuous_elbow
from blockout.rig.pose_io import require_current_hand_model, animation_hand_scale
from lab.piano_phase_skin_refit import export_hand
from lab.piano_random_probe import piano
from lab.short_hand_continuous_skin_repair import surface_geometry

PHASE = P([0.,0.,0.,10.,-15.,6.])
BUMP = 64*P([0.,1.])**3*P([1.,-1.])**3
BASIS = [BUMP*P([-1.,2.])**j for j in range(3)]


def joint_polynomials(q0, q1, controls, indices):
    """Explicit polynomials make derivative extrema reproducible, not sampled."""
    result = [P([a])+PHASE*(b-a) for a,b in zip(q0,q1)]
    for column,index in enumerate(indices):
        for row,basis in enumerate(BASIS):
            result[index] = result[index]+basis*controls[row,column]
    return result


def extrema(poly):
    roots = poly.deriv().roots()
    sites = [0.,1.]+[float(r.real) for r in roots if abs(r.imag)<1e-8 and 0.<r.real<1.]
    values = poly(sites)
    return float(np.min(values)),float(np.max(values))


class Curve:
    def __init__(self, source, first, second):
        self.source,self.first,self.second = source,first,second
        require_current_hand_model(source)
        self.rig=piano._rig('R')
        for side in first['hands']:
            if abs(piano._rig(side).sk.scale-animation_hand_scale(source))>1e-12:
                raise ValueError('Lab rig scale differs from tagged source')
        self.a,self.b=first['hands']['R'],second['hands']['R']
        self.q0=pose_vector(self.rig,self.a)[6:]
        self.q1=pose_vector(self.rig,self.b)[6:]
        self.indices=np.arange(self.rig.sl[3],self.rig.sl[4])
        self.r0=np.asarray(self.a['root']['rot'])
        relative=np.asarray(self.b['root']['rot'])@np.linalg.inv(self.r0)
        if np.max(abs(relative.T@relative-np.eye(3)))>1e-10:
            raise ValueError('Endpoints do not share one calibration metric')
        self.rv=Rotation.from_matrix(relative).as_rotvec()
        self.duration=second['t']-first['t']
        if not np.isfinite(self.duration) or self.duration<=0:
            raise ValueError('Finite positive source-time duration required')

    def coordinates(self,u,c):
        s=PHASE(u)
        q=(1-s)*self.q0+s*self.q1
        q[self.indices]+=np.array([b(u) for b in BASIS])@np.asarray(c).reshape(3,4)
        pos=(1-s)*np.asarray(self.a['wrist'])+s*np.asarray(self.b['wrist'])
        rotation=Rotation.from_rotvec(s*self.rv).as_matrix()@self.r0
        return q,pos,rotation

    def frame(self,u,c):
        # Nonselected hand/body follows the inherited native interpolation, not a
        # claimed two-hand repair. Selected root+thumb have no detour controls.
        from blockout.rig.motion import interpolate_complete_frame
        rigs={s:piano._rig(s) for s in self.first['hands']}
        frame=interpolate_complete_frame(self.first,self.second,float(PHASE(u)),rigs)
        frame['t']=float(self.first['t']+u*self.duration)
        q,pos,rot=self.coordinates(u,c)
        reference=copy.deepcopy(self.a if u<1. else self.b)
        reference['elbow']=self.elbow_reference(u).tolist()
        hand=export_hand(self.rig,reference,np.r_[pos,np.zeros(3),q],rot,frame['body']['shoulders']['R'])
        frame['hands']['R']=hand;frame['body']['elbows']['R']=hand['elbow']
        return frame

    def elbow_reference(self,u):
        s=PHASE(u)
        return (1-s)*np.asarray(self.a['elbow'])+s*np.asarray(self.b['elbow'])

    def analytic(self,c):
        polys=joint_polynomials(self.q0,self.q1,np.asarray(c).reshape(3,4),self.indices)
        result={}
        for order,label in ((1,'speed'),(2,'acceleration'),(3,'jerk')):
            result[label]=max(max(abs(x) for x in extrema(p.deriv(order)))/self.duration**order for p in polys)
        bounds=np.array([extrema(p) for p in polys])
        result['max_bound_excess_rad']=float(max(0.,np.max(self.rig.lo-bounds[:,0]),np.max(bounds[:,1]-self.rig.hi)))
        result['joint_extrema_rad']=bounds.tolist()
        result['root_peak_speed_m_s']=float(1.875*np.linalg.norm(np.asarray(self.b['wrist'])-self.a['wrist'])/self.duration)
        result['root_peak_angular_speed_rad_s']=float(1.875*np.linalg.norm(self.rv)/self.duration)
        result['minimum_duration_for_12_rad_s']=result['speed']*self.duration/12.
        return result


def optimize(curve,sites,nfev):
    skin=Skin('R',scale=curve.source['hand_scale'])
    surface,distal=surface_geometry(skin)
    op1,_=catmull_clark(len(skin.vertices),skin.faces,1,limit=True)
    ringids,ringtris=distal[4]
    from scipy.sparse import vstack
    op=vstack([op1,surface[0][ringids]]).tocsr()
    weights=np.asarray(op@skin.weights)
    local=np.asarray(op@skin.weighted_local.reshape(len(skin.vertices),-1)).reshape(op.shape[0],len(skin.names),3)
    offset=op1.shape[0]
    scene=scene_from_animation(curve.source,dict(curve.first,keys={'69':.85}))
    boxes=scene.candidates(op@skin.from_frame(curve.a),padding=.06)
    guard=[i for i in boxes if scene.specs[i].pitch in (73,74,75,76,77,78)]
    # All collocation sites retain triangle constraints, even when the broad
    # phase says no vertices lie in a key footprint.
    def residual(c):
        terms=[]
        for u in sites:
            q,pos,rot=curve.coordinates(u,c)
            s=PHASE(u)
            shoulder=(1-s)*np.asarray(curve.first['body']['shoulders']['R'])+s*np.asarray(curve.second['body']['shoulders']['R'])
            elbow=continuous_elbow(shoulder,pos,curve.elbow_reference(u))
            m=skin.transforms(rot,pos,curve.rig.angles(np.r_[pos,np.zeros(3),q]),elbow)
            vertices=np.einsum('bij,nbj->ni',m[:,:3,:3],local)+weights@m[:,:3,3]
            ds=scene.distances(vertices,boxes).min(1)
            terms.append(np.maximum(.00002-ds,0.)*1000*4)
            triangles=vertices[offset:][ringtris]
            for box in guard:
                tri=(triangles-scene.origins[box])@scene.rotations[box]
                margin=triangle_box_margin(tri,scene.lower[box],scene.upper[box])
                terms.append(np.maximum(.0001-margin,0.)*1000*20)
            terms.append(np.maximum(curve.rig.lo-q,0.)*10000.)
            terms.append(np.maximum(q-curve.rig.hi,0.)*10000.)
        # Polynomial speed at a finer inexpensive grid. Analytic extrema are
        # measured independently after fitting, not assumed from these sites.
        polys=joint_polynomials(curve.q0,curve.q1,np.asarray(c).reshape(3,4),curve.indices)
        speed=np.array([p.deriv()(np.linspace(0,1,65))/curve.duration for p in polys])
        terms.append(np.maximum(abs(speed)-12.,0.).ravel()*2.)
        for index in curve.indices:
            low,high=extrema(polys[index])
            terms.append(np.array([max(0.,curve.rig.lo[index]+1e-8-low),max(0.,high-curve.rig.hi[index]+1e-8)])*10000.)
        if curve.prepare_pip_max_deg is not None:
            _,high=extrema(polys[14])
            terms.append(np.array([max(0.,high-np.deg2rad(curve.prepare_pip_max_deg))])*10000.)
        for index in curve.indices:
            low,high=extrema(polys[index].deriv())
            terms.append(np.array([max(0.,max(abs(low),abs(high))/curve.duration-11.95)])*200.)
        terms.append(np.asarray(c)*.04)
        return np.concatenate(terms)
    fit=least_squares(residual,np.zeros(12) if curve.seed is None else curve.seed.ravel(),bounds=(-.8,.8),max_nfev=nfev,
                      diff_step=1e-4,ftol=1e-7,xtol=1e-7,gtol=1e-7,verbose=1)
    return fit


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--first',type=Path,required=True)
    p.add_argument('--second',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--first-index',type=int,default=0)
    p.add_argument('--second-index',type=int,default=18)
    p.add_argument('--sites',type=int,default=15)
    p.add_argument('--max-nfev',type=int,default=120)
    p.add_argument('--seed-controls',type=Path)
    p.add_argument('--prepare-pip-max-deg',type=float)
    a=p.parse_args()
    if a.sites<3 or a.max_nfev<1: p.error('Positive budget, at least 3 sites required')
    a.out.mkdir(parents=True,exist_ok=False)
    paths={'source':a.source,'first':a.first,'second':a.second,'solver':Path(__file__)}
    blobs={k:path.read_bytes() for k,path in paths.items()}
    src,first,second=[json.loads(blobs[n]) for n in ('source','first','second')]
    for endpoint in (first,second):
        for key in ('key_action_ledger','scheduled_note_events','fingering','hand_model_id','hand_scale','keyboard','start','fps','speed'):
            if endpoint.get(key)!=src.get(key):raise ValueError('Endpoint differs: '+key)
    curve=Curve(src,first['frames'][a.first_index],second['frames'][a.second_index])
    curve.seed=None if a.seed_controls is None else np.asarray(json.loads(a.seed_controls.read_text())['controls'],float)
    curve.prepare_pip_max_deg=a.prepare_pip_max_deg
    fit=optimize(curve,np.linspace(0,1,a.sites)[1:-1],a.max_nfev)
    controls=fit.x.reshape(3,4)
    report=dict(status='reported',input_paths={k:str(v) for k,v in paths.items()},
        input_sha256={k:hashlib.sha256(b).hexdigest() for k,b in blobs.items()},
        cli={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},
        controls=controls.tolist(),interval_s=curve.duration,
        optimizer=dict(success=bool(fit.success),nfev=fit.nfev,cost=float(fit.cost)),
        analytic=curve.analytic(controls),direct_analytic=curve.analytic(np.zeros((3,4))),
        continuous_clearance_proven=False,source_joins_validated=False,naturalness_accepted=False,promoted=False)
    for key,path in paths.items():
        if path.read_bytes()!=blobs[key]:raise ValueError('Pinned source changed: '+key)
    (a.out/'solver.py').write_bytes(blobs['solver'])
    # Save endpoints and controls so auditing never depends on an optimizer's
    # exported skin/key commands, nor on a later endpoint file mutation.
    (a.out/'curve.json').write_text(json.dumps(dict(source=src,first=curve.first,second=curve.second,controls=controls.tolist())))
    report['curve_sha256']=hashlib.sha256((a.out/'curve.json').read_bytes()).hexdigest()
    (a.out/'RESULT.json').write_text(json.dumps(report,indent=2))
    print('PREPARATION_CURVE_REPORTED',json.dumps(report),flush=True)


if __name__=='__main__':main()
