"""Fixed-root bass-path experiment: actual total angles, retained holds, same clock.

This is an opt-in, immutable experiment, not a production promotion. Geometry and
actuation use the pre-existing independent paired_evaluate audit. External joins
remain explicit blockers; a smooth interior must not be called a performance.
"""
import copy
import json
import os
from pathlib import Path
import sys
import time
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.contact_spline import ContactJointSpline,fit_contact_spline
from blockout.rig.coordinated_free_path import joint_vector

from blockout.rig.skin_footprint import FiniteSkinFootprint
from blockout.rig.skin_pair_constraints import SkinPairConstraints
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation,triangle_box_margin
from blockout.rig.motion import interpolate_complete_frame
from blockout.skin_action import skin_key_action
from lab.free_thumb_transfer import SOURCE
from lab.native_joint_path_audit import evaluate_vertices
from lab.skin_audit import quad_triangles
from lab.coordinated_free_trial import OUT
from lab.coordinated_bass_motion_trial import FOLDER
from lab.native_joint_path_trial import publish,sha

FOLDER_OUT=ROOT/'artifacts/realism/contact_total_spline_20261014_v5'
EVALUATOR=None


def sites():
    return list(range(64,71))


def bass_path(source,restored,t):
    times=np.array([source['frames'][i]['t'] for i in sites()])
    nearest=int(np.argmin(abs(times-t)))
    if abs(times[nearest]-t)<1e-12:
        return copy.deepcopy(restored[sites()[nearest]])
    index=int(np.searchsorted(times,t,side='right')-1)
    if index<0 or index>=len(times)-1:
        raise ValueError('Bass interval time outside source')
    rigs={s:HandRig(s) for s in 'LR'}
    return interpolate_complete_frame(restored[sites()[index]],restored[sites()[index+1]],
                                     float((t-times[index])/(times[index+1]-times[index])),rigs)


def skin_command(source,frame,side):
    global EVALUATOR
    if side!='L':raise ValueError('This experiment is left-hand bass only')
    if EVALUATOR is None:
        skin=Skin('L',scale=.7284)
        surface=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
        weights=np.asarray(surface[0]@skin.weights)
        ids=np.flatnonzero(weights[:,skin.bone_index['finger5-3']]>.2)
        mapping=np.full(len(weights),-1,int);mapping[ids]=np.arange(len(ids))
        tri=quad_triangles(surface[1]);tri=mapping[tri[np.isin(tri,ids).all(1)]]
        EVALUATOR=(skin,surface,ids,tri)
    skin,surface,ids,tri=EVALUATOR
    frame=copy.deepcopy(frame)
    vertices=np.asarray(surface[0]@skin.from_frame(frame['hands'][side]))
    action=skin_key_action(vertices[ids],lambda d:scene_from_animation(source,
        dict(frame,keys={**frame['keys'],'44':d}),music_desk=True),44,triangles=tri)
    frame['keys']['44']=action.depth
    return frame,vertices


def paired_evaluate(source,frame,side):
    frame,vertices=skin_command(source,frame,side)
    skin,surface,_,_=EVALUATOR
    record=evaluate_vertices(source,frame,side,vertices,skin,surface)
    record['key44_depth']=frame['keys']['44']
    record['geometric_and_duty_pass']=record['sampled_action_clear']
    return frame,record


def seeds(source):
    return {i:json.loads((OUT/'bass_scope/accepted_static.frame.json' if i==67 else
                         FOLDER/f'site{i}.frame.json').read_text()) for i in sites()}


def hand_from_vector(rig,hand,q):
    hand=copy.deepcopy(hand)
    R,p=np.asarray(hand['root']['rot']),np.asarray(hand['root']['pos'])
    x=np.r_[p,np.zeros(3),q]
    _,_,points=rig.points(x,R)
    hand.update(angles=rig.angles(x),fingers=np.asarray(points).tolist(),
                pads=np.asarray(rig.effectors(points,rig._rots)).tolist())
    return hand


def at(source,rig,restored,path,t):
    frame=bass_path(source,restored,t)
    frame['hands']['L']=hand_from_vector(rig,frame['hands']['L'],path.at(t))
    return frame


class MaterialSlacks:
    """Fixed-row optimizer aids; independent triangle/self/contact audit is final.

    Full L limit vertices and existing conservative envelope witnesses retain all
    solids. Hinge bounds are enforced against both exact finite distal footprints
    at depth .9 and 1, without importing independently interpolated key travel.
    Complete-interior self witnesses are discovered by independent full audits.
    """
    def __init__(self,source,rig,restored,frame_factory=None):
        self.source,self.rig,self.restored=source,rig,restored
        self.frame_factory=frame_factory
        self.skin=Skin('L',scale=.7284)
        self.op,self.faces=catmull_clark(len(self.skin.vertices),self.skin.faces,2,limit=True)
        w=np.asarray(self.op@self.skin.weights)
        self.ids=np.flatnonzero(w[:,self.skin.bone_index['finger5-3']]>.2)
        other=[i for i,n in enumerate(self.skin.names) if not n.startswith('finger5-')]
        if np.any(abs(w[np.ix_(self.ids,other)])>1e-12):
            raise ValueError('Sparse hold Jacobian requires exclusively fifth-finger distal weights')
        self.distal_operator=self.op[self.ids]
        mapping=np.full(len(w),-1,int);mapping[self.ids]=np.arange(len(self.ids))
        self.diags=[]
        for tri in (np.r_[self.faces[:,[0,1,2]],self.faces[:,[0,2,3]]],
                    np.r_[self.faces[:,[1,2,3]],self.faces[:,[1,3,0]]]):
            self.diags.append(mapping[tri[np.isin(tri,self.ids).all(1)]])
        self.self_pairs={}
        self.envelopes={};self.cached_frames={}

    def configure(self,path,times,audited_records=None):
        self.envelopes={};self.cached_frames={};self.footprints={}
        audited={float(r['t']):r for r in (audited_records or [])}
        for t in times:
            frame=(self.frame_factory(float(t)) if self.frame_factory is not None else
                   bass_path(self.source,self.restored,float(t)))
            frame['keys']['44']=1.
            scene=scene_from_animation(self.source,frame,music_desk=True)
            h=hand_from_vector(self.rig,frame['hands']['L'],path.at(t))
            base=self.skin.from_frame(h)
            vertices=self.op@base
            boxes=scene.candidates(vertices,padding=.003)
            distance,_=scene.closest(vertices,boxes)
            ids=np.flatnonzero(distance<.003)
            triangles=quad_triangles(self.faces)
            witnesses={box:self.op[triangles[ids].ravel()] for box,ids in
                       scene.triangle_contacts(vertices,triangles)}
            pairs=self.self_pairs.setdefault(float(t),SkinPairConstraints(
                self.op,self.faces,0.,mode='complete_interior'))
            # Reuse only complete audits of this exact path/time. Zero full
            # crossings means no optimization witness to discover; it does not
            # waive the independent audit of the next candidate.
            record=audited.get(float(t))
            if record is None or record['self_intersections']:
                pairs.update(vertices)
            pairs.build()
            self.envelopes[float(t)]=(scene,boxes,self.op[ids],witnesses)
            self.cached_frames[float(t)]=frame
            self.footprints[float(t)]=[]
            for depth,sign in ((.901,-1.),(1.,1.)):
                contact_scene=scene_from_animation(self.source,
                    dict(frame,keys={**frame['keys'],'44':depth}),music_desk=True)
                self.footprints[float(t)].append((FiniteSkinFootprint(contact_scene,44,
                    edge_margin=.000002),sign))

    def evaluate(self,t,q,include_hold=True):
        frame=self.cached_frames[t]
        hand=hand_from_vector(self.rig,frame['hands']['L'],q)
        base=self.skin.from_frame(hand)
        # One minimum per group keeps fixed shape across different physical times.
        scene,boxes,stencil,witnesses=self.envelopes[t]
        distance,_=scene.closest(stencil@base,boxes)
        instrument=float(distance.min())*1000. if len(distance) else 1.
        for box,rows in witnesses.items():
            triangle=(rows@base).reshape(-1,3,3)
            local=(triangle-scene.origins[box])@scene.rotations[box]
            instrument=min(instrument,float(triangle_box_margin(
                local,scene.lower[box],scene.upper[box]).min())*1000.)
        gaps=np.zeros(4)
        if include_hold:
            points=np.asarray(self.distal_operator@base)
            gaps=[]
            for footprint,sign in self.footprints[t]:
                for tris in self.diags:
                    gap=footprint.minimum(points,tris)
                    gaps.append(-100. if gap is None else sign*gap*1000.)
        pairs=self.self_pairs[t].evaluate(base)*1000.
        # A single minimum is a local nonsmooth optimizer witness, never proof.
        self_slack=float(pairs.min()) if len(pairs) else 1.
        return np.r_[instrument,gaps,self_slack]

    def __call__(self,t,q):
        return self.evaluate(t,q)

    def jacobian(self,t,q):
        base=self(t,q);eps=1e-6
        matrix=np.zeros((len(base),len(q)))
        for j in range(len(q)):
            perturbed=q.copy();perturbed[j]+=eps
            full=j>=16
            value=self.evaluate(t,perturbed,include_hold=full)
            matrix[[0,-1],j]=(value[[0,-1]]-base[[0,-1]])/eps
            if full:matrix[1:5,j]=(value[1:5]-base[1:5])/eps
        return matrix


def energies(path):
    knots=np.unique(path.knots)
    nodes,weights=np.polynomial.legendre.leggauss(4)
    grid=np.concatenate([a+(nodes+1)*(b-a)/2 for a,b in zip(knots[:-1],knots[1:])])
    w=np.concatenate([weights*(b-a)/2 for a,b in zip(knots[:-1],knots[1:])])
    result={}
    for order,name in ((1,'speed'),(2,'acceleration'),(3,'jerk')):
        derivative=np.rad2deg(path.at(grid,order))
        result[name+'_rms_deg_s'+str(order)]=float(np.sqrt(np.sum(w[:,None]*derivative**2)/
                                                        ((path.end-path.begin)*derivative.shape[1])))
    return result


def audit(source,rig,restored,path):
    global AUDIT_STATE
    tasks=[]
    for i in sites():
        for u in ((0.,.125,.25,.375,.5,.625,.75,.875) if i<70 else (0.,)):
            tasks.append((i,u,float(source['frames'][i]['t'])+u/24.))
    AUDIT_STATE=(source,rig,restored,path)
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing
    with ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('fork')) as pool:
        return list(pool.map(audit_task,tasks))


AUDIT_STATE=None


def audit_task(task):
    source,rig,restored,path=AUDIT_STATE
    i,u,t=task
    frame=at(source,rig,restored,path,t)
    frame,record=paired_evaluate(source,frame,'L')
    print('INDEPENDENT_SITE',i,u,record['geometric_and_duty_pass'],flush=True)
    return dict(site=i,fraction=u,t=t,**record)


def run():
    source=json.loads(SOURCE.read_text());rig=HandRig('L');restored=seeds(source)
    times=np.array([source['frames'][i]['t'] for i in sites()])
    values=np.array([joint_vector(rig,restored[i]['hands']['L']) for i in sites()])
    if not FOLDER_OUT.exists():FOLDER_OUT.mkdir(parents=True)
    publish(FOLDER_OUT/'PROTOCOL.json',dict(schema='total-contact-spline-trial/v1',status='reported',
        source=str(SOURCE.relative_to(ROOT)),source_sha256=sha(SOURCE),hand_scale=.7284,
        frame_sites=sites(),source_seconds=times.tolist(),trust_degrees=1.,
        optimizer_collocation_fractions=[0.,.25,.5,.75],independent_fractions=[0.,.125,.25,.375,.5,.625,.75,.875],
        duration_seconds=float(times[-1]-times[0]),derivative_weights=[1.,.1,.01],
        primary='material_constrained total 20-native-joint cubic; unconstrained is a matched ablation',
        invariants=['normal hand scale','original score/ledger','original physical clock',
                    'source root rotations/positions/elbows/body','unchanged right hand','exact accepted endpoint joint positions'],
        boundary_note='Accepted endpoint poses are not original source poses; no external source join claim',
        output_evaluator='ContactJointSpline, not display-frame interpolation',
        exclusions=['external entry/exit feasibility','continuous collision','force','comfort','human style judgement'],
        seed_sha256={str(i):sha(OUT/'bass_scope/accepted_static.frame.json' if i==67 else FOLDER/f'site{i}.frame.json') for i in sites()},
        code_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'blockout/rig/contact_spline.py']},
        performance_accepted=False,default_changed=False))
    ct=np.array([t+u/24. for t in times[:-1] for u in (0.,.25,.5,.75)]+[times[-1]])
    common=dict(deviation_rad=np.deg2rad(1.),collocation_times=ct,iterations=180)
    tick=time.monotonic()
    unconstrained,report=fit_contact_spline(times,values,rig.lo,rig.hi,**common)
    publish(FOLDER_OUT/'unconstrained.PATH.json',unconstrained.descriptor())
    resume=sys.argv[1:] == ['--resume-audit']
    previous=ROOT/'artifacts/realism/contact_total_spline_20261014_v3/unconstrained.AUDIT.json'
    if resume:
        prior=json.loads(previous.read_text())
        prior_path=ContactJointSpline.from_descriptor(json.loads(previous.with_name('unconstrained.PATH.json').read_text()))
        prior_protocol=json.loads(previous.with_name('PROTOCOL.json').read_text())
        if (prior_protocol['source_sha256']!=sha(SOURCE) or
                not np.array_equal(prior_path.knots,unconstrained.knots) or
                not np.array_equal(prior_path.coefficients,unconstrained.coefficients)):
            raise ValueError('Resume requires exact original source and exact total spline')
        records=prior['records']
    else:
        records=audit(source,rig,restored,unconstrained)
    publish(FOLDER_OUT/'unconstrained.AUDIT.json',dict(status='reported',optimization=report,
        energy=energies(unconstrained),seconds=time.monotonic()-tick,records=records,
        geometry_and_duty_passes=sum(r['geometric_and_duty_pass'] for r in records),sites=len(records),performance_accepted=False))
    print('unconstrained',len(records),sum(r['geometric_and_duty_pass'] for r in records),energies(unconstrained),flush=True)
    slacks=MaterialSlacks(source,rig,restored);slacks.configure(unconstrained,ct,records)
    initial=unconstrained
    for round in range(3):
        tick=time.monotonic()
        try:
            iteration=[0]
            def progress(objective,minimum):
                iteration[0]+=1
                if iteration[0]%5==0:
                    print('SOLVER_PROGRESS',round,iteration[0],objective,minimum,flush=True)
            path,report=fit_contact_spline(times,values,rig.lo,rig.hi,slacks=slacks,
                initial_path=initial,progress=progress,**common)
        except ValueError as error:
            publish(FOLDER_OUT/f'constrained{round}.REJECTED.json',dict(status='failed',error=str(error),seconds=time.monotonic()-tick,performance_accepted=False))
            print('REJECTED',error,flush=True);return
        publish(FOLDER_OUT/f'constrained{round}.PATH.json',path.descriptor())
        records=audit(source,rig,restored,path)
        passes=sum(r['geometric_and_duty_pass'] for r in records)
        publish(FOLDER_OUT/f'constrained{round}.AUDIT.json',dict(status='reported',optimization=report,
            energy=energies(path),seconds=time.monotonic()-tick,records=records,
            geometry_and_duty_passes=passes,sites=len(records),performance_accepted=False))
        print('constrained',round,len(records),passes,energies(path),flush=True)
        if passes==len(records):
            AUDIT_STATE=(source,rig,restored,path)
            # Display source is emitted only after independent dense geometry;
            # its sampled commands are not the authoritative path evaluator.
            native_frames=[skin_command(source,at(source,rig,restored,path,float(t)),'L')[0]
                           for t in np.linspace(times[0],times[-1],61)]
            display=copy.deepcopy(source);display.pop('qa',None)
            display['frames']=native_frames;display['fps']=240.
            display['review_scope']=dict(status='reported',performance_accepted=False,
                evaluator='constrained PATH.json is authoritative; frames are a display sample',
                full_skin_motion_C2=False,external_joins_accepted=False)
            display['display_sampling_only']=True;display['source_physical_duration_seconds']=float(times[-1]-times[0])
            publish(FOLDER_OUT/'candidate.anim.json',display)
            return
        failed_times=[r['t'] for r in records if not r['geometric_and_duty_pass']]
        ct=np.unique(np.r_[ct,failed_times])
        common['collocation_times']=ct
        slacks.configure(path,ct,records)
        initial=path

if __name__=='__main__':run()
