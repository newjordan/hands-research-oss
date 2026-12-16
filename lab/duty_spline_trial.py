"""Opt-in C2 native duty spline with original-skin/contact collocation.

A laboratory experiment, not a promoted controller. Source gate/ownership,
key commands, raw hand calibration and topology stay fixed. Optimization uses
finite skin support and instrument/self witnesses; an independent off-grid audit
must decide whether this proposal actually plays. Numerical smoothness alone
is not comfort. Both failed trials and their frozen protocols are retained.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import tempfile
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from blockout.rig.skin_contact import continuous_elbow
from blockout.rig.skin_envelope import ExposedTopEnvelope
from blockout.rig.skin_footprint import FiniteSkinFootprint
from blockout.rig.skin_actuation import SkinActuationBracket
from blockout.rig.skin_pair_constraints import SkinPairConstraints
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation, triangle_box_margin
from lab.contact_window_trial import site_witness
from lab.skin_audit import quad_triangles
from lab.skin_action_trial import original_duties
from lab.duty_spline_audit import derivatives


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def publish(path,data):
    payload=json.dumps(data,indent=2,allow_nan=False)+'\n'
    if path.exists():
        if path.read_text()!=payload:
            raise ValueError(f'Immutable experiment output exists: {path}')
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        staging=None
        try:
            with tempfile.NamedTemporaryFile('w',dir=path.parent,prefix='.duty-stage-',delete=False) as f:
                staging=Path(f.name);f.write(payload);f.flush();os.fsync(f.fileno())
            os.link(staging,path)
        finally:
            if staging is not None:
                staging.unlink(missing_ok=True)


def fixed_boundary_check(animation,indices,side):
    """Necessary actual-skin duties of the IMMUTABLE selected endpoints.

    A solver with zero endpoint correction cannot cure a failed endpoint. Use
    the existing fixed-tolerance, both-diagonal evaluator, including commanded
    versus independently skin-derived key depth. No duty omitted or key reset.
    """
    from lab.native_joint_path_audit import evaluate_vertices
    skin=Skin(side,scale=.7284)
    surface=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    records=[]
    for index in (indices[0],indices[-1]):
        frame=animation['frames'][index]
        vertices=np.asarray(surface[0]@skin.from_frame(frame['hands'][side]))
        records.append(dict(native_index=index,**evaluate_vertices(animation,frame,side,vertices,skin,surface)))
    # An idle endpoint has no eligible playing duty, but is not infeasible just
    # for being idle. Geometry and every EXISTING duty are necessary conditions.
    failed=[r['native_index'] for r in records if not r['geometry_clear']
            or any(not duty['fulfilled'] for duty in r['obligations'])]
    return dict(schema='fixed-duty-boundary-check/v1',status='reported',records=records,
        necessary_boundaries_clear=not failed,failed_fixed_indices=failed,
        can_certify_all_samples_with_fixed_boundaries=not failed,
        reason='FIXED_BOUNDARY_INFEASIBLE' if failed else 'Boundary necessary conditions only; interior still unassessed',
        rig_promoted=False)


class SplineProblem:
    def __init__(self,animation,indices,side,substeps=4,controls=9,mode='correction',surface_contact=False,jerk_limits=None,actuation_bracket=False):
        self.animation=animation
        self.indices=indices
        self.side=side
        self.rig=HandRig(side)
        self.path=DutySpline(self.rig,[animation['frames'][i] for i in indices],controls,mode)
        self.skin=Skin(side,scale=.7284)
        self.operator,self.faces=catmull_clark(len(self.skin.vertices),self.skin.faces,2,limit=True)
        self.triangles=quad_triangles(self.faces)
        weights=np.asarray(self.operator@self.skin.weights)
        self.distal={d:np.flatnonzero(weights[:,self.skin.bone_index[f'finger{d}-3']]>.2) for d in range(1,6)}
        diagonals=[np.r_[self.faces[:,[0,1,2]],self.faces[:,[0,2,3]]],
                   np.r_[self.faces[:,[0,1,3]],self.faces[:,[1,2,3]]]]
        self.distal_diagonals={}
        for digit,ids in self.distal.items():
            mapping=np.full(self.operator.shape[0],-1,int);mapping[ids]=np.arange(len(ids))
            self.distal_diagonals[digit]=[mapping[t[np.isin(t,ids).all(1)]] for t in diagonals]
        self.surface_contact=surface_contact
        if actuation_bracket and not surface_contact:
            raise ValueError("Actuation bracket requires exact finite-surface contact")
        self.jerk_limits=jerk_limits
        self.times=np.linspace(self.path.start,self.path.end,(len(indices)-1)*substeps+1)
        self.frames=[self.path.base.at(float(t)) for t in self.times]
        self.scenes=[scene_from_animation(animation,f,music_desk=True) for f in self.frames]
        self.envelopes=[]
        for frame,scene in zip(self.frames,self.scenes):
            duties=original_duties(animation,frame,side)
            if any(d['digit'] is None or not d['assigned'] for d in duties):
                raise ValueError('Ambiguous or changed original owner at collocation')
            self.envelopes.append([(d['digit'],FiniteSkinFootprint(scene,d['pitch']) if surface_contact
                                    else ExposedTopEnvelope(scene,d['pitch'],normal_offset=.000002))
                                   for d in duties])
        self.brackets=[]
        for frame in self.frames:
            duties=original_duties(animation,frame,side)
            self.brackets.append([(d['digit'],SkinActuationBracket(
                lambda depth,p=d['pitch'],f=frame: scene_from_animation(animation,
                    dict(f,keys={**f['keys'],str(p):depth}),music_desk=True),
                d['pitch'],float(frame['keys'].get(str(d['pitch']),0.))))
                for d in duties] if actuation_bracket else [])
        self.active=[set() for t in self.times]
        self.triangle_pairs=[set() for t in self.times]
        self.self_pairs=[SkinPairConstraints(self.operator,self.faces,1e-5,'complete_interior') for t in self.times]
        self.cache={}
        self.quadrature=np.array([lo+(hi-lo)*u for lo,hi in zip(self.path.breaks,self.path.breaks[1:])
                                  for u in (.1127016654,.5,.8872983346)])
        self.update_witnesses(self.path.seed)

    def evaluate(self,z):
        if 'z' in self.cache and np.array_equal(z,self.cache['z']):
            return self.cache['sites']
        sites=[]
        for t in self.times:
            y=self.path.coordinates(float(t),z)
            rotation=Rotation.from_rotvec(y[3:6]).as_matrix()@self.path.base.reference
            x=np.r_[y[:3],np.zeros(3),y[6:self.path.width]]
            _,_,points=self.rig.points(x,rotation)
            # During optimization the unconstrained proposal is measurable. It is
            # NEVER clamped into anatomy or passed off as a certified emitted pose.
            elbow=continuous_elbow(y[self.path.width:self.path.width+3],y[:3],
                                   y[self.path.width+3:self.path.width+6])
            base=self.skin.pose(rotation,y[:3],self.rig.angles(x),elbow)
            vertices=np.asarray(self.operator@base)
            sites.append((y,x,rotation,base,vertices))
        self.cache=dict(z=z.copy(),sites=sites)
        return sites

    def update_witnesses(self,z):
        sites=self.evaluate(z)
        added=0
        from concurrent.futures import ProcessPoolExecutor
        work=[(j,vertices,self.faces,self.animation,self.frames[j])
              for j,(_,_,_,_,vertices) in enumerate(sites)]
        with ProcessPoolExecutor(max_workers=4) as pool:
            witnesses=list(pool.map(site_witness,work))
        for j,(_,_,_,base,vertices) in enumerate(sites):
            scene=self.scenes[j]
            distance,_=scene.closest(vertices)
            before=len(self.active[j])+len(self.triangle_pairs[j])+len(self.self_pairs[j].pairs)
            self.active[j].update(np.flatnonzero(distance<.002).tolist())
            result=witnesses[j]
            _,triangles,pairs,incident,margins,_,_=result
            self.triangle_pairs[j].update(triangles)
            self.self_pairs[j].pairs.update(pairs)
            self.self_pairs[j].incident.update(incident)
            self.self_pairs[j].margins.update(margins)
            self.self_pairs[j].build()
            added+=len(self.active[j])+len(self.triangle_pairs[j])+len(self.self_pairs[j].pairs)-before
        self.stencils=[self.operator[sorted(ids)] for ids in self.active]
        self.triangle_stencils=[{box:self.operator[self.triangles[[ti for b,ti in sorted(pairs) if b==box]].ravel()]
                                for box in sorted({b for b,_ in pairs})} for pairs in self.triangle_pairs]
        return added

    def constraints(self,z):
        slacks=[]
        for j,(y,x,rotation,base,vertices) in enumerate(self.evaluate(z)):
            scene=self.scenes[j]
            distance,_=scene.closest(self.stencils[j]@base)
            slacks.append(distance*1000.)
            for box,stencil in self.triangle_stencils[j].items():
                geom=(stencil@base).reshape(-1,3,3)
                local=(geom-scene.origins[box])@scene.rotations[box]
                slacks.append(triangle_box_margin(local,scene.lower[box],scene.upper[box])*1000.)
            slacks.append(self.self_pairs[j].evaluate(base)*1000.)
            for digit,envelope in self.envelopes[j]:
                points=vertices[self.distal[digit]]
                if self.surface_contact:
                    slacks.append(envelope.held_slacks(points,self.distal_diagonals[digit])*1000.)
                else:
                    slacks.append([envelope.support_slack(points,radius=.000002)*1000.])
            slacks.append(self.rig.finger_clearances(x,rotation)*1000.)
            for digit,bracket in self.brackets[j]:
                slacks.append(bracket.slacks(vertices[self.distal[digit]],
                    self.distal_diagonals[digit])*1000.)
        controls=self.path.bezier_hulls(z)
        q=controls[:,:,6:self.path.width]
        slacks.extend([(q-self.rig.lo).ravel()*50.,(self.rig.hi-q).ravel()*50.])
        slacks.append((.5-np.linalg.norm(controls[:,:,3:6],axis=2)).ravel()*50.)
        # Actual derivatives, not temporal differences; use velocity hull of the
        # total polynomial for a sufficient bound at ALL times in the window.
        for order,limit in ((1,12.),):
            velocity=5*np.diff(controls,axis=1)/np.diff(self.path.breaks)[:,None,None]
            slacks.append((limit-abs(velocity[:,:,6:self.path.width])).ravel()*5.)
        # No unvalidated wrist speed/acceleration comfort cutoffs. Derivatives
        # are measured in the independent audit; original angular cap retained.
        if self.jerk_limits is not None:
            measured=derivatives(self.path,z)
            slacks.append([1.-measured[k]/limit for k,limit in self.jerk_limits.items()])
        return np.concatenate([np.ravel(s) for s in slacks])

    def residual(self,z,penalty=100.,smooth_weight=.1):
        c=self.constraints(z)
        # All angular channels equally counted; anatomical-chart jerk is not a
        # Cartesian force, angular jerk of SO(3), or a clinical comfort score.
        jerk=np.array([self.path.coordinates(float(t),z,3) for t in self.quadrature])
        value=z.reshape(-1,self.path.width)
        prior=np.r_[value[:,:3].ravel()/20.,value[:,3:6].ravel()/.3,
                    value[:,6:].ravel()/.5]
        return np.r_[penalty*np.minimum(c,0.),.01*prior,
                      smooth_weight*jerk[:,:3].ravel()/500.,
                      smooth_weight*jerk[:,3:6].ravel()/10000.,
                      smooth_weight*jerk[:,6:self.path.width].ravel()/10000.]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--frames',default='40,41,42,43,44,45')
    p.add_argument('--side',choices=['L','R'],default='R')
    p.add_argument('--substeps',type=int,default=4)
    p.add_argument('--controls',type=int,default=9)
    p.add_argument('--iterations',type=int,default=30)
    p.add_argument('--passes',type=int,default=3)
    p.add_argument('--smooth-weight',type=float,default=.1)
    p.add_argument('--mode',choices=['correction','total'],default='correction')
    p.add_argument('--surface-contact',action='store_true',help='Exact clipped surface contact; independent action remains mandatory')
    p.add_argument('--actuation-bracket',action='store_true',help='Additional inner-margin gaps at command +/- .0004; independent action audit still mandatory')
    p.add_argument('--initial-from',type=Path,help='Frozen parameters from an identical source/window/path, not a source replacement')
    p.add_argument('--jerk-budget-from',type=Path,help='No-increase exact selected-hand jerk inequalities from a frozen identical-path audit; not clinical thresholds')
    p.add_argument('--joint-rms-weight',type=float,default=0.,help='Exact Gauss-integrated selected-hand joint RMS jerk objective; zero retains archived objective')
    args=p.parse_args()
    if not np.isfinite(args.joint_rms_weight) or args.joint_rms_weight<0.:
        raise ValueError('Finite nonnegative RMS jerk weight required')
    if args.actuation_bracket and not args.surface_contact:
        raise ValueError('--actuation-bracket requires --surface-contact')
    source=args.source.resolve();out=args.output.resolve()
    source.relative_to(ROOT);out.relative_to(ROOT)
    animation=json.loads(source.read_text())
    indices=[int(x) for x in args.frames.split(',')]
    if (len(indices)<4 or indices[0]<0 or indices[-1]>=len(animation['frames'])
            or any(b!=a+1 for a,b in zip(indices,indices[1:]))):
        raise ValueError('Four or more consecutive frames required')
    if animation.get('hand_scale') != .7284:
        raise ValueError('Frozen normal-scale .7284 source required; no resizing')
    if args.substeps<1 or args.passes<1 or args.iterations<1:
        raise ValueError('Positive experiment budgets required')
    protocol=dict(schema='piano-duty-spline-protocol/v1',source=source.relative_to(ROOT).as_posix(),
        source_sha256=sha(source),frames=indices,side=args.side,hand_scale=.7284,
        controls=args.controls,substeps=args.substeps,iterations=args.iterations,passes=args.passes,
        smooth_weight=args.smooth_weight,mode=args.mode,surface_contact=args.surface_contact,
        joint_rms_weight=args.joint_rms_weight,fixed_keys=True,fixed_ledger=True,
        actuation_bracket=args.actuation_bracket,
        actuation_depth_radius=.0004 if args.actuation_bracket else None,
        actuation_normal_margin_m=.0000005 if args.actuation_bracket else None,
        independent_audit_fractions=[.137,.431,.893],
        code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),
             ROOT/'blockout/rig/duty_spline.py',ROOT/'blockout/rig/c2_path.py',
             ROOT/'blockout/rig/skin_envelope.py',ROOT/'blockout/rig/hand.py',
               ROOT/'blockout/rig/skin_footprint.py',ROOT/'blockout/skin_action.py',ROOT/'blockout/skin_contacts.py',
             ROOT/'blockout/rig/skin_actuation.py',ROOT/'blockout/rig/skin_pair_constraints.py',ROOT/'blockout/hand_model/skeleton.json',
             ROOT/'blockout/hand_model/skin_bind.npz']},
        mandatory_fixed_boundary_precheck=True,
        promotion_scope='No promotion; short-window diagnostic rest boundaries, not connected whole-path playing')
    initial=None
    if args.initial_from:
        initial_path=args.initial_from.resolve();initial_path.relative_to(ROOT)
        old=json.loads((initial_path.parent/'PROTOCOL.json').read_text())
        for key in ('source_sha256','frames','side','hand_scale','controls','mode'):
            if old[key]!=protocol[key]:
                raise ValueError('Warm start must retain identical source/window/path: '+key)
        initial=np.asarray(json.loads(initial_path.read_text())['parameters'],float)
        protocol['initial_parameters']=dict(path=initial_path.relative_to(ROOT).as_posix(),sha256=sha(initial_path))
    jerk_limits=None
    if args.jerk_budget_from:
        budget_path=args.jerk_budget_from.resolve();budget_path.relative_to(ROOT)
        old=json.loads((budget_path.parent/'PROTOCOL.json').read_text())
        for key in ('source_sha256','frames','side','hand_scale','controls','mode'):
            if old[key]!=protocol[key]:
                raise ValueError('Jerk budget must retain identical source/window/path: '+key)
        audit=json.loads(budget_path.read_text())
        if audit['protocol_sha256']!=sha(budget_path.parent/'PROTOCOL.json') or audit['parameters_sha256']!=sha(budget_path.parent/'PARAMETERS.json'):
            raise ValueError('Jerk reference input hash mismatch')
        metric=audit['derivatives']['contact_c2']
        jerk_limits={k:metric[k] for k in ('joint_jerk_rms_rad_s3','joint_jerk_peak_rad_s3',
            'root_jerk_rms_m_s3','wrist_rotation_chart_jerk_rms_rad_s3')}
        if any(not np.isfinite(v) or v<=0 for v in jerk_limits.values()):
            raise ValueError('Finite positive comparative budgets required')
        protocol['jerk_budget']=dict(path=budget_path.relative_to(ROOT).as_posix(),sha256=sha(budget_path),limits=jerk_limits,
            scope='Relative coordinate-motion guard, not empirical comfort limits; soft optimizer inequalities, independently audited')
    publish(out/'PROTOCOL.json',protocol)
    boundary=fixed_boundary_check(animation,indices,args.side)
    publish(out/'BOUNDARY_CHECK.json',boundary)
    if not boundary['necessary_boundaries_clear']:
        publish(out/'RESULT.json',dict(schema='duty-spline-trial-result/v1',status='failed',
            reason='FIXED_BOUNDARY_INFEASIBLE',failed_fixed_indices=boundary['failed_fixed_indices'],
            solver_started=False,candidate_emitted=False,rig_promoted=False))
        print('VERDICT FIXED_BOUNDARY_INFEASIBLE',boundary['failed_fixed_indices'],flush=True)
        return
    problem=SplineProblem(animation,indices,args.side,args.substeps,args.controls,args.mode,args.surface_contact,jerk_limits,args.actuation_bracket)
    z=problem.path.seed.copy() if initial is None else initial.copy()
    if z.shape!=problem.path.seed.shape or not np.isfinite(z).all():
        raise ValueError('Finite parameters of the identical native path dimension required')
    bounds=problem.path.bounds()
    if np.any(z<bounds[0]) or np.any(z>bounds[1]):
        raise ValueError('Warm start exceeds unchanged native coefficient budgets')
    if initial is not None:
        problem.update_witnesses(z)
    print('INITIAL',json.dumps(dict(variables=len(z),sites=len(problem.times),
        minimum_slack_mm=float(problem.constraints(z).min()))),flush=True)
    records=[]
    for stage in range(args.passes):
        t=time.monotonic()
        penalty=100.*(3**stage)
        def objective(v):
            residual=problem.residual(v,penalty,args.smooth_weight)
            if args.joint_rms_weight:
                residual=np.r_[residual,args.joint_rms_weight*derivatives(problem.path,v)['joint_jerk_rms_rad_s3']/1000.]
            return residual
        solution=least_squares(objective,z,
            bounds=bounds,max_nfev=args.iterations,diff_step=1e-4,
            ftol=1e-8,xtol=1e-8,gtol=1e-6)
        z=solution.x
        added=problem.update_witnesses(z)
        c=problem.constraints(z)
        record=dict(stage=stage,nfev=solution.nfev,termination=solution.message,
            elapsed_seconds=time.monotonic()-t,minimum_slack_mm=float(c.min()),
            slack_metric='Mixed scaled residual units; spatial terms in mm, jerk budget ratios dimensionless; NOT a physical penetration measure',
            added_witnesses=added,parameters=z.tolist(),certificate=problem.path.certificate(z))
        publish(out/f'pass{stage}.json',record)
        records.append(record)
        print('PASS',json.dumps({k:record[k] for k in ('stage','nfev','elapsed_seconds','minimum_slack_mm','added_witnesses')}),flush=True)
    cert=problem.path.certificate(z)
    emit=cert['continuous_sufficient_kinematic_bounds'] and cert['continuous_joint_rate_bound']
    publish(out/'PARAMETERS.json',dict(parameters=z.tolist(),certificate=cert,history=records,
        sampled_constraint_minimum_mm=float(problem.constraints(z).min()),
        slack_metric='Legacy name: mixed scaled constraint units, NOT measured skin penetration',rig_promoted=False))
    # Produce samples only when continuous native/arm/chart sufficient bounds hold.
    publish(out/'RESULT.json',dict(schema='duty-spline-trial-result/v1',status='reported' if emit else 'failed',
        reason='KINEMATIC_PROPOSAL_ONLY' if emit else 'KINEMATIC_EMISSION_GUARD_FAILED',
        solver_started=True,solver_converged=bool(solution.success),
        candidate_emitted=bool(emit),sampled_slacks_feasible=bool(np.all(problem.constraints(z)>=0)),
        playing_accepted=False,rig_promoted=False))
    # An independent audit is still required for actual skin/key actuation.
    if emit:
        sample=copy.deepcopy(animation);sample['frames']=[]
        for i,f in enumerate(animation['frames']):
            if i in indices:
                sample['frames'].append(problem.path.at(float(f['t']),z))
            else:
                sample['frames'].append(copy.deepcopy(f))
        sample['duty_spline_diagnostic']=dict(protocol='PROTOCOL.json',parameters='PARAMETERS.json',
            interpolation='Native samples are NOT a continuous playback; reconstruct DutySpline for subframes',
            rig_promoted=False)
        publish(out/'candidate.native.anim.json',sample)


if __name__=='__main__':
    main()
