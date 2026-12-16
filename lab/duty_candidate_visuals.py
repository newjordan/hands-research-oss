"""Static candidate poses for actual renderer verification; never playback retiming."""
import copy
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from lab.native_joint_path_trial import publish,sha


def main():
    root=ROOT/'artifacts/realism/duty_spline_20261013/right_total_short_v5'
    protocol=json.loads((root/'PROTOCOL.json').read_text())
    source=ROOT/protocol['source']
    if sha(source)!=protocol['source_sha256']:raise ValueError('Original source changed')
    animation=json.loads(source.read_text())
    path=DutySpline(HandRig(protocol['side']),[animation['frames'][i] for i in protocol['frames']],protocol['controls'],protocol['mode'])
    parameters=np.asarray(json.loads((root/'PARAMETERS.json').read_text())['parameters'])
    sites=[(42,0.),(42,.431)]
    output=copy.deepcopy(animation);output['frames']=[];rows=[]
    for i,u in sites:
        t=animation['frames'][i]['t']+u*(animation['frames'][i+1]['t']-animation['frames'][i]['t'])
        for label,z in [('unconstrained',path.seed),('contact_candidate',parameters)]:
            output['frames'].append(path.at(float(t),z))
            rows.append(dict(display_index=len(rows),t=float(t),native_index=i,fraction=u,treatment=label))
    output['static_display_only']=dict(sites=rows,source_sha256=sha(source),playback=False)
    publish(root/'display_poses.anim.json',output)
    publish(root/'DISPLAY_SITES.json',dict(status='reported',sites=rows,source=protocol['source'],parameters_sha256=sha(root/'PARAMETERS.json'),playback=False))
    print('STATIC_CANDIDATE_POSES_FROZEN',rows)


if __name__=='__main__':main()
