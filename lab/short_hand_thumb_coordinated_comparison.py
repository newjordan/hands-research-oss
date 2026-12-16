"""Matched actual comparison against the previous measured selected thumb pose.

No new geometry verdict here: the old selected correction is the comparator,
not the stiffer uncorrected source. Keep equal cameras/clock and pin sources.
"""
import argparse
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
from lab.short_hand_thumb_quality import load_context, base_frame, thumb_offset
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_thumb_fold_frontier import unchanged
from lab.native_joint_path_trial import publish, sha

PRIOR = ROOT/'artifacts/realism/short_hand_thumb_quality_baseabd_review_v1/candidate/display.anim.json'
NEW = ROOT/'artifacts/realism/short_hand_thumb_coordinated_neg3_review_v1/display.anim.json'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(); out = args.out.resolve()
    if out.exists():
        raise FileExistsError(out)
    context = load_context(); skin = Skin('L', scale=.7284)
    surface = surface_geometry(skin)[0]
    prior, candidate = [json.loads(path.read_text()) for path in (PRIOR, NEW)]
    sites = [(i, k/4) for i in range(8) for k in range(4)]+[(7, 1.)]
    if any(len(a['frames']) != len(sites) for a in (prior, candidate)):
        raise ValueError('Exact chronological 33-site comparator required')
    for k in ('keyboard', 'hand_model_id', 'hand_scale', 'start', 'fps', 'key_action_ledger', 'physical_key_plan'):
        if prior[k] != candidate[k]:
            raise ValueError('Immutable matched metadata: '+k)
    for (i, u), before, after in zip(sites, prior['frames'], candidate['frames']):
        base = base_frame(context, i, u, skin, surface)
        for frame, offset in ((before, [-3, 0, 0, 12]), (after, [-3, -3, 3, 12])):
            if frame != thumb_offset(context[3]['L'], base, np.deg2rad(offset)):
                raise ValueError('Exact selected pose recipe reconstruction required')
        if not unchanged(before, after) or before['t'] != after['t']:
            raise ValueError('Unselected comparator data must stay identical')
    out.mkdir(parents=True, exist_ok=False)
    publish(out/'before.anim.json', prior)
    publish(out/'display.anim.json', candidate)
    publish(out/'COMPARATOR.json', dict(schema='short-hand-thumb-selected-comparator/v1', status='reported',
        input_sha256={str(f.relative_to(ROOT)): sha(f) for f in (Path(__file__), PRIOR, NEW)},
        exact_recipe_reconstructions=66, prior_offset_deg=[-3, 0, 0, 12],
        candidate_offset_deg=[-3, -3, 3, 12], unselected_identity=True,
        geometry_audited=False, naturalness_validated=False, performance_accepted=False, rig_promoted=False))
    print('PREVIOUS_SELECTED_VS_COORDINATED_33_MATCHED_POSES_PASS; NOT_GEOMETRY_VERDICT')
    return True


if __name__ == '__main__':
    raise SystemExit(0 if main() else 2)
