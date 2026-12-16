"""Matched endpoint-only / interior-collocation original-duty window experiment.

All native poses in a short window are solved simultaneously.  Contact-derived
key motion at interior times is NOT assumed to be linear key-command blending.
Free hinge coordinates are optimizer aids: independent skin-derived action,
both diagonals and complete surfaces determine the actual reported outcome.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
from scipy.optimize import least_squares, minimize
from concurrent.futures import ProcessPoolExecutor

from blockout.rig.contact_window import ContactWindow, collocation_sites, translation_differences
from blockout.rig.hand import HandRig
from blockout.rig.motion import rotation_angle
from blockout.rig.skin_envelope import ExposedTopEnvelope
from blockout.rig.skin_pair_constraints import SkinPairConstraints
from blockout.skin import Skin
from blockout.skin_action import skin_key_action
from blockout.skin_contacts import triangle_key_support
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation, triangle_box_margin
from blockout.mesh_self import quad_self_intersections
from lab.skin_action_trial import original_duties, original_releases
from lab.skin_audit import hand_audit, quad_triangles
from lab.skin_action_motion import metrics
from lab.contact_feasibility_trial import save, sha


def site_witness(task):
    """Full faces, not only active constraint stencils; independently parallel."""
    j,vertices,faces,animation,frame=task
    scene=scene_from_animation(animation,frame,music_desk=True)
    triangles=quad_triangles(faces)
    contacts=scene.triangle_contacts(vertices,triangles)
    pairs=SkinPairConstraints(None,faces,1e-5,'complete_interior')
    audit=pairs.update(vertices)
    return (j,[(int(box),int(ti)) for box,ids in contacts for ti in ids],
            pairs.pairs,pairs.incident,pairs.margins,audit['unexpected_surface_intersections'],
            audit['surface_intersection_clear'])


class WindowProblem:
    def __init__(self, source, initial, indices, side, substeps, interior, jerk_weight, workers=4):
        self.source, self.animation = source, initial
        self.indices, self.side = indices, side
        self.rig, self.skin = HandRig(side), Skin(side, scale=.7284)
        self.operator, self.faces = catmull_clark(len(self.skin.vertices), self.skin.faces, 2, limit=True)
        self.triangles = quad_triangles(self.faces)
        self.diagonals = [np.concatenate([self.faces[:,[0,1,2]],self.faces[:,[0,2,3]]]),
                          np.concatenate([self.faces[:,[0,1,3]],self.faces[:,[1,2,3]]])]
        weights = np.asarray(self.operator @ self.skin.weights)
        self.distal = {f:np.flatnonzero(weights[:,self.skin.bone_index[f'finger{f}-3']]>.2)
                       for f in range(1,6)}
        self.local_triangles = {}
        for digit, ids in self.distal.items():
            mapping = np.full(len(weights),-1,dtype=int); mapping[ids]=np.arange(len(ids))
            self.local_triangles[digit] = mapping[np.concatenate([
                t[np.isin(t,ids).all(axis=1)] for t in self.diagonals])]
        frames = [initial['frames'][i] for i in indices]
        # Keep first two and last poses fixed: no arbitrary smoothness history.
        self.window = ContactWindow(self.rig, frames, side, list(range(2,len(frames)-1)))
        self.sites = collocation_sites(len(frames),substeps)
        self.selected = [j for j,(_,fraction) in enumerate(self.sites) if interior or fraction==0]
        self.jerk_weight = jerk_weight
        self.workers = workers
        self.roles, self.depth_slots, self.bounds = [], [], list(self.window.bounds)
        seed = list(self.window.seed)
        for j,(i,fraction) in enumerate(self.sites):
            frame = self.window.at(frames,i,fraction)
            duties = original_duties(source,frame,side)
            releases = original_releases(source,frame,side)
            if not duties+releases or any(not d['assigned'] for d in duties+releases):
                raise ValueError(f'Missing original-duty ownership at site {j}')
            self.roles.append((duties,releases))
            # Each sample has its own hinge state; neither a target nor this
            # state counts as actuation until independent skin inversion agrees.
            slots = {}
            pitches = {int(p) for p in frame['hands'][side]['assigned_keys'] if p is not None}
            for pitch in sorted(pitches):
                held = any(d['pitch']==pitch for d in duties)
                released = any(d['pitch']==pitch for d in releases)
                bounds = (.9,1.) if held else (0.,.1) if released else (0.,1.)
                if j in self.selected:
                    slots[pitch] = len(seed)
                    self.bounds.append(bounds)
                    seed.append(float(np.clip(frame['keys'].get(str(pitch),0.),*bounds)))
            self.depth_slots.append(slots)
        self.seed = np.array(seed)
        self.cache = {}
        self.active, self.boxes, self.triangle_pairs, self.self_pairs = {}, {}, {}, {}
        self.site_cache = {}
        self.constraint_cache = {}
        evaluated = self.evaluate(self.seed)
        for j in self.selected:
            _,_,base,vertices,scene = evaluated['sites'][j]
            distance,_ = scene.closest(vertices)
            self.active[j] = set(np.flatnonzero(distance<.002).tolist())
            for duty in self.roles[j][0]:
                self.active[j].update(self.distal[duty['digit']].tolist())
            self.boxes[j] = scene.candidates(vertices,padding=.04)
            self.triangle_pairs[j] = set()
            self.self_pairs[j] = SkinPairConstraints(self.operator,self.faces,1e-5,'complete_interior')
        self.update_witnesses(self.seed)

    def evaluate(self,z):
        if 'z' in self.cache and np.array_equal(z,self.cache['z']):
            return self.cache
        native = self.window.decode(z[:len(self.window.seed)])
        sites = []
        for j,(i,fraction) in enumerate(self.sites):
            # A perturbed variable affects one node and adjacent intervals, not
            # every collocation site. Cache only immutable decoded states.
            key = (json.dumps(native[i]['hands'][self.side],sort_keys=True),
                   json.dumps(native[i+1]['hands'][self.side],sort_keys=True) if fraction else '',
                   tuple(float(z[k]) for k in self.depth_slots[j].values()))
            previous=self.site_cache.get(j)
            if previous is not None and previous[0]==key:
                sites.append(previous[1]);continue
            frame = copy.deepcopy(self.window.at(native,i,fraction))
            frame['keys'].update({str(p):float(z[k]) for p,k in self.depth_slots[j].items()})
            hand = frame['hands'][self.side]
            # Endpoint control pays for exactly its own constraint sites, not
            # meshes/scenes it never uses. Independent audit evaluates all sites.
            base = self.skin.from_frame(hand) if j in self.selected else None
            vertices = np.asarray(self.operator @ base) if base is not None else None
            scene = scene_from_animation(self.animation,frame,music_desk=True) if base is not None else None
            value=(frame,hand,base,vertices,scene)
            self.site_cache[j]=(key,value)
            sites.append(value)
        self.cache = dict(z=z.copy(),native=native,sites=sites)
        return self.cache

    def update_witnesses(self,z):
        evaluated = self.evaluate(z)
        added = 0
        tasks=[(j,evaluated['sites'][j][3],self.faces,self.animation,evaluated['sites'][j][0]) for j in self.selected]
        if self.workers>1:
            with ProcessPoolExecutor(max_workers=self.workers) as pool:
                witnesses=list(pool.map(site_witness,tasks))
        else:
            witnesses=[site_witness(task) for task in tasks]
        found={row[0]:row[1:] for row in witnesses}
        for j in self.selected:
            _,_,base,vertices,scene = evaluated['sites'][j]
            distance,_ = scene.closest(vertices,self.boxes[j])
            self.active[j].update(np.flatnonzero(distance<.002).tolist())
            old = len(self.triangle_pairs[j]) + len(self.self_pairs[j].pairs)
            triangles,pairs,incident,margins,_,_=found[j]
            self.triangle_pairs[j].update(triangles)
            self.self_pairs[j].pairs.update(pairs)
            self.self_pairs[j].incident.update(incident)
            self.self_pairs[j].margins.update(margins)
            self.self_pairs[j].build()
            added += len(self.triangle_pairs[j])+len(self.self_pairs[j].pairs)-old
        self.stencils = {j:self.operator[sorted(self.active[j])] for j in self.selected}
        self.triangle_stencils = {j:{box:self.operator[self.triangles[[ti for b,ti in sorted(self.triangle_pairs[j]) if b==box]].ravel()]
            for box in sorted({b for b,_ in self.triangle_pairs[j]})} for j in self.selected}
        self.constraint_cache.clear()
        return added

    def constraints(self,z):
        evaluated = self.evaluate(z)
        slacks = []
        for j in self.selected:
            key=self.site_cache[j][0]
            if j in self.constraint_cache and self.constraint_cache[j][0]==key:
                slacks.append(self.constraint_cache[j][1]);continue
            local_slacks=[]
            frame,hand,base,vertices,scene = evaluated['sites'][j]
            distance,_ = scene.closest(self.stencils[j] @ base,self.boxes[j])
            # Original independent tolerance remains 10um; optimization starts
            # outside the solids, not with a deliberately penetrating target.
            local_slacks.append(distance*1000.)
            for box,stencil in self.triangle_stencils[j].items():
                geometry = (stencil @ base).reshape(-1,3,3)
                local = (geometry-scene.origins[box]) @ scene.rotations[box]
                local_slacks.append(triangle_box_margin(local,scene.lower[box],scene.upper[box])*1000.)
            local_slacks.append(self.self_pairs[j].evaluate(base)*1000.)
            for duty in self.roles[j][0]:
                # Rolling material-point selection, exact finite footprint.
                envelope = ExposedTopEnvelope(scene,duty['pitch'],normal_offset=.000002)
                local_slacks.append([1000.*envelope.support_slack(vertices[self.distal[duty['digit']]],radius=.000002)])
            x = np.r_[hand['root']['pos'],np.zeros(3),np.concatenate([
                [hand['angles'].get(b,{}).get(n,0.) for b,n,*_ in ch.dofs] for ch in self.rig.chains])]
            local_slacks.append(self.rig.finger_clearances(x,np.asarray(hand['root']['rot']))*1000.)
            value=np.concatenate([np.ravel(s) for s in local_slacks])
            self.constraint_cache[j]=(key,value)
            slacks.append(value)
        native = evaluated['native']
        dt = self.window.dt
        differences = translation_differences([f['hands'][self.side]['wrist'] for f in native],dt)
        slacks.append(1000*dt*(.5-np.linalg.norm(differences['velocity'],axis=1)))
        slacks.append(1000*dt**2*(10.-np.linalg.norm(differences['acceleration'],axis=1)))
        q = np.array([np.concatenate([[f['hands'][self.side]['angles'].get(b,{}).get(n,0.)
                       for b,n,*_ in ch.dofs] for ch in self.rig.chains]) for f in native])
        slacks.append((12.*dt-np.abs(np.diff(q,axis=0))).ravel()*50.)
        slacks.append([50.*(4.*dt-rotation_angle(a['hands'][self.side]['root']['rot'],b['hands'][self.side]['root']['rot']))
                       for a,b in zip(native,native[1:])])
        return np.concatenate([np.ravel(s) for s in slacks])

    def objective(self,z):
        native = self.evaluate(z)['native']
        differences = translation_differences([f['hands'][self.side]['wrist'] for f in native],self.window.dt)
        pose = z[:len(self.window.seed)].reshape(-1,self.window.width)
        prior = self.window.seed.reshape(pose.shape)
        return float(np.sum((pose[:,:3]/12.)**2)+np.sum((pose[:,3:6]/.12)**2)
            + .1*np.sum(((pose[:,6:]-prior[:,6:])/.3)**2)
            + self.jerk_weight*np.sum((differences['jerk']/50.)**2))

    def audit(self,z):
        evaluated = self.evaluate(z)
        if self.workers>1:
            with ProcessPoolExecutor(max_workers=self.workers) as pool:
                return self._audit_sites(evaluated,pool)
        return self._audit_sites(evaluated,None)

    def _audit_sites(self,evaluated,pool):
        tasks=[]
        for j,(frame,hand,base,vertices,_) in enumerate(evaluated['sites']):
            if vertices is None:
                vertices=np.asarray(self.operator@self.skin.from_frame(hand))
            tasks.append((j,vertices,self.faces,self.animation,frame))
        witnesses=list(pool.map(site_witness,tasks)) if pool is not None else [site_witness(t) for t in tasks]
        # Self collisions do not depend on key depths. Their full-face audit can
        # run in parallel while skin/hinge inversion below stays deterministic.
        self_counts={j:count for j,_,_,_,_,count,_ in witnesses}
        self_clear={j:clear for j,_,_,_,_,_,clear in witnesses}
        rows, achieved_frames = [], []
        for j,(frame,hand,base,vertices,_) in enumerate(evaluated['sites']):
            frame = copy.deepcopy(frame)
            if vertices is None:
                vertices = np.asarray(self.operator @ self.skin.from_frame(hand))
            # The complete mesh derives each assigned key's travel, not just
            # the depth proposal of the optimizer. Keep every rejection reason.
            actions = []
            proposed_depths=dict(frame['keys'])
            stable=False
            for _ in range(8):
                snapshot=dict(frame['keys'])
                next_depths={}
                actions=[]
                for digit,pitch in enumerate(hand['assigned_keys'],1):
                    if pitch is None:
                        continue
                    pitch=int(pitch)
                    def action_scene(depth,p=pitch):
                        state=dict(frame,keys={**snapshot,str(p):depth})
                        return scene_from_animation(self.animation,state,music_desk=True)
                    action=skin_key_action(vertices[self.distal[digit]],action_scene,pitch,
                                           triangles=self.local_triangles[digit])
                    next_depths[str(pitch)]=action.depth
                    actions.append(dict(digit=digit,pitch=pitch,depth=action.depth,reason=action.reason,
                        supported=bool(action.supported),proposed_depth=float(proposed_depths.get(str(pitch),0.))))
                frame['keys'].update(next_depths)
                if max((abs(d-snapshot.get(p,0.)) for p,d in next_depths.items()),default=0.)<1e-8:
                    stable=True;break
            scene = scene_from_animation(self.animation,frame,music_desk=True)
            instrument = hand_audit(vertices,self.triangles,scene)

            roles = []
            for role,duties in zip(('held','release'),self.roles[j]):
                for duty in duties:
                    action = next(a for a in actions if a['digit']==duty['digit'] and a['pitch']==duty['pitch'])
                    support = [triangle_key_support(vertices,t,self.distal[duty['digit']],duty['pitch'],scene)['supported']
                               for t in self.diagonals]
                    valid = ((action['supported'] and action['depth']>=.9 and all(support)) if role=='held'
                             else action['depth']<=.1 and action['reason'] in ('outside finite exposed top','released','rest contact','skin-derived contact'))
                    roles.append(dict(role=role,source_id=duty['source_id'],digit=duty['digit'],pitch=duty['pitch'],
                                      skin_depth=action['depth'],diagonal_support=support,fulfilled=bool(valid)))
            clear = bool(stable and instrument['instrument_clear'] and self_clear[j]
                         and all(r['fulfilled'] for r in roles)
                         and all(a['reason']!='overtravel below key stop' for a in actions))
            rows.append(dict(site=j,native_index=self.indices[self.sites[j][0]],fraction=self.sites[j][1],
                t=frame['t'],instrument=instrument,self_intersections=self_counts[j],
                self_surface_clear=self_clear[j],hinge_fixed_point_stable=stable,
                obligations=roles,actions=actions,sampled_action_clear=clear))
            achieved_frames.append(frame)
        return rows,achieved_frames


def summary(rows):
    return dict(samples=len(rows),clear=sum(r['sampled_action_clear'] for r in rows),
        maximum_instrument_penetration_mm=max(r['instrument']['maximum_penetration_mm'] for r in rows),
        maximum_self_intersections=max(r['self_intersections'] for r in rows),
        held_fulfilled=sum(d['fulfilled'] for r in rows for d in r['obligations'] if d['role']=='held'),
        held_total=sum(d['role']=='held' for r in rows for d in r['obligations']),
        released_fulfilled=sum(d['fulfilled'] for r in rows for d in r['obligations'] if d['role']=='release'),
        release_total=sum(d['role']=='release' for r in rows for d in r['obligations']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--initial',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--frames',default='40,41,42,43,44,45')
    parser.add_argument('--side',choices=['L','R'],default='R')
    parser.add_argument('--interior',action='store_true')
    parser.add_argument('--substeps',type=int,default=4)
    parser.add_argument('--iterations',type=int,default=60)
    parser.add_argument('--passes',type=int,default=4)
    parser.add_argument('--feasibility-iterations',type=int,default=30)
    parser.add_argument('--jerk-weight',type=float,default=.2)
    parser.add_argument('--workers',type=int,default=4)
    args = parser.parse_args()
    if min(args.iterations,args.passes,args.feasibility_iterations,args.workers)<1 or args.workers>4 or args.jerk_weight<0 or not np.isfinite(args.jerk_weight):
        raise ValueError('Positive fixed compute budgets and finite nonnegative jerk weight required')
    args.source,args.initial,args.out = args.source.resolve(),args.initial.resolve(),args.out.resolve()
    source,initial = json.loads(args.source.read_text()),json.loads(args.initial.read_text())
    for key in ('hand_scale','start','speed','fps','keyboard','key_action_ledger'):
        if source.get(key)!=initial.get(key):
            raise ValueError(f'Original anatomy, time or score changed: {key}')
    if source['hand_scale']!=.7284:
        raise ValueError('Normal-size anatomy is mandatory')
    indices = [int(x) for x in args.frames.split(',')]
    if len(indices)<4 or any(b!=a+1 for a,b in zip(indices,indices[1:])):
        raise ValueError('A consecutive native window of at least four poses required')
    args.out.mkdir(parents=True,exist_ok=False)
    manifest = dict(schema='piano-contact-window/v1',status='reported',source=str(args.source.relative_to(ROOT)),
        source_sha256=sha(args.source),initial=str(args.initial.relative_to(ROOT)),initial_sha256=sha(args.initial),
        frames=indices,side=args.side,substeps=args.substeps,interior_constraints=args.interior,
        iterations=args.iterations,passes=args.passes,feasibility_iterations=args.feasibility_iterations,
        jerk_weight=args.jerk_weight,workers=args.workers,first_two_and_last_pose_fixed=True,
        skin_derived_interior_key_motion=True,minimum_depth=.9,maximum_release_depth=.1,
        baseline_identity='unchanged initial hand path; independently skin-derived hinges, not original commands',
        code_sha256={str(p.relative_to(ROOT)):sha(p) for p in [
            Path(__file__),ROOT/'lab/skin_action_trial.py',ROOT/'lab/skin_audit.py',ROOT/'lab/skin_action_motion.py',
            *list((ROOT/'blockout').rglob('*.py')),*list((ROOT/'blockout/rig').glob('*.json')),
            *list((ROOT/'blockout/hand_model').glob('*.json')),*list((ROOT/'blockout/hand_model').glob('*.npz'))]})
    save(args.out/'manifest.json',manifest)
    for name in manifest['code_sha256']:
        path = ROOT/name
        destination = args.out/'source_snapshot'/name
        destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_bytes(path.read_bytes())
    problem = WindowProblem(source,initial,indices,args.side,args.substeps,args.interior,args.jerk_weight,args.workers)
    z = problem.seed.copy()
    baseline,_ = problem.audit(z)
    # This is the same *hand path* with contact-derived hinges, not untouched
    # serialized source commands. No clipped proposal counts as an achieved key.
    save(args.out/'baseline_audit.json',dict(identity='unchanged initial hand path; independently skin-derived hinges',summary=summary(baseline),records=baseline))
    print('BASELINE_ACTION_AUDIT '+json.dumps(summary(baseline)),flush=True)
    lower,upper = np.array(problem.bounds).T
    history = []
    started = time.monotonic()
    for outer in range(args.passes):
        seed_minimum = float(problem.constraints(z).min())
        feasibility = least_squares(lambda x:np.minimum(problem.constraints(x),0.),z,
            bounds=(lower,upper),max_nfev=args.feasibility_iterations,
            x_scale=np.r_[np.tile(np.r_[np.full(3,12.),np.full(3,.12),np.full(len(problem.window.joints),.3)],len(problem.window.free_frames)),
                          np.ones(len(z)-len(problem.window.seed))],
            ftol=1e-9,xtol=1e-9,gtol=1e-9)
        seed = feasibility.x
        solution = minimize(problem.objective,seed,method='SLSQP',bounds=problem.bounds,
            constraints=[dict(type='ineq',fun=problem.constraints)],
            options=dict(maxiter=args.iterations,ftol=1e-8,eps=1e-6))
        numerical = np.clip(solution.x,lower,upper)
        if not np.isfinite(numerical).all() or problem.constraints(numerical).min()<problem.constraints(seed).min()-1e-6:
            numerical=seed
        z=numerical
        added=problem.update_witnesses(z)
        row=dict(outer=outer,initial_minimum_slack_mm=seed_minimum,
            final_minimum_slack_mm=float(problem.constraints(z).min()),
            slsqp_success=bool(solution.success),message=str(solution.message),
            objective=problem.objective(z),new_witnesses=added,elapsed_seconds=time.monotonic()-started)
        history.append(row);print(json.dumps(row),flush=True)
        save(args.out/f'pass{outer}.json',dict(**row,coordinates=z.tolist()))
        if row['final_minimum_slack_mm']>=-1e-5 and added==0:
            break
    rows,frames = problem.audit(z)
    native=[r for r in rows if r['fraction']==0]
    interior=[r for r in rows if r['fraction']!=0]
    # Export exactly the declared anatomical path at its real collocation times,
    # not repeats/slow motion. These are diagnostics even if every sample clears.
    animation=copy.deepcopy(initial)
    animation['frames']=sorted(frames,key=lambda f:f['t'])
    animation['fps']=source['fps']*args.substeps
    animation['contact_window_diagnostic']=dict(performance_accepted=False,rig_promoted=False,
        source_indices=indices,original_native_fps=source['fps'],interior_keys='skin-derived hinge')
    save(args.out/'diagnostic.anim.json',animation)
    report=dict(**manifest,history=history,coordinates=z.tolist(),baseline=summary(baseline),
        native=summary(native),interior=summary(interior),records=rows,
        baseline_motion=metrics([initial['frames'][i]['hands'][args.side] for i in indices],source['fps']),
        candidate_motion=metrics([problem.evaluate(z)['native'][i]['hands'][args.side] for i in range(len(indices))],source['fps']),
        seconds=time.monotonic()-started,continuous_time_certified=False,force_or_comfort_validated=False,
        interhand_audited=False,performance_accepted=False,rig_promoted=False)
    save(args.out/'report.json',report)
    print(json.dumps({k:report[k] for k in ('baseline','native','interior','baseline_motion','candidate_motion','seconds')},indent=2))
    print('SAMPLED_WINDOW_CLEAR' if all(r['sampled_action_clear'] for r in rows) else 'SAMPLED_WINDOW_FAILED')
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')


if __name__=='__main__':
    main()
