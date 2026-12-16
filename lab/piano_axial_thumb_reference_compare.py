"""Package exact static thumb-reference comparisons, never a trajectory.

All four poses have the same score time, wrist, nonthumb and left hand. Saved
key actions are freshly measured; inherited producer booleans are not admitted.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np

from blockout.skin import Skin, ASSET
from blockout import human_score as hs
from lab.piano_axial_skin import AxialSkin
from lab.piano_axial_thumb_reference import KEYS, thumb_measures
from lab import piano_phase_skin_refit as refit
from lab.short_hand_continuous_skin_repair import surface_geometry


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_bound(directory):
    raw = (directory/'samples.anim.json').read_bytes()
    report = json.loads((directory/'RESULT.json').read_bytes())
    if hashlib.sha256(raw).hexdigest() != report['samples_sha256']:
        raise ValueError('Parent samples changed')
    return json.loads(raw)


def read_trial(directory):
    report = json.loads((directory/'RESULT.json').read_bytes())
    for name, expected in report['inputs'].items():
        if sha(name) != expected:
            raise ValueError('Trial dependency changed: '+name)
    output = report['candidate_outputs']['strong']
    path = Path(output['path'])
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != output['sha256']:
        raise ValueError('Exact trial output changed')
    animation = json.loads(raw)
    if len(animation['frames']) != 1:
        raise ValueError('Exactly one trial frame required')
    return animation, path


def frozen_hand(hand):
    hand = copy.deepcopy(hand)
    for bone in ('finger1-1', 'finger1-2', 'finger1-3'):
        hand['angles'].pop(bone)
    for field in ('fingers', 'pads'):
        hand[field] = hand[field][1:]
    return hand


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('parent', type=Path)
    p.add_argument('nonextended', type=Path)
    p.add_argument('original_trial', type=Path)
    p.add_argument('nonextended_trial', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    parent, nonextended = read_bound(args.parent), read_bound(args.nonextended)
    original_trial, original_path = read_trial(args.original_trial)
    nonextended_trial, nonextended_path = read_trial(args.nonextended_trial)
    if len(nonextended['frames']) != 1:
        raise ValueError('Single static nonextended seed required')
    labels = ['parent', 'nonextended', 'reference_original_seed', 'reference_nonextended_seed']
    frames = [copy.deepcopy(parent['frames'][-1]),
              copy.deepcopy(nonextended['frames'][0]),
              copy.deepcopy(original_trial['frames'][0]),
              copy.deepcopy(nonextended_trial['frames'][0])]
    files = [Path(__file__), ASSET, Path(hs.REF), Path(hs.__file__), Path(refit.__file__),
             Path(__file__).with_name('piano_axial_thumb_reference.py'),
             Path(__file__).with_name('piano_axial_skin.py'), original_path, nonextended_path]
    for d in (args.parent, args.nonextended, args.original_trial, args.nonextended_trial):
        files.append(d/'RESULT.json')
    files += [args.parent/'samples.anim.json', args.nonextended/'samples.anim.json']
    inputs = {str(f.resolve()): sha(f) for f in files}
    if any(a['hand_scale'] != parent['hand_scale'] or a['start'] != parent['start']
           for a in (nonextended, original_trial, nonextended_trial)):
        raise ValueError('Comparison scale/score origin differs')
    for frame in frames[1:]:
        if (frame['t'] != frames[0]['t'] or frame['hands']['L'] != frames[0]['hands']['L']
                or frame['body'] != frames[0]['body']
                or frozen_hand(frame['hands']['R']) != frozen_hand(frames[0]['hands']['R'])):
            raise ValueError('A nonselected comparison degree of freedom changed')
    args.out.mkdir(parents=True, exist_ok=False)
    skins = {s: Skin(s, scale=parent['hand_scale']) for s in 'LR'}
    axial = AxialSkin('R', scale=parent['hand_scale'])
    surface, distal = surface_geometry(axial)
    ids = np.concatenate([sk.vertex_ids for sk in skins.values()])
    with np.load(ASSET, allow_pickle=False) as asset:
        if not np.array_equal(np.sort(ids), np.arange(len(asset['vertices']))):
            raise ValueError('Complete skin partition required')
    reference = json.loads(Path(hs.REF).read_bytes())
    target = np.array([reference['measures'][k]['pooled']['p50'] for k in KEYS])
    sigma = np.array([max(5., (reference['measures'][k]['pooled']['p75']
                             - reference['measures'][k]['pooled']['p25'])/1.35) for k in KEYS])
    rows, checks = [], []
    prior_distal = None
    for i, (label, frame) in enumerate(zip(labels, frames)):
        hand = frame['hands']['R']
        vertices = surface[0]@axial.from_frame(hand)
        if prior_distal is None:
            prior_distal = [vertices[distal[d][0]].copy() for d in (2, 3, 4, 5)]
        elif not all(np.array_equal(vertices[distal[d][0]], v)
                     for d, v in zip((2, 3, 4, 5), prior_distal)):
            raise ValueError('Nonthumb support stencil changed')
        action = refit.evaluate(parent, frame, 'R', hand, axial, surface, distal)
        if refit.duties(parent, parent['start']+frame['t'], 'R') != [(0, 69)]:
            raise ValueError('Comparison duty differs from original A4 hold')
        if not any(r['digit'] == 1 and r['pitch'] == 69 and r['supported'] and r['depth'] >= .8
                   for r in action['per_digit']):
            raise ValueError('Saved comparison lacks A4 support')
        if (action['achieved_scene']['triangle_box_pairs']
                or action['achieved_scene']['max_penetration_mm'] > .01
                or any(v >= .5 for k, v in action['actions'].items() if k != '69')):
            raise ValueError('Fresh comparison key-contact check failed')
        frame['keys'] = action['actions']
        original, corrected = np.empty((len(ids), 3)), np.empty((len(ids), 3))
        for side, skin in skins.items():
            original[skin.vertex_ids] = skin.from_frame(frame['hands'][side])
            corrected[skin.vertex_ids] = (axial if side == 'R' else skin).from_frame(frame['hands'][side])
        if not np.isfinite(original).all() or not np.isfinite(corrected).all():
            raise ValueError('Nonfinite base export')
        np.savez_compressed(args.out/f'BASE_f{i}.npz', original=original, corrected=corrected)
        values = thumb_measures(hand)
        rows.append(dict(index=i, label=label, score_time=parent['start']+frame['t'],
                         geometric_thumb_degrees=dict(zip(KEYS, values.tolist())),
                         normalized_reference_residual=float(np.linalg.norm((values-target)/sigma)),
                         contacts=action))
        checks.append(dict(frame=i, achieved_actions=frame['keys']))
    animation = copy.deepcopy(parent)
    for k in ('qa', 'validation', 'performance_accepted'):
        animation.pop(k, None)
    animation['frames'] = frames
    animation['lab_diagnostic'] = dict(production=False, static_comparison=True,
        labels=labels, same_score_time=True, NOT_A_TRAJECTORY=True,
        naturalness_accepted=False, source_joins_validated=False)
    samples = args.out/'samples.anim.json'
    samples.write_text(json.dumps(animation, allow_nan=False))
    (args.out/'RENDER_CHECKS.json').write_text(json.dumps(dict(status='reported',
        source_sha256=sha(samples), rows=checks)))
    if inputs != {str(f.resolve()): sha(f) for f in files}:
        raise ValueError('Input changed during comparison packaging')
    with (args.out/'RESULT.json').open('x') as f:
        json.dump(dict(status='reported', inputs=inputs, samples_sha256=sha(samples),
            rows=rows, skin_policy=axial.lab_policy,
            scope='Four static exact comparisons at ONE score time; NOT a motion sequence',
            other_dofs_exact=True, prior_producer_gates_transferred=False,
            static_gates_require_independent_audit=True, promoted=False,
            naturalness_accepted=False, continuous_clearance_proven=False), f, indent=2, allow_nan=False)
    print('REFERENCE_COMPARISON_PACKAGED', len(rows), 'static poses, no motion claim', flush=True)


if __name__ == '__main__':
    main()
