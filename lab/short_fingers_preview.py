"""Static anatomy comparison, never a replay/playing acceptance claim."""
import copy,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from blockout.rig.hand import HandRig
from blockout.rig.pose_io import serialize_hand
from blockout.piano import hand_frame_from_plan
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
source=ROOT/'artifacts/realism/normal_hands_preview_final/camera.anim.json'
a=json.loads(source.read_text());frame=copy.deepcopy(a['frames'][0]);a['frames']=[]
metrics={}
for mode in ('open','relaxed'):
 f=copy.deepcopy(frame);f['t']=len(a['frames'])/24;f['keys']={}
 for side in 'LR':
  r=HandRig(side);h=f['hands'][side];q=np.clip(np.zeros(len(r.lo)),r.lo,r.hi) if mode=='open' else r.q_rest.copy()
  rr,_=r.root_from_hand_frame(hand_frame_from_plan(1 if side=='R' else -1,0,0,0),np.zeros(3))
  pos=np.array([.12 if side=='R' else -.22,-.16,.09]);x=np.r_[pos,np.zeros(3),q];_,_,pts=r.points(x,rr)
  h2=serialize_hand(r,x,rr,pos,pts,r.effectors(pts,r._rots),np.zeros(5),[None]*5,pos)
  h2['elbow']=(pos+np.array([.08 if side=='R' else -.08,-.26,-.06])).tolist();f['hands'][side]=h2
  metrics[side]=dict(finger_chain_mm=[1000*sum(r.sk.L[f'finger{d}-{s}'] for s in (1,2,3)) for d in range(1,6)],palm_wrist_middle_mcp_mm=1000*float(np.linalg.norm(r.sk.h0['finger3-1']-r.sk.h0['wrist'])))
 a['frames'].append(f)
a.pop('qa',None);a['review_scope']='STATIC rest-asset proportions; no score, contact, or movement approval';a['hand_model_id']=sys.argv[2];a['hand_scale']=.7284
(out/'preview.anim.json').write_text(json.dumps(a));(out/'measurements.json').write_text(json.dumps(metrics,indent=2)+'\n')
print(json.dumps(metrics),flush=True)
