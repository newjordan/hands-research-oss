"""Matched interpolated skin-derived key depth vs linear endpoint-depth playback.
No finger geometry or note identity changes. Off-grid command is independently
inverted from the original little-finger distal skin, then audited again.
"""
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_complete_frame
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.skin_action import skin_key_action
from blockout.piano_geometry import scene_from_animation
from lab.native_joint_path_audit import evaluate_vertices,summarize
from lab.native_joint_path_trial import publish,sha
from lab.coordinated_bass_motion_trial import FOLDER
from lab.coordinated_free_trial import OUT
from lab.free_thumb_transfer import SOURCE
STATE=None

def initialize(s,frames):
 global STATE
 rigs={x:HandRig(x) for x in 'LR'};skin=Skin('L',scale=.7284);surf=catmull_clark(len(skin.vertices),skin.faces,2,limit=True);weights=surf[0]@skin.weights;ids=np.flatnonzero(weights[:,skin.bone_index['finger5-3']]>.2);m=np.full(len(weights),-1,int);m[ids]=np.arange(len(ids));faces=surf[1];diags=[np.r_[faces[:,[0,1,2]],faces[:,[0,2,3]]],np.r_[faces[:,[0,1,3]],faces[:,[1,2,3]]]];tri=m[np.concatenate([d[np.isin(d,ids).all(1)] for d in diags])];STATE=(s,frames,rigs,skin,surf,ids,tri)
def corrected_frame(i,u):
 s,frames,rigs,skin,surf,ids,tri=STATE;f=copy.deepcopy(frames[i]) if not u else interpolate_complete_frame(frames[i],frames[i+1],u,rigs);v=surf[0]@skin.from_frame(f['hands']['L']);action=skin_key_action(v[ids],lambda depth:scene_from_animation(s,dict(f,keys={**f['keys'],'44':depth}),music_desk=True),44,triangles=tri);f['keys']['44']=action.depth;return f,v

def measure(task):
 i,u=task;s,frames,rigs,skin,surf,ids,tri=STATE;f,v=corrected_frame(i,u);r=dict(site=i+u,key44_depth=f['keys']['44'],**evaluate_vertices(s,f,'L',v,skin,surf));publish(FOLDER/'contact_eval_sites'/f'{i+u:g}.json',r);print('SAME_SKIN_ACTUATION_REPLAY',json.dumps(dict(site=i+u,clear=r['sampled_action_clear'],pen=r['instrument']['maximum_penetration_mm'])),flush=True);return r

def main():
 s=json.loads(SOURCE.read_text());files=[OUT/'bass_scope/accepted_static.frame.json' if i==67 else FOLDER/f'site{i}.frame.json' for i in range(64,71)];frames={i:json.loads(p.read_text()) for i,p in zip(range(64,71),files)};tasks=[(i,0.) for i in range(64,71)]+[(i,u) for i in range(64,70) for u in (.25,.5,.75)];pins={str(p.relative_to(ROOT)):sha(p) for p in [SOURCE,Path(__file__),FOLDER/'PATH_AUDIT.json']+files}
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(max_workers=6,initializer=initialize,initargs=(s,frames)) as pool:rows=list(pool.map(measure,tasks))
 assert all(sha(ROOT/p)==h for p,h in pins.items());publish(FOLDER/'CONTACT_EVAL.json',dict(status='reported',records=rows,summary=summarize(rows),geometry_equals_linear_path=True,only_command44_changes=True,input_sha256=pins,scope='Matched25 sites, skin-derived off-grid depth rather than linearly blended endpoint depth. Self skin unchanged; independent full geometry/actuation audit. Not exported production behavior, formal CCD, force or naturalness.',performance_accepted=False));print('SKIN_DERIVED_REPLAY_SUMMARY',json.dumps(summarize(rows)),flush=True)
if __name__=='__main__':main()
