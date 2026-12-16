"""Source-splice failure/relative-motion diagnostics for the actual review export."""
import json,sys,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.motion import interpolate_complete_frame
from blockout.rig.hand import HandRig
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.rig.coordinated_free_path import joint_vector
from lab.native_joint_path_audit import evaluate_vertices,summarize
from lab.native_joint_path_trial import publish,sha
from lab.coordinated_bass_motion_trial import FOLDER
from lab.coordinated_free_trial import OUT
from lab.free_thumb_transfer import SOURCE
STATE=None

def initialize(s,c):
 global STATE
 rigs={x:HandRig(x) for x in 'LR'};skin=Skin('L',scale=.7284);surf=catmull_clark(len(skin.vertices),skin.faces,2,limit=True);STATE=(s,c,rigs,skin,surf)
def measure(task):
 kind,i,u=task;s,c,rigs,skin,surf=STATE;a=s if kind=='source' else c;f=interpolate_complete_frame(*a['frames'][i:i+2],u,rigs);v=surf[0]@skin.from_frame(f['hands']['L']);r=dict(treatment=kind,site=i+u,**evaluate_vertices(s,f,'L',v,skin,surf));publish(FOLDER/'splice_sites'/f'{kind}_{i+u:g}.json',r);print('EXTERNAL_SPLICE',json.dumps(dict(treatment=kind,site=i+u,clear=r['sampled_action_clear'],self=r['self_intersections'],pen=r['instrument']['maximum_penetration_mm'])),flush=True);return r

def main():
 s=json.loads(SOURCE.read_text());c=copy.deepcopy(s);paths=[]
 for i in range(64,71):
  p=OUT/'bass_scope/accepted_static.frame.json' if i==67 else FOLDER/f'site{i}.frame.json';paths.append(p);c['frames'][i]=json.loads(p.read_text())
 pins={str(p.relative_to(ROOT)):sha(p) for p in [SOURCE,Path(__file__)]+paths};tasks=[(k,i,u) for k in ('source','candidate') for i in (63,70) for u in (.25,.5,.75)]
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(max_workers=6,initializer=initialize,initargs=(s,c)) as pool:rows=list(pool.map(measure,tasks))
 rigs={x:HandRig(x) for x in 'LR'};motion={};sites=np.arange(63,71.0001,1/32);dt=1/768
 for k,a in [('source',s),('candidate',c)]:
  q=[]
  for x in sites:
   i=int(x);u=x-i;f=a['frames'][i] if u==0 else interpolate_complete_frame(*a['frames'][i:i+2],u,rigs);q.append(joint_vector(rigs['L'],f['hands']['L']))
  q=np.rad2deg(q);motion[k]={str(n):float(np.sqrt(np.mean((np.diff(q,n=n,axis=0)/dt**n)**2))) for n in (1,3)}
 assert all(sha(ROOT/p)==h for p,h in pins.items());publish(FOLDER/'SPLICE_AUDIT.json',dict(status='reported',records=rows,summary={k:summarize([r for r in rows if r['treatment']==k]) for k in ('source','candidate')},motion=motion,input_sha256=pins,scope='Six source/candidate external splice times plus same-clock20-joint finite differences. No clearance/comfort thresholds changed; sparse samples not continuous proof.',performance_accepted=False));print('EXTERNAL_SPLICE_AND_MOTION_REPORTED',json.dumps(motion),flush=True)
if __name__=='__main__':main()
