"""Measure frozen normal-size matched challenge; no performance acceptance claim."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
# This historical report module sets a scale-1 diagnostic on import. Override
# it before constructing any audit rigs; every evaluated pose is tagged .7284.
from lab.hand_order_report import metrics
from blockout.rig.hand import HandRig
from blockout.rig.skeleton import Skeleton, hand_scale
from blockout.piano_geometry import scene_from_animation


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def local_pads(animation, side):
    hands = [frame['hands'][side] for frame in animation['frames']]
    pads = np.asarray([hand['pads'] for hand in hands])
    pos = np.asarray([hand['root']['pos'] for hand in hands])
    rotation = np.asarray([hand['root']['rot'] for hand in hands])
    return np.einsum('nij,nfi->nfj', rotation, pads - pos[:, None, :])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('challenge', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.challenge, args.directory, args.output = (p.resolve() for p in (args.challenge, args.directory, args.output))
    if any(not p.is_relative_to(ROOT) for p in (args.challenge, args.directory, args.output)):
        parser.error('Input and output paths must be inside the repository')
    challenge = json.loads(args.challenge.read_text())
    os.environ['HAND_SCALE'] = str(challenge['hand_scale'])
    animations, records, originals = {}, {}, {}
    modes = ('planned', 'fixed_carry')
    frozen_unchanged = all(sha(ROOT / p) == h for p, h in challenge['input_sha256'].items())
    if not frozen_unchanged:
        raise ValueError('Frozen challenge sources changed; do not pool experiments across code states')
    for mode in modes:
        path = args.directory / f'{mode}.anim.json'
        animation = json.loads(path.read_text())
        notes_path = path.with_suffix('.notes.json')
        notes = json.loads(notes_path.read_text())
        if (animation['hand_scale'] != challenge['hand_scale']
                or animation['start'] != challenge['start'] or animation['fps'] != challenge['fps']
                or len(animation['frames']) != round(challenge['duration_seconds'] * challenge['fps'])
                or animation['experiment_provenance']['source_midi'] != challenge['song']['midi']):
            raise ValueError('Challenge dimensions or source identity differ')
        provenance = animation['experiment_provenance']
        if not provenance['whole_score_compiled'] or not provenance['original_score_unchanged']:
            raise ValueError('Complete-score compilation and original note identity required')
        animations[mode], originals[mode] = animation, notes
        maximum_fk_mm, maximum_pad_mm, lengths = 0., 0., {}
        for side in ('L', 'R'):
            rig = HandRig(side)
            sk = rig.sk
            lengths[side] = dict(scale=sk.scale,
                wrist_middle_chain_mm=1000 * (np.linalg.norm(sk.h0['finger3-1']-sk.h0['wrist'])
                    + sum(sk.L[f'finger3-{s}'] for s in (1, 2, 3))),
                long_mcp2_to_mcp5_mm=1000 * np.linalg.norm(sk.h0['finger2-1']-sk.h0['finger5-1']))
            for frame in animation['frames']:
                hand = frame['hands'][side]
                q = np.array([hand['angles'][b][d] for chain in rig.chains for b, d, *_ in chain.dofs])
                vector = np.r_[hand['root']['pos'], np.zeros(3), q]
                _, _, joints = rig.points(vector, np.array(hand['root']['rot']))
                pads = np.asarray(rig.effectors(joints, rig._rots))
                maximum_fk_mm = max(maximum_fk_mm, float(np.max(np.linalg.norm(np.asarray(joints)-hand['fingers'], axis=2)))*1000)
                maximum_pad_mm = max(maximum_pad_mm, float(np.max(np.linalg.norm(pads-hand['pads'], axis=1)))*1000)
        records[mode] = dict(animation=str(path.relative_to(ROOT)), animation_sha256=sha(path),
            notes=str(notes_path.relative_to(ROOT)), notes_sha256=sha(notes_path),
            metrics=metrics(animation, notes), measured_geometry=lengths,
            saved_fk_residual_mm=maximum_fk_mm, saved_pad_residual_mm=maximum_pad_mm,
            proxy_diagnostics=animation['qa'], solved_motion={},
            provenance=provenance)
    baseline, treatment = [animations[mode] for mode in modes]
    pair_keys = ('fingering', 'scheduled_note_events', 'hand_order', 'key_action_ledger')
    identities = {key: baseline[key] == treatment[key] for key in pair_keys if key != 'hand_order'}
    identities['ownership'] = baseline['hand_order']['ownership'] == treatment['hand_order']['ownership']
    identities['original_notes'] = originals['planned'] == originals['fixed_carry']
    identities['code_and_source_hashes'] = baseline['experiment_provenance']['input_sha256'] == treatment['experiment_provenance']['input_sha256']
    identities['assigned_keys_activation'] = all(
        a['hands'][s]['assigned_keys'] == b['hands'][s]['assigned_keys'] and
        a['hands'][s]['activation'] == b['hands'][s]['activation']
        for a, b in zip(baseline['frames'], treatment['frames']) for s in ('L', 'R'))
    identities['times'] = [f['t'] for f in baseline['frames']] == [f['t'] for f in treatment['frames']]
    # The sole factor changes three disabled-by-default flags as one compound
    # helper (carry enabled + fixed-wrist-only). All other budgets are identical.
    changes = {k: [baseline['experiment_provenance']['overrides'][k], v]
               for k, v in treatment['experiment_provenance']['overrides'].items()
               if baseline['experiment_provenance']['overrides'][k] != v}
    identities['sole_factor_flags'] = set(changes) == {'SOLVED_FREE_CARRY', 'SOLVED_CARRY_FIXED_WRIST'}
    root_differences = {}
    for side in ('L', 'R'):
        common = np.ones((len(baseline['frames']), 5), dtype=bool)
        for animation in animations.values():
            common &= np.asarray([[p is None and h['activation'][f] < .05
                       for f, p in enumerate(h['assigned_keys'])]
                       for h in (frame['hands'][side] for frame in animation['frames'])])
        pairs = common[1:] & common[:-1]
        for mode, animation in animations.items():
            local = local_pads(animation, side)
            delta = np.diff(local, axis=0)
            records[mode]['solved_motion'][side] = dict(digit_order=['thumb', 'index', 'middle', 'ring', 'little'],
                wrist_local_path_3d_mm=(np.linalg.norm(delta, axis=2).sum(0)*1000).tolist(),
                wrist_local_vertical_path_mm=(np.abs(delta[:, :, 2]).sum(0)*1000).tolist(),
                identical_off_duty_pairs=pairs.sum(0).tolist(),
                common_off_duty_3d_path_mm=((np.linalg.norm(delta, axis=2)*pairs).sum(0)*1000).tolist(),
                sampled_local_pad_acceleration_max_m_s2=float(np.linalg.norm(np.diff(local, n=2, axis=0), axis=2).max()*animation['fps']**2),
                scope='Achieved sampled path, not energy or physiological comfort; acceleration is wrist-local, sampling-sensitive.')
        p = np.asarray([f['hands'][side]['root']['pos'] for f in baseline['frames']])
        c = np.asarray([f['hands'][side]['root']['pos'] for f in treatment['frames']])
        r = np.asarray([f['hands'][side]['root']['rot'] for f in baseline['frames']])
        s = np.asarray([f['hands'][side]['root']['rot'] for f in treatment['frames']])
        root_differences[side] = dict(maximum_translation_difference_mm=float(np.linalg.norm(c-p, axis=1).max()*1000),
            maximum_rotation_matrix_difference=float(np.abs(s-r).max()))
    hold_changes = []
    for p, c in zip(records['planned']['metrics']['holds'], records['fixed_carry']['metrics']['holds']):
        if (p['note'], p['samples']) != (c['note'], c['samples']):
            raise ValueError('Held-note sample identity changed')
        if p['supported'] != c['supported']:
            hold_changes.append(dict(note=p['note'], pitch=p['pitch'], required=p['samples'],
                baseline=p['supported'], candidate=c['supported'], delta=c['supported']-p['supported']))
    # One event-nearest anchor + one baseline proxy-worst anchor, never selected
    # by treatment success. Use the same instants for both actual-surface audits.
    onsets = records['planned']['metrics']['onsets']
    first_onset = min(n['onset'] for n in onsets) if onsets else baseline['start']
    times = baseline['start'] + np.asarray([f['t'] for f in baseline['frames']])
    first_anchor = int(np.argmin(abs(times-first_onset)))
    pad_depth = []
    for frame in baseline['frames']:
        pads = np.concatenate([frame['hands'][s]['pads'] for s in ('L', 'R')])
        distance, _ = scene_from_animation(baseline, frame, music_desk=True).closest(pads)
        pad_depth.append(float(max(0., -distance.min())*1000))
    worst_anchor = int(np.argmax(pad_depth))
    anchors = sorted({first_anchor, worst_anchor})
    if len(anchors) < 2:
        anchors.append((first_anchor + len(times)//2) % len(times)); anchors.sort()
    report = dict(schema='normal-sized-repertoire-challenge/v1', status='measured',
        challenge=str(args.challenge.relative_to(ROOT)), challenge_sha256=sha(args.challenge),
        scope='Matched 3.5 s Brahms validation composition, complete-score planning, regenerated normal-size geometry.',
        frozen_sources_unchanged=frozen_unchanged, identities=identities, changed_overrides=changes,
        saved_wrist_differences=root_differences, original_hold_changes=hold_changes, records=records,
        selected_surface_frames=anchors,
        selection_rule='First original onset nearest frame + baseline worst instrument pad-depth; fallback opposite half if duplicate',
        baseline_pad_penetration_mm=pad_depth, full_performance_accepted=False,
        carry_promoted=False, geometry_only_default_change=True,
        limitations=['No quantitative photo fit', 'Short validation passage not whole repertoire',
            'No physiological comfort/force/energy claim', 'Key depth is not sound/action/retrigger validity',
            'Sparse actual skin audit pending; no continuous-clearance proof'])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as stream:
        stream.write(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(status=report['status'], identities=identities, selected_surface_frames=anchors,
        wrist_differences=root_differences, scores={m:{k:records[m]['metrics'][k] for k in
        ('original_score_onsets', 'onset_passes', 'original_score_hold_samples', 'supported_hold_samples',
         'maximum_joint_speed_rad_s', 'maximum_arm_length_error_mm')} for m in modes}), indent=2))


if __name__ == '__main__':
    main()
