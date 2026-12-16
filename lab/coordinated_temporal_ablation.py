"""Measure interpolation alone, retaining native source joints exactly."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from lab.free_thumb_transfer import SOURCE,init
from blockout.rig.coordinated_free_path import CoordinatedFreePath,joint_vector
from lab.native_joint_path_trial import publish,sha
s=json.loads(SOURCE.read_text());init(s)
from lab import free_thumb_transfer as t
p=CoordinatedFreePath(s,t.WORKER[1]);sites=np.arange(60,74.0001,1/32);dt=1/768;out={}
for kind in ('source','C2_zero_correction'):
 q=np.rad2deg(np.array([joint_vector(t.WORKER[1]['L'],(p.source_frame(x) if kind=='source' else p.at(x,np.zeros(8)))['hands']['L'])[p.indices] for x in sites]))
 out[kind]={str(n):float(np.sqrt(np.mean((np.diff(q,n=n,axis=0)/dt**n)**2))) for n in (1,2,3)}
publish(ROOT/'artifacts/realism/coordinated_free_20261014/TEMPORAL_ABLATION.json',dict(status='reported',summary=out,source_sha256=sha(SOURCE),native_joints_interpolatory=True,scope='Matched eight joint channels; isolates interpolation, not correction. Engineering derivatives at dt1/768s, no clinical/naturalness threshold or geometry acceptance.',performance_accepted=False))
print('INTERPOLATION_ONLY_ABLATION_REPORTED',json.dumps(out))
