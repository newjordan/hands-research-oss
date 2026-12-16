"""Exact sampled velocity budget for the shared-offset family (not physiology)."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from lab.free_thumb_transfer import SOURCE,init
from blockout.rig.coordinated_free_path import CoordinatedFreePath,joint_vector,correction_gate
from lab.native_joint_path_trial import publish,sha
from lab.coordinated_free_trial import OUT
s=json.loads(SOURCE.read_text());init(s)
from lab import free_thumb_transfer as t
p=CoordinatedFreePath(s,t.WORKER[1]);sites=np.arange(60,74.0001,1/32);dt=1/768
q=np.array([joint_vector(t.WORKER[1]['L'],p.at(x,np.zeros(8))['hands']['L'])[p.indices] for x in sites]);v=np.diff(q,axis=0)/dt;g=np.diff([correction_gate(x) for x in sites])/dt
source=np.array([joint_vector(t.WORKER[1]['L'],p.source_frame(x)['hands']['L'])[p.indices] for x in sites]);sv=np.diff(source,axis=0)/dt
zstar=-g@v/(g@g);minimum=float(np.sum((v+g[:,None]*zstar)**2));budget=float(np.sum(sv**2));radius=float(np.sqrt(max(0,budget-minimum)/(g@g)))
z=np.array(json.loads((OUT/'coordinated/PATH.json').read_text())['offset_rad'])
r=dict(status='reported',optimum_offset_degrees=np.rad2deg(zstar).tolist(),no_speed_regression_ball_radius_degrees=float(np.rad2deg(radius)),candidate_distance_from_optimum_degrees=float(np.rad2deg(np.linalg.norm(z-zstar))),candidate_inside_budget=bool(np.linalg.norm(z-zstar)<=radius),velocity_identity='sum||V+G*z||^2 = minimum + (G dot G)*||z-zstar||^2',source_squared_velocity_norm=budget,minimum_squared_velocity_norm=minimum,sites=len(sites),dt=dt,input_sha256={str(q.relative_to(ROOT)):sha(q) for q in (SOURCE,OUT/'coordinated/PATH.json',Path(__file__))},scope='Algebraic identity on fixed 1/768s eight-joint diagnostic grid. Necessary/sufficient sampled RMS-speed condition for THIS shared-offset family, not all trajectories or human comfort. No collision inference.',performance_accepted=False)
publish(OUT/'SPEED_BUDGET.json',r);print('SHARED_OFFSET_SPEED_BUDGET',json.dumps(r))
