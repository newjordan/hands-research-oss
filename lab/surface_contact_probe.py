"""Measured parity with unchanged scalar material clipping, not a new acceptance test.

Record exact gaps and independent same-skin hinge action at PREDECLARED native and
unseen sites. No contact/key/pose edits and no clinical comfort claim. Runs while
paired trials solve; immutable output includes input/code pins.
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from blockout.rig.skin_footprint import FiniteSkinFootprint
from blockout.skin_action import _lowest_exposed,skin_key_action
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from lab.skin_action_trial import original_duties
from lab.native_joint_path_trial import publish,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('experiment',type=Path)
    p.add_argument('--output',default='FOOTPRINT_PARITY.json')
    args=p.parse_args();folder=args.experiment.resolve();folder.relative_to(ROOT)
    protocol=json.loads((folder/'PROTOCOL.json').read_text())
    source=ROOT/protocol['source']
    if sha(source)!=protocol['source_sha256']:raise ValueError('Frozen source changed')
    animation=json.loads(source.read_text());side=protocol['side']
    path=DutySpline(HandRig(side),[animation['frames'][i] for i in protocol['frames']],protocol['controls'],protocol['mode'])
    z=np.asarray(json.loads((folder/'PARAMETERS.json').read_text())['parameters'])
    skin=Skin(side,scale=.7284);operator,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    weights=np.asarray(operator@skin.weights)
    distal={d:np.flatnonzero(weights[:,skin.bone_index[f'finger{d}-3']]>.2) for d in range(1,6)}
    diags=[np.r_[faces[:,[0,1,2]],faces[:,[0,2,3]]],np.r_[faces[:,[0,1,3]],faces[:,[1,2,3]]]]
    mapped={}
    for digit,ids in distal.items():
        mapping=np.full(operator.shape[0],-1,int);mapping[ids]=np.arange(len(ids))
        mapped[digit]=[mapping[t[np.isin(t,ids).all(1)]] for t in diags]
    sites=[(i,0.) for i in protocol['frames']]+[(i,u) for i in protocol['frames'][:-1] for u in protocol['independent_audit_fractions']]
    records=[];seconds=dict(batched=0.,scalar=0.)
    for index,u in sites:
        t=float(animation['frames'][index]['t'])
        if u:t+=u*(animation['frames'][index+1]['t']-t)
        frame=path.at(t,z);vertices=np.asarray(operator@skin.from_frame(frame['hands'][side]))
        scene=scene_from_animation(animation,frame,music_desk=True)
        for duty in original_duties(animation,frame,side):
            digit,pitch=duty['digit'],duty['pitch'];points=vertices[distal[digit]]
            envelope=FiniteSkinFootprint(scene,pitch);gaps=[];reference=[]
            for triangles in mapped[digit]:
                tick=time.perf_counter();gap=envelope.minimum(points,triangles);seconds['batched']+=time.perf_counter()-tick
                tick=time.perf_counter();ref,_=_lowest_exposed(points,scene,pitch,.000002,triangles);seconds['scalar']+=time.perf_counter()-tick
                gaps.append(gap);reference.append(ref)
                if (gap is None)!=(ref is None) or gap is not None and abs(gap-ref)>1e-12:
                    raise ValueError('Independent scalar parity mismatch')
            factory=lambda d:scene_from_animation(animation,dict(frame,keys={**frame['keys'],str(pitch):float(d)}),music_desk=True)
            action=skin_key_action(points,factory,pitch,triangles=np.concatenate(mapped[digit]))
            records.append(dict(native_index=index,fraction=u,time=t,digit=digit,pitch=pitch,
                command_depth=float(frame['keys'].get(str(pitch),0.)),
                gap_mm=[None if g is None else float(g*1000.) for g in gaps],
                scalar_reference_gap_mm=[None if g is None else float(g*1000.) for g in reference],
                absolute_gap_delta_mm=[None if g is None else float(abs(g-r)*1000.) for g,r in zip(gaps,reference)],
                same_skin_action=asdict(action),command_minus_derived=float(frame['keys'].get(str(pitch),0.)-action.depth)))
    payload=dict(schema='finite-skin-footprint-parity/v1',status='reported',records=records,
        sites=len(sites),held_duties=len(records),diagonal_comparisons=len(records)*2,
        maximum_absolute_gap_delta_mm=max([d for r in records for d in r['absolute_gap_delta_mm'] if d is not None],default=0.),
        timing_seconds=seconds,source_sha256=sha(source),protocol_sha256=sha(folder/'PROTOCOL.json'),parameters_sha256=sha(folder/'PARAMETERS.json'),
        code_sha256={q.relative_to(ROOT).as_posix():sha(q) for q in [Path(__file__),ROOT/'blockout/rig/skin_footprint.py',ROOT/'blockout/skin_action.py',ROOT/'blockout/rig/skin_envelope.py',ROOT/'blockout/skin_contacts.py']},
        scope='Scalar-vs-batched exact material clipping and same-skin hinge on declared selected-hand sites; timing is local single-run, not a benchmark; no collision/comfort/continuous certificate',rig_promoted=False)
    publish(folder/args.output,payload)
    print('CLIPPED_SCALAR_PARITY_MATCH',len(records)*2,'max_delta_mm',payload['maximum_absolute_gap_delta_mm'],flush=True)


if __name__=='__main__':main()
