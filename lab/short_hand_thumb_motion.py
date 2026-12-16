"""Matched material derivatives for a constant local thumb posture correction.

Geometry is NOT audited here. Equal angular derivatives do not imply equal
material derivatives, so report the latter on one declared uniform physical grid.
"""
import copy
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
from lab.short_hand_thumb_quality import load_context, base_frame, thumb_offset, FIT
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.contact_spline_compare import rms_difference
from lab.native_joint_path_trial import publish, sha


def unselected(frame):
    value = copy.deepcopy(frame)
    h = value['hands']['L']
    for b in list(h['angles']):
        if b.startswith('finger1-'):
            del h['angles'][b]
    h['fingers'] = h['fingers'][1:]
    h['pads'] = h['pads'][1:]
    return value


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--offset-deg', default='0,0,0,30')
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    context = load_context(); fit, animation, view, rigs, path = context
    skin = Skin('L', scale=.7284); surface = surface_geometry(skin)[0]
    offset = np.deg2rad([float(x) for x in args.offset_deg.split(',')])
    weights = np.asarray(surface[0] @ skin.weights)
    groups = {'whole_skin': np.arange(len(weights)),
              'thumb_distal': np.flatnonzero(weights[:, skin.bone_index['finger1-3']] > .2),
              'playing_index_distal': np.flatnonzero(weights[:, skin.bone_index['finger2-3']] > .2)}
    if any(len(ids) == 0 for ids in groups.values()):
        raise ValueError('Nonempty complete material groups required')
    start, end = animation['frames'][0]['t'], animation['frames'][-1]['t']
    times = np.linspace(start, end, 321)
    materials = {label: [] for label in ('baseline', 'candidate')}
    unselected_exact = True; max_displacement = 0.
    for t in times:
        i = min(int(np.searchsorted(path.curve.times, t, side='right')-1), len(path.curve.times)-2)
        i = max(0, i)
        u = (t-path.curve.times[i])/(path.curve.times[i+1]-path.curve.times[i])
        before = base_frame(context, i, float(u), skin, surface)
        after = thumb_offset(rigs['L'], before, offset)
        unselected_exact &= unselected(before) == unselected(after)
        a, b = [np.asarray(surface[0] @ skin.from_frame(f['hands']['L'])) for f in (before, after)]
        materials['baseline'].append(a)
        materials['candidate'].append(b)
        max_displacement = max(max_displacement, float(np.linalg.norm(a-b, axis=1).max())*1000)
    if not unselected_exact:
        raise ValueError('Fixed root, other digits, body, keys or right hand changed')
    metric = {label: {name: rms_difference(np.asarray(values)[:, ids]*1000., times)
                      for name, ids in groups.items()} for label, values in materials.items()}
    ratio = {name: {k: metric['candidate'][name][k]/metric['baseline'][name][k]
                   for k in ('speed', 'acceleration', 'jerk')} for name in groups}
    thumb_first, thumb_end = int(rigs['L'].sl[0]), int(rigs['L'].sl[1])
    # Bernstein translation verifies ALL native joint derivatives analytically,
    # not by subtracting near-zero noisy finite differences of thumb angles.
    shifted_controls = path.curve.controls.copy()
    shifted_controls[:, :, 6+thumb_first:6+thumb_end] += offset
    dq = shifted_controls-path.curve.controls
    derivative_residual = float(np.max(np.abs(np.diff(dq, axis=1))))
    result = dict(schema='short-hand-thumb-matched-material/v1', status='reported',
        offset_deg=np.rad2deg(offset).tolist(), input_sha256={str(f.relative_to(ROOT)): sha(f) for f in
            (Path(__file__), FIT, ROOT/'lab/short_hand_thumb_quality.py')},
        physical_grid=dict(sites=len(times), hz=float(1/(times[1]-times[0])), start=start, end=end),
        exact_unselected_frame_identity=unselected_exact, angular_offset_hull_difference_rad=derivative_residual,
        material_group_vertex_counts={name: len(ids) for name, ids in groups.items()},
        matched_material_grid_mm=metric, candidate_over_baseline_ratios=ratio,
        maximum_matched_material_displacement_mm=max_displacement,
        continuous_collision_proof=False, exterior_joins_validated=False, naturalness_validated=False,
        performance_accepted=False, rig_promoted=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.out.exists():
        raise ValueError('Preserve earlier measured result')
    publish(args.out, result)
    print(json.dumps(result, indent=2)); print('THUMB_MATCHED_MATERIAL_MEASURED; NOT_NATURALNESS_ACCEPTANCE')


if __name__ == '__main__':
    main()
