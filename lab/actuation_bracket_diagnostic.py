"""Measure bracket signs versus unchanged independent key inversion (read-only).
This is a diagnostic measurement, not an acceptance test or force certificate.
"""
import argparse
import json
from pathlib import Path
import sys
import os
os.environ['HAND_SCALE']='.7284'
os.environ['OPENBLAS_NUM_THREADS']='1'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from blockout.rig.skin_actuation import SkinActuationBracket
from blockout.rig.skin_footprint import FiniteSkinFootprint
from blockout.skin_action import skin_key_action
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from lab.skin_action_trial import original_duties
from lab.native_joint_path_trial import publish,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('experiment',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args();folder=args.experiment.resolve();folder.relative_to(ROOT)
    out=args.output.resolve();out.relative_to(ROOT)
    protocol=json.loads((folder/'PROTOCOL.json').read_text())
    source=ROOT/protocol['source'];animation=json.loads(source.read_text())
    if sha(source)!=protocol['source_sha256']:raise ValueError('Frozen source changed')
    side=protocol['side'];skin=Skin(side,scale=.7284)
    op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    weights=op@skin.weights
    distal={d:np.flatnonzero(weights[:,skin.bone_index[f'finger{d}-3']]>.2) for d in range(1,6)}
    diags=[np.r_[faces[:,[0,1,2]],faces[:,[0,2,3]]],np.r_[faces[:,[0,1,3]],faces[:,[1,2,3]]]]
    triangles={}
    for d,ids in distal.items():
        m=np.full(op.shape[0],-1,int);m[ids]=np.arange(len(ids))
        triangles[d]=[m[t[np.isin(t,ids).all(1)]] for t in diags]
    path=DutySpline(HandRig(side),[animation['frames'][i] for i in protocol['frames']],protocol['controls'],protocol['mode'])
    z=np.asarray(json.loads((folder/'PARAMETERS.json').read_text())['parameters'])
    rows=[]
    for index,u in [(i,0.) for i in protocol['frames']]+[(i,u) for i in protocol['frames'][:-1] for u in (.137,.431,.893)]:
        t=float(animation['frames'][index]['t'])
        if u:t+=u*(animation['frames'][index+1]['t']-t)
        frame=path.at(t,z);v=op@skin.from_frame(frame['hands'][side])
        for duty in original_duties(animation,frame,side):
            digit,pitch=duty['digit'],duty['pitch'];command=float(frame['keys'][str(pitch)])
            factory=lambda depth:scene_from_animation(animation,dict(frame,keys={**frame['keys'],str(pitch):depth}),music_desk=True)
            bracket=SkinActuationBracket(factory,pitch,command)
            slacks=bracket.slacks(v[distal[digit]],triangles[digit])
            variants=[]
            for tri in triangles[digit]:
                action=skin_key_action(v[distal[digit]],factory,pitch,triangles=tri)
                gaps=[FiniteSkinFootprint(factory(float(d)),pitch).minimum(v[distal[digit]],tri)
                      for d in np.linspace(command-.0004,command+.0004,9)]
                residual=FiniteSkinFootprint(factory(action.depth),pitch).minimum(v[distal[digit]],tri)
                variants.append(dict(depth=action.depth,supported=action.supported,reason=action.reason,
                    normalized_error=abs(action.depth-command),root_gap_m=residual,
                    bracket_gaps_m=gaps,all_exposed=all(g is not None for g in gaps)))
            rows.append(dict(index=index,fraction=u,time=t,digit=digit,pitch=pitch,command=command,
                endpoint_slacks_m=slacks.tolist(),endpoint_margin_satisfied=bool(np.min(slacks)>=0),variants=variants))
    result=dict(status='reported',schema='skin-actuation-bracket-diagnostic/v1',records=rows,
        held_duties=len(rows),bracket_satisfied=sum(r['endpoint_margin_satisfied'] for r in rows),
        unchanged_depth_gate_satisfied_both=sum(all(v['supported'] and v['normalized_error']<=.001 for v in r['variants']) for r in rows),
        inner_radius_satisfied_both=sum(all(v['supported'] and v['normalized_error']<=.0004 for v in r['variants']) for r in rows),
        maximum_depth_error_both=max(v['normalized_error'] for r in rows for v in r['variants']),
        all_nine_depth_samples_exposed_both=all(v['all_exposed'] for r in rows for v in r['variants']),
        inputs={str(p.relative_to(ROOT)):sha(p) for p in [source,folder/'PROTOCOL.json',folder/'PARAMETERS.json',Path(__file__),ROOT/'blockout/rig/skin_actuation.py']},
        scope='21 selected sites, per-diagonal inversion and nine bracket-depth exposures; no continuous-exposure, collision, force, or naturalness proof',rig_promoted=False)
    publish(out,result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('records','inputs')}),flush=True)

if __name__=='__main__': main()
