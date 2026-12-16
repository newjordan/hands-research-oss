"""Freeze periodic, seeded whole-composition challenges before viewing rig results.

This selects an evaluation passage, not a new training pose. A failed or empty
case is retained; rerunning with the same seed/candidate returns the same draw.
Use lab/composure_trial.py to solve every listed treatment without redrawing.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blockout import midi, feeling


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(output, candidate_index, seconds=3.5, split='validation', manifest_path=None):
    # Existing callers keep the original pool identity. Expanded, independently
    # sourced pools must be explicit so old frozen draws remain reproducible.
    manifest_path = (ROOT / 'lab/rig_repertoire.json' if manifest_path is None
                     else Path(manifest_path).resolve())
    manifest_path.relative_to(ROOT)  # Reproducible input hashes are repository-relative.
    manifest = json.loads(manifest_path.read_text())
    cadence = manifest['challenge_every_candidates']
    if candidate_index <= 0 or not math.isfinite(seconds) or seconds <= .25:
        raise ValueError('Positive candidate index and passage longer than .25 s required')
    if candidate_index % cadence:
        raise ValueError(f'Challenge is due every {cadence} candidates; do not substitute an easier draw')
    pool = sorted((s for s in manifest['songs'] if s['split'] == split), key=lambda s: s['id'])
    if not pool:
        raise ValueError('Empty challenge song pool')
    # Each epoch has a fresh reproducible permutation. No passage-level leakage
    # from the Suite is called an independent held-out composition.
    development = {f for song in manifest['songs'] if song['split'] == 'development'
                   for f in song['source_families']}
    if split == 'validation' and any(development.intersection(s['source_families']) for s in pool):
        raise ValueError('Validation composition shares source material with development')
    slot = candidate_index // cadence - 1
    epoch, position = divmod(slot, len(pool))
    rng = random.Random(manifest['seed'] + epoch)
    rng.shuffle(pool)
    song = pool[position]
    source = ROOT / song['midi']
    notes = midi.read(str(source))
    chart_path = ROOT / song['feeling'] if song.get('feeling') else None
    if chart_path:
        _, downbeats = midi.beats(str(source), 1.)
        notes, _ = feeling.perform(notes, feeling.Chart(str(chart_path), downbeats), 0)
    end = max((n.end for n in notes), default=0.)
    # Unique chronological onset anchors make simultaneous chords one draw.
    # No shape, density, reach or current controller outcome filters apply.
    anchors = sorted({float(n.start) for n in notes if .5 <= n.start <= end - seconds})
    start = random.Random(manifest['seed'] + 1000003 * slot).choice(anchors) if anchors else None
    tracked = list((ROOT / 'blockout').rglob('*.py')) + list((ROOT / 'blockout/rig').glob('*.json'))
    tracked += [ROOT / 'blockout/hand_model/skeleton.json', ROOT / 'blockout/hand_model/mpfb_hands.blend',
                ROOT / 'blockout/hand_model/skin_bind.npz', ROOT / 'lab/composure_trial.py',
                Path(__file__), manifest_path, source,
                ROOT / 'lab/references/normal_hand_20261013/PROTOCOL.md']
    if chart_path:
        tracked.append(chart_path)
    hashes = {str(p.relative_to(ROOT)): sha(p) for p in sorted(set(tracked)) if p.is_file()}
    result = dict(schema='piano-rig-frozen-challenge/v1', status='selected' if anchors else 'empty',
        candidate_index=candidate_index, cadence=cadence, split=split, seed=manifest['seed'],
        epoch=epoch, epoch_position=position, epoch_song_order=[s['id'] for s in pool], song=song,
        selection='Uniform song permutation per epoch; uniform unique eligible onset, no result-based redraw',
        eligible_anchor_count=len(anchors), start=start, duration_seconds=seconds, fps=24,
        hand_scale=.7284, source_end_seconds=end, input_sha256=hashes,
        treatments={'planned': ['--formation'],
                    'fixed_carry': ['--formation', '--solved-carry', '--fixed-wrist-carry']},
        scope='Diagnostic validation challenge, not certified historically unseen or a whole-score acceptance',
        no_promotion_without=['original onsets and holds', 'joint/arm/rate bounds', 'actual surface clearance',
                              'continuous path', 'human form review'])
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(result, indent=2) + '\n'
    # Exclusive creation: frozen draws cannot be replaced after inspecting a failure.
    if output.exists():
        if output.read_text() != payload:
            raise ValueError('Frozen challenge differs; use a new explicit candidate identity')
    else:
        with output.open('x') as stream:
            stream.write(payload)
    print(json.dumps({k: result[k] for k in ('status', 'candidate_index', 'song', 'start', 'duration_seconds',
                                           'hand_scale', 'eligible_anchor_count')}, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--candidate-index', type=int, required=True)
    parser.add_argument('--seconds', type=float, default=3.5)
    parser.add_argument('--split', choices=['development', 'validation'], default='validation')
    parser.add_argument('--manifest', type=Path, help='Explicit versioned pool; original pool is the default')
    args = parser.parse_args()
    freeze(args.output, args.candidate_index, args.seconds, args.split, args.manifest)


if __name__ == '__main__':
    main()
