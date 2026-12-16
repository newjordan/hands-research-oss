"""Opt-in material-centroid jerk transport trial; never playing acceptance.

For equal-weight limit-surface vertices, mean squared material derivatives
split EXACTLY into centroid and centered-deformation energy. Rigid common
translation changes only the former; re-solved elbow changes forearm skin too.
Fit bounded C2 XY translation on the
original physical clock, preserving the first interval and exterior correction
value/velocity/acceleration. Anatomy and every joint/orientation remain fixed.
Finite geometry and source-exterior acceptance are separate, never implied.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from numpy.polynomial import Polynomial as P
from scipy.optimize import LinearConstraint, minimize
from blockout.rig.c2_path import power_coefficients, bezier_controls
from blockout.rig.skin_contact import continuous_elbow
from blockout.skin import Skin
from blockout.performer import UPPER_ARM, FOREARM
from lab.short_hand_thumb_quality import load_context, base_frame, thumb_offset, FIT, EVIDENCE
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_clearance_arch import actuate
from lab.short_hand_playing_audit import evaluate_vertices
from lab.native_joint_path_audit import summarize
from lab.native_joint_path_trial import publish, sha
OFFSET = [-3., -3., 1., 9.]


def locate(times, t):
    i = max(0, min(int(np.searchsorted(times, t, side='right')-1), len(times)-2))
    return i, float((t-times[i])/(times[i+1]-times[i]))


def matrices(times, grid):
    """Shared knot value/velocity/acceleration, dimensionless native time units."""
    times = np.asarray(times); h = np.diff(times)/np.diff(times).mean()
    n = len(times); free = np.arange(6, 3*n-3)  # knots 0/1 and exit exactly zero
    def coefficients(z):
        z = z.reshape(n, 3)
        return np.array([power_coefficients(*[z[i,0], z[i+1,0], z[i,1], z[i,2], z[i+1,1], z[i+1,2]], step)
                         for i, step in enumerate(h)])
    def controls(z):
        z = z.reshape(n, 3)
        return np.array([bezier_controls(z[i,0], z[i+1,0], z[i,1], z[i,2], z[i+1,1], z[i+1,2], step)
                         for i, step in enumerate(h)]).ravel()
    basis = np.eye(3*n)[free]
    C = np.array([coefficients(b) for b in basis])
    B = np.array([controls(b) for b in basis]).T
    M = np.array([[P(c[i])(u) for c in C] for i,u in (locate(times,t) for t in grid)])
    return C, B, M


def energy_split(vertices_mm, dt):
    result = {}
    for order, name in ((1,'speed'),(2,'acceleration'),(3,'jerk')):
        d = np.diff(vertices_mm, n=order, axis=0)/dt**order
        mean = d.mean(axis=1, keepdims=True)
        total = float(np.mean(d*d)); common = float(np.mean(mean*mean))
        centered = float(np.mean((d-mean)**2))
        result[name] = dict(rms=float(np.sqrt(total)), centroid_energy_fraction=common/total,
            centered_energy_fraction=centered/total, sum_identity_residual=abs(total-common-centered)/total,
            total_axis_energy=np.mean(d*d,axis=(0,1)).tolist(),
            centroid_axis_energy=np.mean(mean*mean,axis=(0,1)).tolist())
    return result


def translate(frame, delta_mm):
    """Translate wrist/hand FK with continuous elbow; forearm skin is NOT rigid.

    Serialized joints/orientation stay exact. Lowerarm-weighted vertices change
    with the re-solved arm and must be reconstructed, never inferred by addition.
    """
    delta = np.asarray(delta_mm)*.001
    if np.array_equal(delta, np.zeros(3)):
        return copy.deepcopy(frame)
    out = copy.deepcopy(frame); hand = out['hands']['L']
    for key in ('wrist',):
        hand[key] = (np.asarray(hand[key])+delta).tolist()
    hand['root']['pos'] = (np.asarray(hand['root']['pos'])+delta).tolist()
    for key in ('fingers','pads'):
        hand[key] = (np.asarray(hand[key])+delta).tolist()
    elbow = continuous_elbow(out['body']['shoulders']['L'], hand['root']['pos'], hand['elbow'])
    hand['elbow'] = elbow.tolist(); out['body']['elbows']['L'] = elbow.tolist()
    return out


def invariants(before, after):
    b,a=before['hands']['L'],after['hands']['L']
    return (before['t']==after['t'] and before['hands']['R']==after['hands']['R']
        and b['angles']==a['angles'] and b['root']['rot']==a['root']['rot']
        and b['assigned_keys']==a['assigned_keys'] and b['activation']==a['activation']
        and {k:v for k,v in before['keys'].items() if k!='44'}=={k:v for k,v in after['keys'].items() if k!='44'}
        and {k:v for k,v in before.items() if k not in ('hands','body','keys')}==
            {k:v for k,v in after.items() if k not in ('hands','body','keys')})


def fit_xy(times, grid, centroid_mm, cap_mm):
    C,B,M=matrices(times,grid); dt=grid[1]-grid[0]
    J=np.diff(M,n=3,axis=0)/dt**3
    scale=float(np.linalg.norm(J,2)**2)
    coefficients=np.zeros((len(times)-1,6,3)); solvers=[]
    for axis in range(2):
        target=np.diff(centroid_mm[:,axis],n=3)/dt**3
        def objective(x):
            r=J@x+target
            return float(r@r/scale)
        def jac(x): return 2*J.T@(J@x+target)/scale
        solution=minimize(objective,np.zeros(C.shape[0]),jac=jac,method='SLSQP',
            constraints=[LinearConstraint(B,-cap_mm,cap_mm)],options=dict(maxiter=1000,ftol=1e-13))
        slack=float(cap_mm-np.max(abs(B@solution.x)))
        if not solution.success or slack < -1e-8: raise ValueError('Bounded material fit rejected')
        coefficients[:,:,axis]=np.einsum('k,kij->ij',solution.x,C)
        solvers.append(dict(axis=axis,iterations=int(solution.nit),message=str(solution.message),
            maximum_control_mm=float(np.max(abs(B@solution.x))),slack_mm=slack))
    return coefficients,solvers


def delta_at(coefficients, i, u):
    return np.array([P(coefficients[i,:,axis])(u) for axis in range(3)])


def boundary_certificate(coefficients,times):
    joins={}
    for order in range(3):
        residual=max((abs(P(coefficients[i-1,:,a]).deriv(order)(1.)/np.diff(times)[i-1]**order-
            P(coefficients[i,:,a]).deriv(order)(0.)/np.diff(times)[i]**order)
            for a in range(3) for i in range(1,len(times)-1)),default=0.)
        joins[str(order)]=float(residual)
    endpoint=[float(max(abs(P(coefficients[i,:,a]).deriv(k)(u)/np.diff(times)[i]**k)
        for a in range(3))) for i,u in ((0,0.),(len(times)-2,1.)) for k in range(3)]
    return dict(first_interval_zero=bool(np.array_equal(coefficients[0],np.zeros((6,3)))),
        endpoint_value_velocity_acceleration_residuals_mm=endpoint,internal_C2_residuals_mm=joins,
        exterior_source_validated=False)


def pins():
    paths=[Path(__file__),FIT,EVIDENCE,ROOT/'lab/short_hand_thumb_quality.py',
        ROOT/'blockout/rig/c2_path.py',ROOT/'blockout/skin.py',ROOT/'blockout/rig/skin_contact.py',
        ROOT/'lab/short_hand_clearance_arch.py',ROOT/'lab/short_hand_playing_audit.py',
        ROOT/'blockout/hand_model/skin_bind.npz',ROOT/'blockout/hand_model/skeleton.json',
        ROOT/'artifacts/realism/short_hand_thumb_bend_balance_evidence_v1/EVIDENCE.json']
    return {str(p.relative_to(ROOT)):sha(p) for p in paths}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--fit',type=Path)
    p.add_argument('--cap-mm',type=float,default=.5)
    p.add_argument('--site-range',default='0:71')
    args=p.parse_args(); out=args.out.resolve()
    if out.exists(): raise FileExistsError(out)
    if not np.isfinite(args.cap_mm) or not 0<args.cap_mm<=.5: raise ValueError('Declared .5mm cap')
    context=load_context(); skin=Skin('L',scale=.7284);surface=surface_geometry(skin)[0]
    pin=pins(); times=context[-1].curve.times
    prior=lambda i,u:thumb_offset(context[3]['L'],base_frame(context,i,u,skin,surface),np.deg2rad(OFFSET))
    out.mkdir(parents=True,exist_ok=False)
    if not args.fit:
        grid=np.linspace(times[0],times[-1],161)
        values=[]
        for t in grid:
            i,u=locate(times,t);f=prior(i,u)
            values.append(np.asarray(surface[0]@skin.from_frame(f['hands']['L']))*1000.)
        values=np.asarray(values); centroid=values.mean(axis=1)
        coeff,solvers=fit_xy(times,grid,centroid,args.cap_mm)
        delta=np.array([delta_at(coeff,*locate(times,t)) for t in grid])
        predicted=values+delta[:,None,:]
        a,b=energy_split(values,grid[1]-grid[0]),energy_split(predicted,grid[1]-grid[0])
        report=dict(schema='short-hand-material-transport-fit/v1',status='reported',input_sha256=pin,
            prior_thumb_offset_deg=OFFSET,times=times.tolist(),grid_sites=161,grid_hz=float(1/(grid[1]-grid[0])),
            cap_per_XY_axis_mm=args.cap_mm,Z_correction_zero=True,coefficients_mm=coeff.tolist(),solvers=solvers,
            boundary=boundary_certificate(coeff,times),prior_material=a,predicted_material=b,
            predicted_ratios={k:b[k]['rms']/a[k]['rms'] for k in a},
            maximum_predicted_root_translation_mm=float(np.linalg.norm(delta,axis=1).max()),
            sampling_estimator='Uniform finite difference, equal limit-surface vertex weights; not physical mass or analytic energy',
            geometry_audited=False,actual_blender_audited=False,performance_accepted=False,rig_promoted=False)
        publish(out/'FIT.json',report)
        np.savez_compressed(out/'MATERIAL_GRID.npz',times=grid,centroid_mm=centroid,translation_mm=delta)
        Path(out/'SOURCE.py').write_bytes(Path(__file__).read_bytes())
        print(json.dumps(dict(prior=a,predicted=b,ratios=report['predicted_ratios'],solvers=solvers,boundary=report['boundary'])),flush=True)
        print('MATERIAL_TRANSPORT_FIT_MEASURED; GEOMETRY_UNCHECKED')
        return True
    fit=json.loads(args.fit.read_text())
    for name,digest in fit['input_sha256'].items():
        if sha(ROOT/name)!=digest: raise ValueError('Stale fit: '+name)
    if fit['times']!=times.tolist() or fit['prior_thumb_offset_deg']!=OFFSET: raise ValueError('Mixed treatment/time')
    pin[str(args.fit.resolve().relative_to(ROOT))]=sha(args.fit)
    coeff=np.asarray(fit['coefficients_mm']);control=json.loads(EVIDENCE.read_text())
    lo,hi=[int(x) for x in args.site_range.split(':')]
    if not 0<=lo<hi<=71 or len(control['records'])!=71:raise ValueError('Exact pinned nonempty union slice')
    rows=[];before=[];after=[];vertices_match=0.
    for idx in range(lo,hi):
        r=control['records'][idx]; i,u=r['segment'],r['fraction'];b=prior(i,u)
        delta=delta_at(coeff,i,u);a=translate(b,delta)
        vertices,action=actuate(context[1],a,skin,surface)
        expected=np.asarray(surface[0]@skin.from_frame(b['hands']['L']))+delta*.001
        vertices_match=max(vertices_match,float(np.linalg.norm(vertices-expected,axis=1).max()*1000.))
        if not invariants(b,a):raise ValueError('Immutable note/joint/scene/clock changed')
        audit=evaluate_vertices(context[2],a,'L',vertices,skin,surface)
        h=a['hands']['L'];w=np.array(h['wrist']);e=np.array(h['elbow']);s=np.array(a['body']['shoulders']['L'])
        arm_error=float(1000*max(abs(np.linalg.norm(w-e)-FOREARM),abs(np.linalg.norm(e-s)-UPPER_ARM)))
        clear=bool(audit['geometry_clear'] and audit['front_region_contacts_clear'] and all(d['fulfilled'] for d in audit['obligations']) and arm_error<=1e-5)
        row=dict(site_index=idx,segment=i,fraction=u,t=a['t'],translation_mm=delta.tolist(),action=action,
            selected_sample_clear=clear,arm_length_error_mm=arm_error,**audit)
        rows.append(row);before.append(b);after.append(a)
        publish(out/f'site_{idx:03d}.json',row)
        print(json.dumps(dict(site=idx,clear=clear,self_crossings=audit['self_intersections'],triangles=audit['instrument']['triangle_intersections'])),flush=True)
    for name,frames in [('before.anim.json',before),('display.anim.json',after)]:
        anim=copy.deepcopy(context[1]);anim['frames']=frames
        anim.update(diagnostic_only=True,diagnostic_scope='Bounded XY material transport versus latest selected; not full-source splice',performance_accepted=False)
        publish(out/name,anim)
    publish(out/'duty_source.anim.json',context[2])
    for name,digest in pin.items():
        if sha(ROOT/name)!=digest:raise ValueError('Input changed during audit')
    ok=all(r['selected_sample_clear'] for r in rows)
    result=dict(schema='short-hand-material-transport-audit/v1',status='reported',input_sha256=pin,
        pinned_union_slice=args.site_range,records=rows,summary=summarize(rows),selected_sites_pass=ok,
        maximum_translation_identity_residual_mm=vertices_match,joints_orientation_exact=True,
        continuous_time_certified=False,actual_blender_audited=False,other_hand_interhand_body_audited=False,
        source_exterior_joins_validated=False,performance_accepted=False,rig_promoted=False)
    publish(out/'RESULT.json',result)
    print(json.dumps(result['summary']),flush=True)
    print('MATERIAL_TRANSPORT_SELECTED_CPU_PASS; NOT_PROMOTED' if ok else 'MATERIAL_TRANSPORT_SELECTED_CPU_REJECTED; NOT_PROMOTED')
    return ok


if __name__=='__main__': raise SystemExit(0 if main() else 2)
