"""Diagnose near-zero vertex support vs exact clipped-triangle key actuation.

No candidate modification; same skin, scene, both-diagonal distal support.
Compare minimum vertex finite-top distance, exact clipped triangle minimum normal
height at the COMMAND depth, and independent inversion with two normal offsets.
"""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from blockout.skin_action import _lowest_exposed, skin_key_action
from blockout.piano_geometry import scene_from_animation
from blockout.rig.skin_envelope import ExposedTopEnvelope
from lab.native_joint_path_trial import publish,sha
from dataclasses import asdict


def main():
    folder=ROOT/'artifacts/realism/duty_spline_20261013/right_total_short_v5'
    protocol=json.loads((folder/'PROTOCOL.json').read_text())
    source=ROOT/protocol['source'];animation=json.loads(source.read_text())
    curve=DutySpline(HandRig('R'),[animation['frames'][i] for i in protocol['frames']],protocol['controls'],protocol['mode'])
    z=np.asarray(json.loads((folder/'PARAMETERS.json').read_text())['parameters'])
    skin=Skin('R',scale=.7284);operator,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    ids=np.flatnonzero((operator@skin.weights)[:,skin.bone_index['finger1-3']]>.2)
    mapping=np.full(operator.shape[0],-1,int);mapping[ids]=np.arange(len(ids))
    diagonals=[np.r_[faces[:,[0,1,2]],faces[:,[0,2,3]]],np.r_[faces[:,[0,1,3]],faces[:,[1,2,3]]]]
    triangles=mapping[np.concatenate([t[np.isin(t,ids).all(1)] for t in diagonals])]
    records=[]
    for index,u in [(41,0.),(42,0.),(42,.431),(43,0.)]:
        t=animation['frames'][index]['t']+u*(animation['frames'][index+1]['t']-animation['frames'][index]['t'])
        frame=curve.at(float(t),z);vertices=np.asarray(operator@skin.from_frame(frame['hands']['R']))
        scene=scene_from_animation(animation,frame,music_desk=True)
        envelope=ExposedTopEnvelope(scene,60,normal_offset=.000002)
        gap,_=envelope.distances(vertices[ids])
        vertex_min,vertex_witness=_lowest_exposed(vertices[ids],scene,60,.000002)
        triangle_min,triangle_witness=_lowest_exposed(vertices[ids],scene,60,.000002,triangles)
        actions={}
        for offset in (0.,.000002):
            factory=lambda d:scene_from_animation(animation,dict(frame,keys={**frame['keys'],'60':float(d)}),music_desk=True)
            actions[str(offset)]=asdict(skin_key_action(vertices[ids],factory,60,triangles=triangles,offset=offset))
        row=dict(native_index=index,fraction=u,time=float(t),incoming_depth=frame['keys']['60'],
            minimum_vertex_solver_distance_mm=float(gap.min()*1000.),
            vertex_finite_footprint_normal_gap_mm=None if vertex_min is None else vertex_min*1000.,
            vertex_witness=vertex_witness,clipped_triangle_footprint_gap_mm=None if triangle_min is None else triangle_min*1000.,
            clipped_witness_kind='edge/footprint intersection' if triangle_witness is None else 'mesh vertex',
            triangles=len(triangles),actions=actions,
            command_minus_independent_depth=frame['keys']['60']-actions['0.0']['depth'],
            counterfactual_offset_bias=actions['0.0']['depth']-actions['2e-06']['depth'])
        records.append(row);print(json.dumps(row),flush=True)
    publish(folder/'FINITE_FOOTPRINT_FINDING.json',dict(schema='same-material-vertex-versus-clipped-footprint/v1',status='reported',
        records=records,source_sha256=sha(source),parameters_sha256=sha(folder/'PARAMETERS.json'),
        code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),ROOT/'blockout/skin_action.py',ROOT/'blockout/rig/skin_envelope.py']},
        scope='Same fixed command and distal material skin; measured root-offset counterfactual is diagnostic only. No zero-offset repair or rekeying claimed.',
        rig_promoted=False))


if __name__=='__main__':
    main()
