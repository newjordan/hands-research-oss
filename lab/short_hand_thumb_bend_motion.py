"""Matched material derivatives versus newest selected thumb, no geometry claim.

One declared uniform physical grid, exact unselected coordinates and two explicit
constant treatments. Smoothness is distinct from a smaller static edge turn.
"""
import copy
import json
import os
from pathlib import Path
import sys
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.skin import Skin
from lab.short_hand_thumb_quality import load_context, base_frame, thumb_offset, FIT
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_thumb_bend_distribution import PRIOR
from lab.short_hand_thumb_fold_frontier import unchanged
from lab.contact_spline_compare import rms_difference
from lab.native_joint_path_trial import publish, sha
OFFSET = [-3., -3., 1., 9.]


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    context = load_context(); skin = Skin('L', scale=.7284); surface = surface_geometry(skin)[0]
    pins = {str(f.relative_to(ROOT)): sha(f) for f in (Path(__file__), FIT,
        ROOT/'lab/short_hand_thumb_quality.py', ROOT/'lab/short_hand_thumb_bend_distribution.py',
        ROOT/'blockout/hand_model/skin_bind.npz', ROOT/'blockout/hand_model/skeleton.json')}
    times = np.linspace(context[1]['frames'][0]['t'], context[1]['frames'][-1]['t'], 161)
    weights = np.asarray(surface[0]@skin.weights)
    groups = dict(whole_skin=np.arange(len(weights)),
        thumb_distal=np.flatnonzero(weights[:, skin.bone_index['finger1-3']] > .2),
        playing_index_distal=np.flatnonzero(weights[:, skin.bone_index['finger2-3']] > .2))
    if any(not len(ids) for ids in groups.values()):
        raise ValueError('Nonempty complete material groups required')
    material = {'prior': [], 'candidate': []}; exact = True
    for k, t in enumerate(times):
        path = context[-1]; i = max(0, min(int(np.searchsorted(path.curve.times, t, side='right')-1), len(path.curve.times)-2))
        u = float((t-path.curve.times[i])/(path.curve.times[i+1]-path.curve.times[i]))
        f = base_frame(context, i, u, skin, surface)
        b, a = [thumb_offset(context[3]['L'], f, np.deg2rad(offset)) for offset in (PRIOR, OFFSET)]
        if not unchanged(b, a):
            raise ValueError('Matched original unselected pose changed')
        for label, frame in [('prior', b), ('candidate', a)]:
            material[label].append(np.asarray(surface[0]@skin.from_frame(frame['hands']['L']))*1000.)
        if k % 32 == 0:
            print(json.dumps(dict(site=k, t=float(t), unselected_exact=True)), flush=True)
    metric = {label: {name: rms_difference(np.asarray(values)[:, ids], times) for name, ids in groups.items()}
              for label, values in material.items()}
    ratios = {name: {order: metric['candidate'][name][order]/metric['prior'][name][order]
              for order in ('speed', 'acceleration', 'jerk')} for name in groups}
    max_motion = float(np.linalg.norm(np.asarray(material['candidate'])-np.asarray(material['prior']), axis=2).max())
    for name, digest in pins.items():
        if sha(ROOT/name) != digest:
            raise ValueError('Input changed during measurement: '+name)
    result = dict(schema='short-hand-thumb-bend-balance-motion/v1', status='reported', input_sha256=pins,
        prior_offset_deg=PRIOR, candidate_offset_deg=OFFSET, unselected_exact=exact,
        physical_uniform_grid=dict(sites=len(times), hz=float(1/(times[1]-times[0])), start=float(times[0]), end=float(times[-1])),
        material_group_counts={name: len(ids) for name, ids in groups.items()},
        rms_derivatives_mm=metric, ratios=ratios, maximum_whole_skin_difference_mm=max_motion,
        angular_derivatives_identical_constant_offset=True, geometry_audited=False, naturalness_validated=False,
        exterior_joins_validated=False, continuous_time_certified=False, rig_promoted=False, performance_accepted=False)
    args.out.parent.mkdir(parents=True, exist_ok=True); publish(args.out, result)
    print(json.dumps(dict(ratios=ratios, maximum_whole_skin_difference_mm=max_motion)))
    print('BEND_BALANCE_MATCHED_MATERIAL_DERIVATIVES_MEASURED; NOT_SMOOTHNESS_ACCEPTANCE')


if __name__ == '__main__':
    main()
