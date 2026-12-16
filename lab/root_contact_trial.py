"""Controlled actual-skin contact/root experiment; no physical-play acceptance.

Ideal source-plan key commands are boundary conditions, not proof of actuation.
Compare fixed-root versus chronologically bounded root transport, on identical
points/targets and unedited source holds. Independent dense audits are separate.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
os.environ['PIANO_OVR'] = json.dumps(dict(PRESS_AXES=[20.,1.,20.],
    PRESS_AXES_BLACK=[20.,20.,20.], REPAIR_ITERS=2, PRESS_OVERSHOOT=.003,
    REACH_SPLIT=True, FINGER_CONTINUITY=True, FREE_CONTROL=False,
    WRIST_CARRY=False, NO_HAND_CROSS=False, COMPACT_HANDS=False,
    SOLVED_FREE_CARRY=False, SOLVED_CARRY_FIXED_WRIST=False, CONTACT_FIRST_CARRY=False))

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blockout import piano
from blockout.contact import key_depth, on_key
from blockout.control_exercises import exercise, compile_exercise
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import continuous_elbow
from blockout.rig.skin_pad import RenderedPadModel, select_rendered_pads
from blockout.rig.skin_envelope import RenderedContactEnvelope
from blockout.rig.contact_placement import surface_target
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.skin_contacts import KeyTop, triangle_key_support
from lab.skin_audit import quad_triangles, hand_audit
from blockout.mesh_self import quad_self_intersections


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')


def pose(rig, hand):
    return np.r_[hand['root']['pos'], np.zeros(3), np.concatenate([
        [hand['angles'].get(b,{}).get(n,0.) for b,n,*_ in ch.dofs] for ch in rig.chains])]


def encode(rig, x, reference, old, shoulder, elbow_reference):
    result = copy.deepcopy(old)
    rr, pos, points = rig.points(x, reference)
    result['root']['rot'], result['root']['pos'] = rr.tolist(), pos.tolist()
    result['wrist'] = pos.tolist()
    result['angles'] = rig.angles(x)
    result['fingers'] = np.asarray(points).tolist()
    result['pads'] = [p.tolist() for p in rig.effectors(points,rig._rots)]
    result['elbow'] = continuous_elbow(shoulder,pos,elbow_reference).tolist()
    return result


class SparseSkinEnvironment:
    """Fixed sampled production limit-surface points, no fabricated radii.

    This is a sparse optimization penalty, not the independent dense clearance
    verifier. Mixed arm weights and the changing two-bone elbow are retained.
    """
    def __init__(self, skin, operator, ids, rig, reference, elbow, shoulder, scene):
        rows = operator[ids]
        self.weights = np.asarray(rows @ skin.weights)
        self.local = np.asarray(rows @ skin.weighted_local.reshape(len(skin.vertices),-1))
        self.local = self.local.reshape(len(ids),len(skin.names),3)
        self.skin,self.rig,self.reference = skin,rig,reference
        self.elbow,self.shoulder,self.scene = elbow,shoulder,scene

    def __call__(self, samples, rotation, position):
        # HandRig calls env directly after FK; recover the joint rotations from
        # the stored chain matrices, without a second approximate skin model.
        x = self.current
        elbow = continuous_elbow(self.shoulder,position,self.elbow)
        mats = self.skin.transforms(rotation,position,self.rig.angles(x),elbow)
        vertices = (np.einsum('bij,nbj->ni',mats[:,:3,:3],self.local)
                    + self.weights @ mats[:,:3,3])
        distance,_ = self.scene.closest(vertices)
        return np.minimum(distance,0.)


class TrialHand(HandRig):
    def residuals(self,x,ref_rot,ref_pos,targets,weights,env,forearm,W,x_last=None):
        if isinstance(env,SparseSkinEnvironment):
            env.current = x
        return super().residuals(x,ref_rot,ref_pos,targets,weights,env,forearm,W,x_last)


def metrics(animation, frame, side, skin, op, faces, duties, dense=False):
    hand = frame['hands'][side]
    vertices = np.asarray(op @ skin.from_frame(hand))
    scene = scene_from_animation(animation,frame,music_desk=True)
    all_weights = np.asarray(op @ skin.weights)
    keyboard = {k['pitch']:k for k in animation['keyboard']}
    triangulations = [np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
                      np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
    rows=[]
    for event in duties:
        if not event['start']+.04 <= frame['t'] < event['end']-.02:
            continue
        digit = event['suggested_finger']-1
        pitch = event['pitch']
        indices = np.flatnonzero(all_weights[:,skin.bone_index[f'finger{digit+1}-3']] > .2)
        gaps=[]
        for box,spec in enumerate(scene.specs):
            if spec.pitch != pitch:continue
            local=(vertices[indices]-scene.origins[box]) @ scene.rotations[box]
            footprint=np.all((local[:,:2]>=scene.lower[box,:2]) & (local[:,:2]<=scene.upper[box,:2]),axis=1)
            gaps.extend(np.abs(local[footprint,2]-scene.upper[box,2])*1000.)
        nearest=None if not gaps else float(min(gaps))
        support=[triangle_key_support(vertices,tr,indices,pitch,scene)['supported']
                 for tr in triangulations]
        pad=np.asarray(hand['pads'][digit])
        rows.append(dict(source_id=event['source_id'],role=event['role'],finger=digit+1,pitch=pitch,
            assigned=hand['assigned_keys'][digit]==pitch,
            triangle_supported_both=all(support),diagonal_support=support,
            nearest_footprint_gap_mm=nearest,
            proxy_on_finite_key=on_key(pitch,pad,keyboard),
            proxy_depth=float(key_depth(pitch,pad,keyboard,piano.KEY_TRAVEL)),
            key_command=float(frame['keys'].get(str(pitch),0.))))
    distance,nearest=scene.closest(vertices,scene.candidates(vertices,padding=.003))
    result=dict(time=frame['t'],duties=rows,
                vertex_penetration_mm=float(max(0.,-distance.min())*1000.))
    if dense:
        result['instrument']=hand_audit(vertices,quad_triangles(faces),scene)
        mesh=quad_self_intersections(vertices,faces)
        result['self_mesh']={k:v for k,v in mesh.items() if k!='pairs'}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--duties',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--side',choices=['L','R'],default='R')
    p.add_argument('--mode',choices=['static','fixed','transport'],default='static')
    p.add_argument('--kind',default='hold_low_move')
    p.add_argument('--frames',default='18,27,33,51,57,75,87')
    p.add_argument('--iters',type=int,default=20)
    p.add_argument('--dense',action='store_true')
    p.add_argument('--envelope',action='store_true',help='Opt-in rolling distal envelope, not a clearance certificate')
    args=p.parse_args()
    args.source=args.source.resolve();args.duties=args.duties.resolve();args.out=args.out.resolve()
    if not 1 <= args.iters <= 100:
        raise ValueError('Declared iteration cap must be 1..100')
    animation=json.loads(args.source.read_text()); duty_doc=json.loads(args.duties.read_text())
    if animation['hand_scale'] != .7284 or not duty_doc['allocation']['suggested_fingering_matches']:
        raise ValueError('Normal size and exact requested exercise duties required')
    events=duty_doc['events'];probe=exercise(args.kind,args.side)
    if any([e[k] for k in ('start','end','pitch','suggested_finger')] !=
           [b[k] for k in ('start','end','pitch','suggested_finger')]
           for e,b in zip(events,probe['events'])) or len(events)!=len(probe['events']):
        raise ValueError('Frozen exercise duties disagree with regenerated input')
    score,allocation=compile_exercise(probe)
    plan=piano.prepare_plan(compiled_score=score,fps=animation['fps'],start=0.,dur=probe['duration'],schedule=(),seed=0)
    rig=TrialHand(args.side);skin=Skin(args.side,scale=.7284)
    op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    dense_weights=np.asarray(op @ skin.weights)
    # Every third local distal vertex plus distributed palm/wrist/arm samples.
    ids=np.unique(np.r_[np.arange(0,op.shape[0],31),*[
        np.flatnonzero(dense_weights[:,skin.bone_index[f'finger{f}-3']]>.2)[::5] for f in range(1,6)]])
    start=time.monotonic();records=[];output=copy.deepcopy(animation)
    sample_ids=[int(i) for i in args.frames.split(',')]
    source_identity=dict(animation=str(args.source.relative_to(ROOT)),animation_sha256=sha(args.source),
                         duties=str(args.duties.relative_to(ROOT)),duties_sha256=sha(args.duties))
    code_files=[Path(__file__),ROOT/'lab/skin_audit.py',
        ROOT/'lab/references/root_contact_20261013/PROTOCOL.md',
        ROOT/'lab/references/root_contact_20261013/EXECUTION_V3.md',
        ROOT/'lab/references/root_contact_20261013/challenge12.json',
        ROOT/'blockout/hand_model/skin_bind.npz',ROOT/'blockout/hand_model/skeleton.json',
        *list((ROOT/'blockout').rglob('*.py')),*list((ROOT/'blockout/rig').glob('*.json'))]
    dump(args.out/'manifest.json',dict(schema='piano-root-contact-manifest/v1',source=source_identity,
        mode=args.mode,iterations=args.iters,envelope=args.envelope,
        envelope_normal_gain=150. if args.envelope else None,
        envelope_column_gain=150. if args.envelope else None,
        envelope_proxy_gain=2. if args.envelope else None,
        source_frames=sample_ids if args.mode=='static' else 'all',
        code_sha256={str(p.relative_to(ROOT)):sha(p) for p in sorted(set(code_files))},
        performance_accepted=False))
    if args.mode=='static':
        objectives=('skin_envelope',) if args.envelope else ('proxy_axes','proxy_iso','skin_iso')
        tasks=[(i,objective,root) for i in sample_ids for objective in objectives
               for root in ('fixed','translation')]
    else:
        tasks=[(i,'skin_envelope' if args.envelope else 'skin_iso',args.mode) for i in range(len(animation['frames']))]
    last=prior=None;models={};selected_metadata={}
    reference=np.asarray(animation['frames'][0]['hands'][args.side]['root']['rot'])
    for i,objective,root_mode in tasks:
        frame=copy.deepcopy(animation['frames'][i]);old=frame['hands'][args.side]
        base=pose(rig,old);ref=np.asarray(old['root']['rot']) if args.mode=='static' else reference
        if args.mode!='static':
            from scipy.spatial.transform import Rotation
            base[3:6]=Rotation.from_matrix(np.asarray(old['root']['rot']) @ ref.T).as_rotvec()
        targets,depths=piano._frame_targets(plan.hands,plan.first_visible+i)
        frame['keys']={str(k):float(v) for k,v in depths.items() if v>0.}
        pitches=old['assigned_keys'];shoulder=np.asarray(frame['body']['shoulders'][args.side])
        elbow=np.asarray(old['elbow']);scene=scene_from_animation(animation,frame,music_desk=True)
        target=[np.asarray(t).copy() if t is not None else None for t in targets[args.side]]
        active=np.asarray(old['activation']);weights=[np.zeros(3) for _ in range(5)]
        model=None;selection=[]
        selected=[pitch if pitch is not None else None for pitch in pitches]
        if objective=='skin_iso':
            # Selection is fixed per source pitch/digit, not a jumping residual.
            if args.mode=='static':
                model,selection,_,_=select_rendered_pads(rig,old,scene,selected,shoulder=shoulder)
            else:
                for digit,pitch in enumerate(selected):
                    if pitch is None:continue
                    key=(digit,pitch)
                    if key not in models:
                        picks=[None]*5;picks[digit]=pitch
                        m,meta,_,_=select_rendered_pads(rig,old,scene,picks,shoulder=shoulder)
                        models[key]=m.selections[digit];selected_metadata[key]=meta[0]
                indices=[None if pitch is None else models[(digit,pitch)] for digit,pitch in enumerate(selected)]
                model=RenderedPadModel(skin,op,indices,elbow,shoulder)
                selection=[selected_metadata[(digit,pitch)] for digit,pitch in enumerate(selected) if pitch is not None]
        lifts=np.zeros(5)
        for digit,pitch in enumerate(pitches):
            if pitch is None:
                # Non-striking digits remain free to follow the rest prior, not
                # forced to an anatomically dubious calibrated float proxy.
                target[digit]=None;continue
            box,surface=surface_target(target[digit],pitch,scene)
            lift=max(0.,float(target[digit][2]-surface[2]))
            lifts[digit]=lift
            target[digit]=surface+scene.rotations[box,:,2]*(.00005+lift)
            gain=30.*max(.08,float(active[digit]))
            weights[digit]=gain*np.array([1.,.05,1.]) if objective=='proxy_axes' else np.full(3,gain)
            if args.envelope:
                # Approximate pad: weak tangential prior only. Actual distal
                # skin determines vertical support, never a frozen vertex.
                weights[digit]=np.array([2.,2.,0.])
        seed=base if last is None or args.mode=='static' else last.copy()
        W=dict(comfort=2e-5,couple=5e-5,root_pos=.05,root_rot=.0002,
               self_collision=10.,self_priority=False,self_gap=.001,
               env=100.,activation=active,skin_pad_model=model,
               root_rotation_bounds=np.stack([base[3:6],base[3:6]]),
               root_bounds=np.stack([base[:3]-.05,base[:3]+.05]))
        if args.envelope:
            envelope=RenderedContactEnvelope(skin,op,scene,pitches,elbow,shoulder,lifts=lifts)
            W.update(skin_contact_envelope=envelope,
                     skin_envelope_gains=150.*np.maximum(.08,active),
                     skin_envelope_clearance_gain=150.)
        fixed=root_mode=='fixed'
        if fixed:
            seed=seed.copy();seed[:6]=base[:6]
        if args.mode!='static' and last is not None:
            W.update(dt=1./animation['fps'],motion_last=last,max_joint_speed=12.)
            if not fixed:
                W.update(max_wrist_speed=.5)
                if prior is not None:W.update(motion_prior=prior,max_wrist_acceleration=10.)
        environment=SparseSkinEnvironment(skin,op,ids,rig,ref,elbow,shoulder,scene)
        error=None
        try:
            solved,_,misses=rig.solve(ref,base[:3],target,weights,prev=seed,env=environment,
                forearm=None,iters=args.iters,W=W,last=last,fix_root=fixed)
        except ValueError as exc:
            error=str(exc)
            # Fail closed with a chronological pose, rather than manufacturing a
            # source-frame teleport. This still counts as an unsolved obligation.
            solved=seed.copy()
        frame['hands'][args.side]=encode(rig,solved,ref,old,shoulder,elbow)
        frame['body']['elbows'][args.side]=frame['hands'][args.side]['elbow']
        row=metrics(animation,frame,args.side,skin,op,faces,events,dense=args.dense and i in sample_ids)
        row.update(frame=i,objective=objective,root_mode=root_mode,error=error,
                   selection=selection,root_shift_mm=((solved[:3]-base[:3])*1000.).tolist(),
                   root_position=solved[:3].tolist(),angles=solved[6:].tolist())
        row['proxy_target_error_mm']=[None if t is None else
            ((np.asarray(frame['hands'][args.side]['pads'][f])-t)*1000.).tolist()
            for f,t in enumerate(target)]
        if model is not None:
            row['skin_witness_error_mm']={str(f+1):((point-target[f])*1000.).tolist()
                for f,point in model.points(rig,solved,ref).items()}
        if args.envelope:
            row['envelope_distances_mm']={str(f+1):float(envelope.tops[f].distances(points)[0].min()*1000.)
                for f,points in envelope.points(rig,solved,ref).items()}
            row['envelope_region_counts']={str(f+1):len(region) for f,region in envelope.ids.items()}
        if last is not None and args.mode!='static':
            row.update(wrist_speed_m_s=float(np.linalg.norm(solved[:3]-last[:3])*animation['fps']),
                       max_joint_speed_rad_s=float(np.abs(solved[6:]-last[6:]).max()*animation['fps']))
            if prior is not None:row['wrist_acceleration_m_s2']=float(np.linalg.norm(solved[:3]-2*last[:3]+prior[:3])*animation['fps']**2)
        records.append(row)
        if args.mode!='static':
            output['frames'][i]=frame;prior,last=last,solved.copy()
        print(json.dumps({k:row[k] for k in ('frame','objective','root_mode','error','root_shift_mm','vertex_penetration_mm')},allow_nan=False),flush=True)
    groups={}
    for r in records:
        key=f"{r['objective']}:{r['root_mode']}";g=groups.setdefault(key,dict(held_supported=0,held_total=0,moving_supported=0,moving_total=0,errors=0,worst_penetration_mm=0.))
        g['errors']+=r['error'] is not None;g['worst_penetration_mm']=max(g['worst_penetration_mm'],r['vertex_penetration_mm'])
        for d in r['duties']:
            role='held' if d['role']=='held' else 'moving';g[role+'_total']+=1;g[role+'_supported']+=d['triangle_supported_both'] and d['assigned'] and d['key_command']>=.8
    report=dict(schema='piano-root-contact-trial/v1',status='reported',mode=args.mode,side=args.side,
        source=source_identity,scale=.7284,seconds=time.monotonic()-start,iterations=args.iters,envelope=args.envelope,
        ideal_key_commands_not_actuation=True,original_source_duties_preserved=True,
        root_attitude_from_source=True,sparse_penalty_vertex_count=len(ids),
        speed_limit_m_s=.5,acceleration_limit_m_s2=10.,joint_speed_limit_rad_s=12.,
        groups=groups,records=records,performance_accepted=False,rig_promoted=False,
        exclusions=['force','clinical comfort','continuous time','interhand collision','positive separation'])
    dump(args.out/'report.json',report)
    if args.mode!='static':
        output['root_contact_experiment']=dict(**source_identity,mode=args.mode,
            ideal_key_commands_not_actuation=True,performance_accepted=False)
        dump(args.out/'candidate.anim.json',output)
    print(json.dumps(dict(groups=groups,seconds=report['seconds']),indent=2))


if __name__=='__main__':
    main()
