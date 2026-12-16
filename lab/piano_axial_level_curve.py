"""Lab-only coupled wrist leveling with fixed thumb material pivot and ring ramp.

Uses the unchanged 125ms source corridor. No per-frame contact-witness switching,
key proposals, anatomical limit changes, or production rig edits. Finite sampling
is explicitly not continuous clearance or naturalness certification.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import multiprocessing
from pathlib import Path

import numpy as np
from numpy.polynomial import Polynomial
from scipy.spatial.transform import Rotation

from blockout.mesh_self import quad_self_intersections
from blockout.rig.playing_posture import audit_playing_posture
from blockout.rig.skin_contact import pose_vector
from blockout.skin import Skin
from lab.piano_axial_skin import AxialSkin
from lab.piano_phase_skin_refit import duties, evaluate, export_hand
from lab.piano_preparation_curve import PHASE, extrema
from lab.short_hand_continuous_skin_repair import surface_geometry

_STATE = None


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class LeveledCurve:
    def __init__(self, trial, middle_first, middle_second, endpoint):
        data = json.loads((trial/'curve.json').read_bytes())
        spec = importlib.util.spec_from_file_location('coupled_base', trial/'solver.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.base = module.Curve(data['source'], data['first'], data['second'])
        self.controls = np.asarray(data['controls'])
        self.source, self.rig, self.duration = self.base.source, self.base.rig, self.base.duration
        self.skin = AxialSkin('R', scale=self.source['hand_scale'])
        self.surface, self.distal = surface_geometry(self.skin)
        a = json.loads(middle_first.read_bytes())['frames'][15]['hands']['R']
        b = json.loads(middle_second.read_bytes())['frames'][18]['hands']['R']
        self.q0, self.q1 = (pose_vector(self.rig, h)[14:18] for h in (a, b))
        self.end = json.loads((endpoint/'RESULT.json').read_bytes())
        newhand = json.loads((endpoint/'candidate.anim.json').read_bytes())['frames'][18]['hands']['R']
        old = self.base.frame(1., self.controls)['hands']['R']
        self.ring_delta = pose_vector(self.rig, newhand)[18:22]-pose_vector(self.rig, old)[18:22]
        self.pivot = self.end['pivot']
        if not self.pivot['supported']:
            raise ValueError('Fixed endpoint material witness required')
        self.local_pivot = self.distal[1][1][self.pivot['triangle']]
        self.bary = np.asarray(self.pivot['barycentric'])
        if np.min(self.bary)<0 or abs(self.bary.sum()-1.)>1e-10:
            raise ValueError('Invalid material barycentric witness')
        self.skin_policy = self.skin.lab_policy

    def frame(self, u):
        frame = self.base.frame(float(u), self.controls)
        hand = frame['hands']['R']
        q = pose_vector(self.rig, hand)
        q[14:18] = (1-PHASE(u))*self.q0+PHASE(u)*self.q1
        q[18:22] += PHASE(u)*self.ring_delta
        rot = np.asarray(hand['root']['rot'])
        hand = export_hand(self.rig, hand, q, rot, frame['body']['shoulders']['R'])
        # SAME barycentric material point at every continuous u, never a new
        # support query. Ring changes do not enter the protected thumb stencil.
        vertices = self.surface[0]@self.skin.from_frame(hand)
        anchor = self.bary @ vertices[self.distal[1][0][self.local_pivot]]
        world = rot @ np.linalg.inv(self.skin.sk.R0['wrist'])
        across, forward, up = [world@axis for axis in self.skin.sk.rest_frame]
        roll = np.arctan2(across[2], up[2])
        delta = Rotation.from_rotvec((roll+np.deg2rad(.05))*forward/np.linalg.norm(forward)).as_matrix()
        q[:3] = anchor+delta@(q[:3]-anchor)
        frame['hands']['R'] = export_hand(self.rig, hand, q, delta@rot,
                                          frame['body']['shoulders']['R'])
        frame['body']['elbows']['R'] = frame['hands']['R']['elbow']
        return frame

    def analytic_joints(self):
        joint, _ = self.base.polynomials(self.controls)
        for j in range(4):
            joint[8+j] = Polynomial([self.q0[j]])+PHASE*(self.q1[j]-self.q0[j])
            joint[12+j] += PHASE*self.ring_delta[j]
        result = {}
        for order, label in ((1,'speed'), (2,'acceleration'), (3,'jerk')):
            result[label] = max(max(abs(x) for x in extrema(p.deriv(order)))
                                /self.duration**order for p in joint)
        bounds = np.array([extrema(p) for p in joint])
        result['joint_extrema_rad'] = bounds.tolist()
        result['max_bound_excess_rad'] = float(max(0., np.max(self.rig.lo-bounds[:,0]),
                                                 np.max(bounds[:,1]-self.rig.hi)))
        return result


def measure(index):
    curve, sites = _STATE
    u = index/(sites-1)
    frame = curve.frame(u)
    hand = frame['hands']['R']
    action = evaluate(curve.source, frame, 'R', hand, curve.skin, curve.surface, curve.distal)
    ss = quad_self_intersections(curve.surface[0]@curve.skin.from_frame(hand), curve.surface[1])
    frame['source_key_commands'] = copy.deepcopy(frame['keys'])
    frame['keys'] = action['actions']
    posture = audit_playing_posture(dict(curve.source, frames=[frame]))
    obligations = duties(curve.source, curve.source['start']+frame['t'], 'R')
    if obligations != [(0,69)]:
        raise ValueError('This local corridor requires only original held thumb A4')
    held = next((r for r in action['per_digit'] if r['digit']==1 and r['pitch']==69), None)
    row = dict(index=index, u=u, score_time=curve.source['start']+frame['t'],
               contacts=action, self_clear=ss['surface_intersection_clear'],
               crossings=ss['unexpected_surface_intersections'], degenerate=ss['degenerate_triangles'],
               held_ok=bool(held and held['supported'] and held['depth']>=.8),
               wrong_half={k:v for k,v in action['actions'].items() if k!='69' and v>=.5},
               posture=posture)
    print('LEVEL_CURVE_SITE', index, row['crossings'], action['achieved_scene']['triangle_box_pairs'],
          row['held_ok'], row['wrong_half'], posture['passed'], flush=True)
    return frame, row


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trial',type=Path);p.add_argument('first',type=Path);p.add_argument('second',type=Path)
    p.add_argument('endpoint',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--sites',type=int,default=17);p.add_argument('--workers',type=int,default=4)
    a=p.parse_args()
    if a.sites<2 or not 1<=a.workers<=8:raise ValueError('2+ sites and 1..8 workers required')
    a.out.mkdir(exist_ok=False)
    curve=LeveledCurve(a.trial,a.first,a.second,a.endpoint)
    global _STATE
    _STATE=curve,a.sites
    with multiprocessing.get_context('fork').Pool(a.workers) as pool:
        results=pool.map(measure,range(a.sites))
    animation=copy.deepcopy(curve.source)
    for key in ('qa','validation','performance_accepted'):animation.pop(key,None)
    animation['frames']=[frame for frame,_ in results]
    animation['fps']=(a.sites-1)/curve.duration
    animation['lab_diagnostic']=dict(scope='Right-hand achieved-key coupled corridor',production=False,
        source_joins_validated=False,other_hand_unvalidated=True,duties_unchanged=True)
    samples=a.out/'samples.anim.json';samples.write_text(json.dumps(animation))
    inputs=[a.trial/'curve.json',a.trial/'solver.py',a.first,a.second,a.endpoint/'RESULT.json',
            a.endpoint/'candidate.anim.json',Path(__file__),Path(__file__).with_name('piano_axial_skin.py')]
    rows=[row for _,row in results]
    # Joint extrema are exact polynomials; root kinematics remain a distinct,
    # unverified gate and are never inferred from a sampled speed estimate.
    result=dict(status='reported',rows=rows,analytic=curve.analytic_joints(),
        duration_s=curve.duration,samples_sha256=sha(samples),inputs={str(f.resolve()):sha(f) for f in inputs},
        skin_policy=curve.skin_policy,pivot=curve.pivot,
        root_dynamics_validated=False,continuous_clearance_proven=False,source_joins_validated=False,
        naturalness_accepted=False,promoted=False)
    (a.out/'RESULT.json').write_text(json.dumps(result,indent=2))
    skins={side:Skin(side,scale=curve.source['hand_scale']) for side in 'LR'}
    checks=[]
    for i,frame in enumerate(animation['frames']):
        base=np.empty((sum(len(s.vertex_ids) for s in skins.values()),3))
        for side,sk in skins.items():base[sk.vertex_ids]=sk.from_frame(frame['hands'][side])
        changed=base.copy();changed[skins['R'].vertex_ids]=curve.skin.from_frame(frame['hands']['R'])
        np.savez_compressed(a.out/f'BASE_f{i}.npz',original=base,corrected=changed)
        checks.append(dict(frame=i,achieved_actions=frame['keys']))
    (a.out/'RENDER_CHECKS.json').write_text(json.dumps(dict(status='reported',source_sha256=sha(samples),rows=checks)))
    print('LEVEL_CURVE_REPORTED',len(rows),result['analytic']['speed'],flush=True)


if __name__=='__main__':main()
