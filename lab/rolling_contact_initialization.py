"""Compare saved poses under the SAME static envelope objective, no re-solving.

This does not assert that a good isolated pose is chronologically reachable.
History feasibility is reported separately; source gates/geometry are untouched.
"""
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blockout import piano
from blockout.control_exercises import exercise, compile_exercise
from blockout.rig.contact_placement import surface_target
from blockout.rig.skin_envelope import RenderedContactEnvelope
from blockout.piano_geometry import scene_from_animation
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.root_contact_trial import pose, TrialHand, SparseSkinEnvironment, dump, sha


def main():
    base = ROOT/'artifacts/realism/rolling_contact_20261013'
    path = ROOT/'artifacts/realism/control_exercises_20261013/R_hold_low_move/planned.anim.json'
    source = json.loads(path.read_text())
    candidate = json.loads((base/'transport_v1/candidate.anim.json').read_text())
    static = json.loads((base/'static_v1/report.json').read_text())
    rig = TrialHand('R'); skin = Skin('R', scale=.7284)
    op, _ = catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    weights = np.asarray(op @ skin.weights)
    ids = np.unique(np.r_[np.arange(0,op.shape[0],31),*[
        np.flatnonzero(weights[:,skin.bone_index[f'finger{f}-3']]>.2)[::5] for f in range(1,6)]])
    probe = exercise('hold_low_move','R'); score, _ = compile_exercise(probe)
    plan = piano.prepare_plan(compiled_score=score,fps=24,start=0.,dur=probe['duration'],schedule=(),seed=0)
    records = []
    for i in (27,33,38,39,40,41):
        frame = source['frames'][i]; h = frame['hands']['R']; x0 = pose(rig,h)
        ref = np.asarray(h['root']['rot']); shoulder = np.asarray(frame['body']['shoulders']['R'])
        elbow = np.asarray(h['elbow']); scene = scene_from_animation(candidate,candidate['frames'][i],music_desk=True)
        targets, _ = piano._frame_targets(plan.hands,plan.first_visible+i)
        target = [np.asarray(t).copy() if t is not None else None for t in targets['R']]
        lifts = np.zeros(5)
        for f,pitch in enumerate(h['assigned_keys']):
            if pitch is None:
                target[f] = None; continue
            box,surface = surface_target(target[f],pitch,scene)
            lifts[f] = max(0.,float(target[f][2]-surface[2]))
            target[f] = surface+scene.rotations[box,:,2]*(.00005+lifts[f])
        gains = [np.array([2.,2.,0.]) if t is not None else np.zeros(3) for t in target]
        envelope = RenderedContactEnvelope(skin,op,scene,h['assigned_keys'],elbow,shoulder,lifts=lifts)
        env = SparseSkinEnvironment(skin,op,ids,rig,ref,elbow,shoulder,scene)
        W = dict(comfort=2e-5,couple=5e-5,root_pos=.05,root_rot=.0002,
                 self_collision=10.,self_priority=False,self_gap=.001,env=100.,
                 activation=np.asarray(h['activation']),skin_pad_model=None,
                 root_rotation_bounds=np.zeros((2,3)),root_bounds=np.stack([x0[:3]-.05,x0[:3]+.05]),
                 skin_contact_envelope=envelope,skin_envelope_gains=150.*np.maximum(.08,h['activation']),
                 skin_envelope_clearance_gain=150.)
        W = rig._contact_weights(W,gains)
        previous = pose(rig,candidate['frames'][i-1]['hands']['R'])
        prior = pose(rig,candidate['frames'][i-2]['hands']['R'])
        chronological = dict(W,dt=1/24,motion_last=previous,motion_prior=prior,
                             max_joint_speed=12.,max_wrist_speed=.5,max_wrist_acceleration=10.)
        qlo,qhi = rig._motion_bounds(x0,chronological); rlo,rhi = rig._translation_bounds(chronological)
        alternatives = {}
        poses = {'source':x0,'connected':pose(rig,candidate['frames'][i]['hands']['R'])}
        for row in static['records']:
            if row['frame']==i:
                poses['isolated_'+row['root_mode']] = np.r_[row['root_position'],np.zeros(3),row['angles']]
        for label,x in poses.items():
            residual,_ = rig.residuals(x,ref,x0[:3],target,gains,env,None,W,None)
            envelope_residual = envelope.residuals(rig,x,ref,W['skin_envelope_gains'],150.)
            alternatives[label] = dict(total_squared_objective=float(residual@residual),
                envelope_squared_objective=float(envelope_residual@envelope_residual),
                envelope_distances_mm={str(f+1):float(envelope.tops[f].distances(v)[0].min()*1000.)
                    for f,v in envelope.points(rig,x,ref).items()},
                anatomy_or_root_range_violation=max(0.,float(np.maximum(rig.lo-x[6:],x[6:]-rig.hi).max()),
                    float((np.abs(x[:3]-x0[:3])-.05).max())),
                chronological_joint_violation_rad=float(max(0.,np.maximum(qlo-x[6:],x[6:]-qhi).max())),
                chronological_root_violation_mm=float(max(0.,np.maximum(rlo-x[:3],x[:3]-rhi).max())*1000.))
        records.append(dict(frame=i,alternatives=alternatives))
    result = dict(schema='piano-same-static-objective-counterfactual/v1',status='reported',
        scope='same static objective on saved poses; separate chronological feasibility; no re-solving',
        source_sha256=sha(path),candidate_sha256=sha(base/'transport_v1/candidate.anim.json'),
        records=records,performance_accepted=False)
    dump(ROOT/'lab/references/rolling_contact_20261013/INITIALIZATION_DIAGNOSTIC.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
