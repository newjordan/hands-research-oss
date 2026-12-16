"""Diagnose actual-key contact margin and undeclared between-site collisions.

Read-only analysis of frozen experiment meshes/records, not a new acceptance test.
Separate forward finite-normal gap from reverse independent hinge inversion.
"""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from scipy.spatial import cKDTree
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from blockout.rig.skin_footprint import FiniteSkinFootprint
from blockout.piano_geometry import scene_from_animation
from blockout.skin_action import skin_key_action
from lab.native_joint_path_trial import publish,sha


def main():
    root=ROOT/'artifacts/realism/surface_contact_20261013'
    folder=root/'clipped';protocol=json.loads((folder/'PROTOCOL.json').read_text())
    source=ROOT/protocol['source'];animation=json.loads(source.read_text())
    if sha(source)!=protocol['source_sha256']:raise ValueError('Source changed')
    skin=Skin('R',scale=.7284);op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    curve=DutySpline(HandRig('R'),[animation['frames'][i] for i in protocol['frames']],protocol['controls'],protocol['mode'])
    z=np.asarray(json.loads((folder/'PARAMETERS.json').read_text())['parameters'])
    frame=curve.at(float(animation['frames'][42]['t']),z)
    analytic=op@skin.from_frame(frame['hands']['R'])
    weights=np.asarray(op@skin.weights);distal=np.flatnonzero(weights[:,skin.bone_index['finger1-3']]>.2)
    tris=np.r_[faces[:,[0,1,2]],faces[:,[0,2,3]],faces[:,[0,1,3]],faces[:,[1,2,3]]]
    remap=np.full(op.shape[0],-1,int);remap[distal]=np.arange(len(distal))
    distal_tris=remap[tris[np.isin(tris,distal).all(1)]]
    table=json.loads((root/'blender_display.json').read_text());mesh=ROOT/Path(table['records'][2]['data_file']).relative_to(ROOT)
    with np.load(mesh) as data:actual=data['blender'].copy()
    query=cKDTree(actual);distance,mapping=query.query(analytic)
    if len(set(mapping))!=len(mapping) or max(distance)>.00001:raise ValueError('Actual right-hand mapping must be bijective and within unchanged parity gate')
    actual=actual[mapping]
    command=float(frame['keys']['60'])
    factory=lambda d:scene_from_animation(animation,dict(frame,keys={**frame['keys'],'60':float(d)}),music_desk=True)
    rows=[]
    for treatment,points in [('analytic',analytic),('actual_Blender',actual)]:
        action=skin_key_action(points[distal],factory,60,triangles=distal_tris)
        height=FiniteSkinFootprint(factory(command),60).minimum(points[distal],distal_tris)
        rows.append(dict(treatment=treatment,command_depth=command,independent_skin_depth=action.depth,
            gap_command_minus_skin=command-action.depth,absolute_depth_error=abs(command-action.depth),
            unchanged_depth_gate=.001,remaining_gate_margin=.001-abs(command-action.depth),
            contact_gap_at_command_mm=None if height is None else height*1000.,action_supported=action.supported))
    sensitivity=[dict(normal_displacement_um=um,delta_depth=abs(skin_key_action(actual[distal]+np.array([0.,0.,um*1e-6]),factory,60,triangles=distal_tris).depth-rows[1]['independent_skin_depth'])) for um in (-1.,-.5,.5,1.)]
    audit=json.loads((folder/'SURFACE_AUDIT.json').read_text());worst=max(audit['records']['contact_c2'],key=lambda r:r['maximum_penetration_mm'])
    low=animation['frames'][worst['native_index']]['t'];high=animation['frames'][worst['native_index']+1]['t']
    fixed_grid=np.linspace(curve.start,curve.end,(len(protocol['frames'])-1)*protocol['substeps']+1)
    dense_grid=np.linspace(curve.start,curve.end,(len(protocol['frames'])-1)*8+1)
    result=dict(schema='piano-surface-margin-diagnosis/v1',status='reported',normal_scale=.7284,
        source_sha256=sha(source),parameters_sha256=sha(folder/'PARAMETERS.json'),mesh_sha256=sha(mesh),
        comparison=rows,maximum_mapping_delta_mm=float(max(distance)*1000),world_z_microperturbation=sensitivity,
        worst_unseen=dict(time=worst['time'],native_index=worst['native_index'],fraction=worst['fraction'],
            instrument=worst['action']['instrument'],nearest_coarse_time_distance_ms=float(min(abs(fixed_grid-worst['time']))*1000),
            nearest_dense_time_distance_ms=float(min(abs(dense_grid-worst['time']))*1000),
            role='Closest-time distances only, not clearance coverage or a proof dense solve succeeds'),
        scope='Selected failed native42 and worst analytic between-time site; world-z sensitivity is numerical, not physical force; unchanged verifier and .001 agreement gate',
        code_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),ROOT/'blockout/rig/skin_footprint.py',ROOT/'blockout/skin_action.py']},rig_promoted=False)
    publish(root/'MARGIN_DIAGNOSIS.json',result)
    print('ACTUAL_CONTACT_MARGIN_DIAGNOSIS_REPORTED',json.dumps(rows),flush=True)

if __name__=='__main__':main()
