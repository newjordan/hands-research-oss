"""Opt-in total-root minimum-jerk clearance lift; no production imports.

Keep the verified current joint/orientation path and original physical clock.
Fit ONE shared C2 lift instead of independent narrow bumps. Bounds are control
hulls and declared-site envelope constraints, not a continuous collision proof.
Every changed site needs fresh full-skin geometry and original-duty verification.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from numpy.polynomial import Polynomial as P
from scipy.linalg import null_space
from scipy.optimize import LinearConstraint, minimize, linprog
from blockout.rig.c2_path import power_coefficients, bezier_controls
from blockout.rig.hand import HandRig
from blockout.rig.pose_io import require_current_hand_model
from blockout.skin import Skin
from lab.short_hand_clearance_arch import ContactGuardedPath, path_frame, actuate, arch_law
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_playing_audit import evaluate_vertices
from lab.short_hand_release_event_trial import rates
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import summarize
from blockout.performer import UPPER_ARM, FOREARM
from blockout.piano_geometry import scene_from_animation
from lab.skin_audit import hand_audit, quad_triangles


def prior_lift_mm(protocol, segment, fraction, times):
    lift = protocol['arches_mm'][segment] * arch_law(fraction)
    t = times[segment] + (times[segment+1]-times[segment])*fraction
    for begin, end, height in protocol['global_arches']:
        if times[begin] < t < times[end]:
            lift += height * arch_law((t-times[begin])/(times[end]-times[begin]))
    return float(lift)


def fit_lift(times, base_z_coefficients, envelope_sites, *, maximum_mm=3.):
    """Convex total-z jerk QP with shared value/velocity/acceleration per knot.

    First interval and exterior endpoints are exactly zero correction. Optimize
    dimensionless native-frame-time derivatives; emit coefficients in metres.
    Bernstein controls certify 0 <= correction <= maximum_mm for ALL time.
    Envelope inequalities are declared finite sites, never a collision certificate.
    """
    times = np.asarray(times, float)
    base = np.asarray(base_z_coefficients, float)
    if (times.ndim != 1 or len(times) < 4 or not np.isfinite(times).all() or
            np.any(np.diff(times) <= 0) or base.shape != (len(times)-1, 6) or
            not np.isfinite(base).all() or not np.isfinite(maximum_mm) or maximum_mm <= 0):
        raise ValueError('Finite increasing times, interval quintics and positive lift bound required')
    unit = float(np.diff(times).mean())
    h = np.diff(times)/unit
    n = len(times); width = 3*n
    def coefficients(z):
        z = z.reshape(n, 3)
        return np.array([power_coefficients(z[i,0], z[i+1,0], z[i,1], z[i,2],
                                           z[i+1,1], z[i+1,2], step)
                         for i, step in enumerate(h)])
    def controls(z):
        z = z.reshape(n, 3)
        return np.array([bezier_controls(z[i,0], z[i+1,0], z[i,1], z[i,2],
                                       z[i+1,1], z[i+1,2], step)
                         for i, step in enumerate(h)]).ravel()
    whiten = np.linalg.cholesky(1./(np.arange(3)[:,None]+np.arange(3)[None,:]+1)).T
    def residual(c):
        return np.concatenate([whiten@(row[3:]*[6.,24.,60.])/step**2.5
                               for row,step in zip(c,h)])
    eye = np.eye(width)
    J = np.array([residual(coefficients(e)) for e in eye]).T
    B = np.array([controls(e) for e in eye]).T
    # All three derivatives at knots0/1 and final knot are eliminated exactly.
    pin = np.eye(width)[list(range(6))+list(range(width-3,width))]
    basis = null_space(pin)
    A = B@basis
    rows=[]; lower=[]
    for i,u,height in envelope_sites:
        if type(i) is not int or not 0<=i<n-1 or not np.isfinite(u) or not 0<=u<=1 or not np.isfinite(height) or not 0<=height<=maximum_mm+1e-10:
            raise ValueError('Valid finite bounded envelope sites required')
        row = np.array([P(coefficients(e)[i])(u) for e in eye])@basis
        if np.max(abs(row), initial=0.) < 1e-12:
            if height > 1e-9: raise ValueError('Envelope conflicts with exact pinned prefix/exit')
            continue
        rows.append(row); lower.append(height)
    E=np.asarray(rows).reshape(-1,basis.shape[1]); lower=np.asarray(lower)
    varying=np.max(abs(A),axis=1,initial=0.)>1e-12
    Av=A[varying]
    # A zero start violates the envelope. Determine feasibility independently,
    # minimizing the conservative all-time Bernstein lift cap before the QP.
    augmented=np.vstack([np.c_[Av,-np.ones(len(Av))],np.c_[-Av,np.zeros(len(Av))],
                         np.c_[-E,np.zeros(len(E))]])
    target=np.r_[np.zeros(2*len(Av)),-lower]
    feasibility=linprog(np.r_[np.zeros(basis.shape[1]),1.],A_ub=augmented,b_ub=target,
                        bounds=[(None,None)]*basis.shape[1]+[(0,None)],method='highs')
    if not feasibility.success:
        raise ValueError('Independent lift-envelope LP infeasible: '+feasibility.message)
    minimum_cap=float(feasibility.x[-1])
    if minimum_cap>maximum_mm+1e-8:
        raise ValueError(f'Lift-envelope Bernstein cap requires {minimum_cap:.9f} mm; requested {maximum_mm:.9f}')
    constraints=[LinearConstraint(Av, 0., maximum_mm), LinearConstraint(E, lower, np.inf)]
    R=J@basis; rhs=residual(base*1000.)
    scale=max(float(np.linalg.norm(R,2)**2),1.)
    def objective(x):
        r=R@x+rhs
        return float(r@r/scale)
    def jac(x): return 2*R.T@(R@x+rhs)/scale
    result=minimize(objective,feasibility.x[:-1],jac=jac,method='SLSQP',constraints=constraints,
                    options=dict(maxiter=1000,ftol=1e-12))
    z=basis@result.x; ctl=controls(z)
    slack=min(float(ctl.min()),float(maximum_mm-ctl.max()),float(np.min(E@result.x-lower,initial=np.inf)))
    if not result.success or not np.isfinite(z).all() or slack < -1e-7:
        raise ValueError(f'Total-root QP rejected: {result.message}; slack_mm={slack}')
    c=coefficients(z)*.001
    return c, dict(success=bool(result.success), iterations=int(result.nit), message=str(result.message),
        minimum_slack_mm=slack, maximum_lift_control_mm=float(ctl.max()),
        minimum_feasible_Bernstein_cap_mm=minimum_cap,
        first_interval_and_entry_exit_exact=bool(np.array_equal(z[:6],np.zeros(6)) and np.array_equal(z[-3:],np.zeros(3))),
        total_z_jerk_objective=objective(result.x), native_clock_unit_seconds=unit,
        envelope_sites=len(envelope_sites), continuous_collision_certificate=False)


def polynomial_metrics(path, lift):
    C=path.curve.coefficients; dt=np.diff(path.curve.times)
    def rms(channels,order):
        energy=0.
        for i,(c,h) in enumerate(zip(C,dt)):
            for channel in channels:
                poly=P(c[:,channel])+(P(lift[i]) if channel==2 else P([0.]))
                integral=(poly.deriv(order)**2).integ()
                energy+=(integral(1.)-integral(0.))/h**(2*order-1)
        if energy< -1e-7 or not np.isfinite(energy): raise ValueError('Invalid analytic derivative energy')
        return float(np.sqrt(max(0.,energy)/(len(channels)*sum(dt))))
    peaks=[]
    for i,(c,h) in enumerate(zip(C,dt)):
        v=[(P(c[:,j])+(P(lift[i]) if j==2 else P([0.]))).deriv()/h for j in range(3)]
        norm2=sum((p*p for p in v),P([0.]))
        xs=[0.,1.]+[float(r.real) for r in norm2.deriv().roots() if abs(r.imag)<1e-8 and 0<r.real<1]
        peaks.append(float(np.sqrt(max(0.,max(norm2(x) for x in xs)))))
    joins={str(order):float(max((abs(P(lift[i-1]).deriv(order)(1.)/dt[i-1]**order-
        P(lift[i]).deriv(order)(0.)/dt[i]**order) for i in range(1,len(dt))),default=0.)) for order in range(3)}
    return dict(joint_RMS_acceleration_rad_s2=rms(range(6,path.q_end),2),
        joint_RMS_jerk_rad_s3=rms(range(6,path.q_end),3),wrist_axis_RMS_acceleration_m_s2=rms(range(3),2),
        wrist_axis_RMS_jerk_m_s3=rms(range(3),3),wrist_peak_m_s=max(peaks),lift_C2_join_residuals=joins,
        base_C2_join_residuals=path.curve.join_residuals())


def lifted_frame(animation, i, u, rigs, path, lift):
    height=float(P(lift[i])(u)*1000.)
    # Reconstruct the unchanged guarded joint/orientation path first, then
    # apply the evaluated total lift directly (including changed native roots).
    f=path_frame(animation,i,u,rigs,0.,minimum_jerk=path)
    if abs(height) < 1e-12: return f
    from blockout.rig.skin_contact import pose_vector, continuous_elbow
    hand=f['hands']['L'];root=np.asarray(hand['root']['pos']);root[2]+=height*.001
    vector=pose_vector(rigs['L'],hand);vector[:3]=root
    _,_,points=rigs['L'].points(vector,np.asarray(hand['root']['rot']))
    elbow=continuous_elbow(f['body']['shoulders']['L'],root,hand['elbow'])
    hand.update(wrist=root.tolist(),angles=rigs['L'].angles(vector),fingers=np.asarray(points).tolist(),
                pads=np.asarray(rigs['L'].effectors(points,rigs['L']._rots)).tolist(),elbow=elbow.tolist())
    hand['root']['pos']=root.tolist();f['body']['elbows']['L']=elbow.tolist()
    return f


def measure_floor(animation, rigs, path, sites, maximum_mm=3., pad_mm=.05):
    """Static complete-skin floor; heuristic bisection, not contact/CCD proof."""
    skin=Skin('L',scale=.7284);surface=surface_geometry(skin)[0]
    triangles=quad_triangles(surface[1]);rows=[]
    for i,u in sites:
        f=path_frame(animation,i,u,rigs,0.,minimum_jerk=path)
        vertices,action=actuate(animation,f,skin,surface)
        scene=scene_from_animation(animation,f,music_desk=True)
        def check(height):
            # Final pose independently reconstructs continuous elbow/forearm.
            return hand_audit(vertices+[0.,0.,height*.001],triangles,scene)
        initial=check(0.);lo=0.;hi=0.
        if not initial['instrument_clear']:
            hi=maximum_mm;top=check(hi)
            if not top['instrument_clear']:raise ValueError(f'No clearance bracket {i}/{u}: {top}')
            for _ in range(14):
                mid=(lo+hi)*.5
                if check(mid)['instrument_clear']:hi=mid
                else:lo=mid
        height=0. if hi==0. else hi+pad_mm
        if height>maximum_mm:raise ValueError('Padding exceeds declared cap')
        rows.append(dict(segment=i,fraction=u,height_mm=height,bracket_mm=[lo,hi],
            unlifted_triangles=initial['triangle_intersections'],
            unlifted_penetration_mm=initial['maximum_penetration_mm']))
        print('CLEARANCE_FLOOR',json.dumps(rows[-1]),flush=True)
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--protocol',type=Path,default=ROOT/'artifacts/realism/short_hand_clearance_corridor2_broad4_probe_v3/PROTOCOL.json')
    p.add_argument('--envelope',type=Path,default=ROOT/'artifacts/realism/short_hand_clearance_evidence_summary_v3/MERGED_CPU.json')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--fit-only',action='store_true')
    p.add_argument('--maximum-mm',type=float,default=3.)
    p.add_argument('--floor-only',action='store_true')
    p.add_argument('--floor',type=Path)
    p.add_argument('--audit-sites',help='Selected indices in unchanged site list; screening only')
    args=p.parse_args();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    protocol=json.loads(args.protocol.read_text());source=ROOT/protocol['directory']
    a=json.loads((source/'display.anim.json').read_text());view=json.loads((source/'duty_source.anim.json').read_text())
    require_current_hand_model(a);require_current_hand_model(view)
    envelope=json.loads(args.envelope.read_text())
    if envelope.get('finite_sampled_left_pass') is not True: raise ValueError('Envelope must come from verified exact final sites')
    rigs={s:HandRig(s) for s in 'LR'};path=ContactGuardedPath(rigs['L'],a['frames'],protocol['rest_knots'])
    times=path.curve.times
    sites=[(int(r['segment']),float(r['fraction'])) for r in envelope['records']]
    if args.floor_only:
        floors=measure_floor(a,rigs,path,sites,args.maximum_mm)
        out.mkdir(parents=True,exist_ok=False)
        publish(out/'FLOOR.json',dict(schema='short-hand-static-clearance-floors/v1',status='reported',
            input_sha256={str(f.resolve().relative_to(ROOT)):sha(f) for f in [Path(__file__),args.protocol,args.envelope,source/'display.anim.json',source/'duty_source.anim.json']},
            records=floors,maximum_mm=args.maximum_mm,pad_mm=.05,
            continuous_collision_certified=False,contact_certified=False,performance_accepted=False))
        print('STATIC_CLEARANCE_FLOORS_REPORTED; NOT_GEOMETRY_ACCEPTANCE',flush=True);return True
    floors=(json.loads(args.floor.read_text())['records'] if args.floor else
            [dict(segment=i,fraction=u,height_mm=prior_lift_mm(protocol,i,u,times)) for i,u in sites])
    if [(r['segment'],r['fraction']) for r in floors]!=sites:raise ValueError('Exact matched floor sites required')
    c,solve=fit_lift(times,path.curve.coefficients[:,:,2],
        [(r['segment'],r['fraction'],r['height_mm']) for r in floors],maximum_mm=args.maximum_mm)
    metrics=polynomial_metrics(path,c)
    prior=json.loads((args.protocol.parent/'MOTION_ATTRIBUTION.json').read_text())
    report=dict(schema='short-hand-total-root-lift/v1',status='reported',
        input_sha256={str(f.resolve().relative_to(ROOT)):sha(f) for f in [Path(__file__),args.protocol,args.envelope,source/'display.anim.json',source/'duty_source.anim.json',ROOT/'blockout/rig/c2_path.py',ROOT/'lab/short_hand_clearance_arch.py']},
        directory=str(source.relative_to(ROOT)),times=times.tolist(),coefficients_m=c.tolist(),solver=solve,
        rest_knots=protocol['rest_knots'],envelope_sites=[list(s) for s in sites],
        prior_metrics=prior['candidate'],source_metrics=prior['source'],candidate_metrics=metrics,
        ratios_to_prior={k:metrics[k]/prior['candidate'][k] for k in prior['candidate'] if k!='C2_join_residuals'},
        ratios_to_source={k:metrics[k]/prior['source'][k] for k in prior['source'] if k!='C2_join_residuals'},
        scope='Left joint/orientation path unchanged, original physical clock/duties, shared C2 bounded root lift. Envelope inequalities are NOT geometry acceptance.',
        continuous_time_certified=False,naturalness_validated=False,performance_accepted=False,rig_promoted=False)
    if args.floor:report['input_sha256'][str(args.floor.resolve().relative_to(ROOT))]=sha(args.floor)
    out.mkdir(parents=True,exist_ok=False);publish(out/'FIT.json',report)
    publish(out/'duty_source.anim.json',view)
    for f in [Path(__file__),ROOT/'lab/short_hand_clearance_arch.py',ROOT/'blockout/rig/c2_path.py']:
        frozen=out/'source'/f.relative_to(ROOT);frozen.parent.mkdir(parents=True,exist_ok=True);frozen.write_bytes(f.read_bytes())
    print(json.dumps(dict(solver=solve,metrics=metrics,ratios_to_source=report['ratios_to_source'])),flush=True)
    if args.fit_only:
        print('TOTAL_ROOT_FIT_REPORTED; GEOMETRY_UNCHECKED',flush=True);return True
    skin=Skin('L',scale=.7284);surface=surface_geometry(skin)[0];rows=[];frames=[]
    selected=([int(s) for s in args.audit_sites.split(',')] if args.audit_sites else list(range(len(sites))))
    if not selected or selected!=sorted(set(selected)) or min(selected)<0 or max(selected)>=len(sites):
        raise ValueError('Nonempty ordered unique valid audit-site indices required')
    for idx in selected:
        i,u=sites[idx]
        f=lifted_frame(a,i,u,rigs,path,c);vertices,action=actuate(a,f,skin,surface)
        audit=evaluate_vertices(view,f,'L',vertices,skin,surface)
        wrist=np.asarray(f['hands']['L']['wrist']);elbow=np.asarray(f['hands']['L']['elbow']);shoulder=np.asarray(f['body']['shoulders']['L'])
        length_error=max(abs(np.linalg.norm(wrist-elbow)-FOREARM),abs(np.linalg.norm(elbow-shoulder)-UPPER_ARM))
        clear=bool(audit['geometry_clear'] and audit['front_region_contacts_clear'] and all(d['fulfilled'] for d in audit['obligations']) and length_error<=1e-8)
        rows.append(dict(segment=i,fraction=u,t=f['t'],action=action,selected_sample_clear=clear,arm_length_error_mm=float(1000*length_error),**audit));frames.append(f)
        print(json.dumps(dict(segment=i,fraction=u,clear=clear,triangles=audit['instrument']['triangle_intersections'],penetration_mm=audit['instrument']['maximum_penetration_mm'],duties=[(d['role'],d['fulfilled']) for d in audit['obligations']])),flush=True)
    display=copy.deepcopy(a);display['frames']=frames;display.update(diagnostic_only=True,performance_accepted=False,diagnostic_scope=report['scope'])
    publish(out/'display.anim.json',display)
    sample_rates=[rates(first,second,'L',rigs['L']) for first,second in zip(frames,frames[1:])]
    clear=all(r['selected_sample_clear'] for r in rows) and metrics['wrist_peak_m_s']<=.8 and all(r['clear'] for r in sample_rates)
    result=dict(schema='short-hand-total-root-lift-result/v1',status='reported',fit_sha256=sha(out/'FIT.json'),
        records=rows,summary=summarize(rows),sampled_rates=sample_rates,sampled_left_pass=clear,
        all_71_sites_audited=len(selected)==len(sites),audit_site_indices=selected,
        continuous_time_certified=False,actual_blender_audited=False,performance_accepted=False,rig_promoted=False)
    publish(out/'RESULT.json',result)
    print(json.dumps(dict(summary=result['summary'],sampled_left_pass=clear)),flush=True)
    print('TOTAL_ROOT_LEFT_SAMPLED_PASS; NOT_PERFORMANCE_ACCEPTANCE' if clear else 'TOTAL_ROOT_LEFT_SAMPLED_FAIL; NOT_PERFORMANCE_ACCEPTANCE',flush=True)
    return clear


if __name__=='__main__': raise SystemExit(0 if main() else 2)
