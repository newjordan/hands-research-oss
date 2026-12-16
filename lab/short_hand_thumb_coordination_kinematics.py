"""Explain coordinated-thumb cancellation on the exact previous selected comparator.

No geometry or comfort verdict. Distinguish native joint motion from FK material
change before interpreting a small visible difference as distributed roundness.
"""
import argparse
import json
import os
from pathlib import Path
import sys
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.native_joint_path_trial import publish, sha
from lab.short_hand_thumb_coordinated_comparison import PRIOR, NEW


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    before, after = [json.loads(p.read_text()) for p in (PRIOR, NEW)]
    if len(before['frames']) != 33 or len(after['frames']) != 33:
        raise ValueError('Matched chronological 33-site selection required')
    skin = Skin('L', scale=.7284)
    operator, faces = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    weights = np.asarray(operator@skin.weights)
    group_ids = {name: np.flatnonzero(weights[:,skin.bone_index[name]] > .2)
                 for name in ('finger1-1','finger1-2','finger1-3','finger2-3')}
    rows = []
    for index, (b, a) in enumerate(zip(before['frames'],after['frames'])):
        if b['t'] != a['t'] or b['keys'] != a['keys'] or b['hands']['R'] != a['hands']['R']:
            raise ValueError('Unmatched times/key scene/opposite hand')
        bh, ah = b['hands']['L'], a['hands']['L']
        bf, af = [np.array(h['fingers'][0]) for h in (bh, ah)]
        delta = af-bf
        edge_delta = np.diff(af,axis=0)-np.diff(bf,axis=0)
        vertices = [np.asarray(operator@skin.from_frame(h)) for h in (bh,ah)]
        displacement = np.linalg.norm(vertices[1]-vertices[0],axis=1)*1000.
        rows.append(dict(site_index=index,t=b['t'],
            thumb_base_to_mcp_vector_change_mm=float(np.linalg.norm(edge_delta[0])*1000),
            distal_edge_vector_change_max_mm=float(np.linalg.norm(edge_delta[1:],axis=1).max()*1000),
            distal_joint_translation_mm=delta[1:].tolist(),
            distal_translation_nonuniform_max_mm=float(np.linalg.norm(delta[1:]-delta[1],axis=1).max()*1000),
            tip_translation_mm=float(np.linalg.norm(delta[-1])*1000),
            full_surface_max_displacement_mm=float(displacement.max()),
            full_surface_rms_displacement_mm=float(np.sqrt(np.mean(displacement**2))),
            named_group_max_displacement_mm={name:float(displacement[ids].max()) for name,ids in group_ids.items()}))
        # Both FK and Skin use metres; every reported displacement converts to mm.
        rows[-1]['distal_joint_translation_mm']=(delta[1:]*1000).tolist()
    invariants=max(r['distal_edge_vector_change_max_mm'] for r in rows)
    uniform=max(r['distal_translation_nonuniform_max_mm'] for r in rows)
    if not np.isfinite(invariants) or not np.isfinite(uniform):
        raise ValueError('Finite matched measurements required')
    cancellation_residual_mm = 1e-5
    cancels = invariants <= cancellation_residual_mm and uniform <= cancellation_residual_mm
    result=dict(schema='coordinated-thumb-kinematic-cancellation/v1',status='reported',
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__),PRIOR,NEW,ROOT/'blockout/skin.py',ROOT/'blockout/hand_model/skin_bind.npz')},
        comparison='Previous selected [-3,0,0,12] versus coordinated [-3,-3,3,12] degrees',
        records=rows,summary=dict(samples=33,distal_orientation_delta_max_mm=invariants,
            distal_translation_nonuniform_max_mm=uniform,
            maximum_thumb_tip_translation_mm=max(r['tip_translation_mm'] for r in rows),
            maximum_full_surface_displacement_mm=max(r['full_surface_max_displacement_mm'] for r in rows),
            maximum_full_surface_rms_displacement_mm=max(r['full_surface_rms_displacement_mm'] for r in rows)),
        distal_rotation_cancellation_at_all_sites=cancels,
        kinematic_cancellation_roundoff_bound_mm=cancellation_residual_mm,
        bound_scope='Kinematic cancellation classification only; no skin/contact tolerance altered',
        interpretation='Opposed CMC/MCP native flexion can redistribute proximal bend; measured distal rotation and translation determine whether cancellation holds across the changing source posture.',
        anatomy_modified=False,geometry_audited=False,naturalness_validated=False,performance_accepted=False,rig_promoted=False)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    publish(args.out,result)
    print(json.dumps(result['summary']))
    print('33_MATCHED_FK_ROTATION_AND_TRANSLATION_MEASURED; NOT_ELEGANCE_ACCEPTANCE')
    return True


if __name__ == '__main__':
    raise SystemExit(0 if main() else 2)
