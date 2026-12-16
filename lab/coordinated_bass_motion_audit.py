"""Audit actual complete-frame replay between accepted original-bass poses."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.motion import interpolate_complete_frame
from blockout.rig.hand import HandRig
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.native_joint_path_audit import evaluate_vertices,summarize
from lab.native_joint_path_trial import publish,sha
from lab.coordinated_bass_motion_trial import FOLDER
from lab.coordinated_free_trial import OUT
from lab.free_thumb_transfer import SOURCE
STATE=None

def initialize(source,frames):
 global STATE
 rigs={s:HandRig(s) for s in 'LR'};skin=Skin('L',scale=.7284);surf=catmull_clark(len(skin.vertices),skin.faces,2,limit=True);STATE=(source,frames,rigs,skin,surf)

def measure(task):
 i,u=task;source,frames,rigs,skin,surf=STATE;f=frames[i] if not u else interpolate_complete_frame(frames[i],frames[i+1],u,rigs);v=surf[0]@skin.from_frame(f['hands']['L']);r=dict(site=i+u,**evaluate_vertices(source,f,'L',v,skin,surf));publish(FOLDER/'audit_sites'/f'{i+u:g}.json',r);print('BASS_CONNECT_AUDIT',json.dumps(dict(site=i+u,clear=r['sampled_action_clear'],self=r['self_intersections'],pen=r['instrument']['maximum_penetration_mm'])),flush=True);return r

def main():
 result=json.loads((FOLDER/'RESULT.json').read_text())
 if result['accepted_static']!=6:
  publish(FOLDER/'PATH_AUDIT.json',dict(status='reported',connected_sampled_clear=False,reason='One or more original static duty endpoints failed',performance_accepted=False));return
 source=json.loads(SOURCE.read_text());files=[FOLDER/f'site{i}.frame.json' if i!=67 else OUT/'bass_scope/accepted_static.frame.json' for i in range(64,71)];frames={i:json.loads(p.read_text()) for i,p in zip(range(64,71),files)};pins={str(p.relative_to(ROOT)):sha(p) for p in files+[SOURCE,Path(__file__)]}
 tasks=[(i,0.) for i in range(64,71)]+[(i,u) for i in range(64,70) for u in (.25,.5,.75)]
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(max_workers=6,initializer=initialize,initargs=(source,frames)) as pool:rows=list(pool.map(measure,tasks))
 if any(sha(ROOT/k)!=v for k,v in pins.items()):raise ValueError('Inputs changed')
 publish(FOLDER/'PATH_AUDIT.json',dict(status='reported',records=rows,summary=summarize(rows),connected_sampled_clear=all(r['sampled_action_clear'] for r in rows),input_sha256=pins,scope='25 native/quarter-frame samples of same-clock original-duty frame replay only; linear joints not C2, no external entry/exit, RH, force or continuous/natural acceptance',performance_accepted=False))
 print('ORIGINAL_BASS_CONNECTED_SAMPLE_RESULT',json.dumps(summarize(rows)),flush=True)
if __name__=='__main__':main()
