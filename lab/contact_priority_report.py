"""Independent saved-coordinate contact-priority report; no full rig acceptance.

Reads immutable generation identities, original score metrics, FK/pad geometry
and exported primary/secondary observations. No trial is filtered by its score.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from lab.hand_order_report import metrics
from lab.normal_hand_report import local_pads
from blockout.contact import key_depth, on_key
from blockout.piano_geometry import scene_from_animation
from blockout.rig.hand import HandRig

REFERENCE = ROOT / 'lab/references/contact_priority_20261013'
ART = ROOT / 'artifacts/realism/contact_priority_20261013'
MODES = ('planned', 'unlocked', 'locked')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def differences(a, b):
    if len(a) != len(b):
        raise ValueError('Original note metric identity changed')
    changes = []
    for x, y in zip(a, b):
        if (x['note'], x['samples']) != (y['note'], y['samples']):
            raise ValueError('Original hold sample identity changed')
        if x['supported'] != y['supported']:
            changes.append(dict(note=x['note'], pitch=x['pitch'], start=x['start'], end=x['end'],
                samples=x['samples'], baseline=x['supported'], candidate=y['supported'],
                delta=y['supported']-x['supported']))
    return changes


def hierarchy_measure(animation):
    keys = {k['pitch']: k for k in animation['keyboard']}
    witnesses, count = [], 0
    support_losses = 0
    maximum_delta, maximum_locked_q_delta = 0., 0.
    maximum_report_residual = 0.
    for i, fr in enumerate(animation['frames']):
        for side in ('L', 'R'):
            h = fr['hands'][side]
            d = h.get('contact_priority')
            if not isinstance(d, dict):
                raise ValueError('Missing exported primary/secondary observation')
            expected = [f for f, p in enumerate(h['assigned_keys']) if p is not None]
            if d['assigned_digits'] != expected:
                raise ValueError('Hierarchy assignment identity changed')
            if animation['control_experiment']['contact_lock_assigned'] and d['locked_digits'] != expected:
                raise ValueError('Not every assigned digit was locked')
            if not animation['control_experiment']['contact_lock_assigned'] and d['locked_digits']:
                raise ValueError('Unlocked control actually locks digits')
            primary, secondary = np.asarray(d['primary_pads']), np.asarray(h['pads'])
            if primary.shape != (5, 3) or not np.isfinite(primary).all():
                raise ValueError('Invalid primary pads')
            displacement = np.linalg.norm(secondary-primary, axis=1)*1000
            maximum_report_residual = max(maximum_report_residual,
                float(np.max(np.abs(displacement-np.asarray(d['secondary_pad_displacement_mm'])))))
            maximum_locked_q_delta = max(maximum_locked_q_delta, d['maximum_locked_coordinate_change'])
            for f in expected:
                count += 1
                p = h['assigned_keys'][f]
                before = key_depth(p, primary[f], keys, .010)
                after = key_depth(p, secondary[f], keys, .010)
                lost = before >= .5 and after < .5
                support_losses += int(lost)
                maximum_delta = max(maximum_delta, displacement[f])
                if lost:
                    witnesses.append(dict(frame=i, hand=side, finger=f, pitch=p,
                        primary_depth=before, secondary_depth=after,
                        primary_pad=primary[f].tolist(), secondary_pad=secondary[f].tolist(),
                        primary_on_key=on_key(p, primary[f], keys), secondary_on_key=on_key(p, secondary[f], keys),
                        assigned_displacement_mm=float(displacement[f])))
    return dict(assigned_secondary_checks=count, primary_supported_to_secondary_unsupported=support_losses,
        maximum_assigned_pad_displacement_mm=maximum_delta,
        maximum_exported_locked_coordinate_change=maximum_locked_q_delta,
        maximum_displacement_report_residual_mm=maximum_report_residual,
        support_loss_witnesses=witnesses,
        scope='All assigned preparation/attack/hold/release states; same final solver invocation only. Not contact against previous frame or another treatment trajectory.')


def main():
    manifest = REFERENCE / 'experiment.json'
    experiment = json.loads(manifest.read_text())
    receipts = json.loads((REFERENCE / 'generation_receipts.json').read_text())
    if receipts['experiment_sha256'] != sha(manifest) or not receipts['code_unchanged_during_run']:
        raise ValueError('Generation freeze failed')
    if any(r['exit_code'] for r in receipts['receipts']):
        raise ValueError('Missing trials; retain failure, do not skip or pool')
    if not all(sha(ROOT / p) == h for p, h in experiment['input_sha256'].items()):
        raise ValueError('Frozen generation sources changed before measurement')
    cases = []
    for case in experiment['cases']:
        os.environ['HAND_SCALE'] = str(case['hand_scale'])
        animations, notes, records = {}, {}, {}
        for mode in MODES:
            source = ART / case['id'] / f'{mode}.anim.json'
            animation = json.loads(source.read_text())
            npath = source.with_suffix('.notes.json')
            original = json.loads(npath.read_text())
            provenance = animation['experiment_provenance']
            if (animation['hand_scale'] != case['hand_scale'] or animation['start'] != case['start']
                    or animation['fps'] != case['fps'] or len(animation['frames']) != round(case['seconds']*case['fps'])
                    or provenance['source_midi'] != case['song']['midi']
                    or not provenance['whole_score_compiled'] or not provenance['original_score_unchanged']):
                raise ValueError('Source/music/dimension identity mismatch')
            animations[mode], notes[mode] = animation, original
            fk, pad = 0., 0.
            for side in ('L', 'R'):
                rig = HandRig(side)
                for fr in animation['frames']:
                    h = fr['hands'][side]
                    q = np.array([h['angles'][b][d] for ch in rig.chains for b, d, *_ in ch.dofs])
                    x = np.r_[h['root']['pos'], np.zeros(3), q]
                    _, _, points = rig.points(x, np.asarray(h['root']['rot']))
                    pads = np.asarray(rig.effectors(points, rig._rots))
                    fk = max(fk, float(np.linalg.norm(np.asarray(points)-h['fingers'], axis=2).max())*1000)
                    pad = max(pad, float(np.linalg.norm(pads-h['pads'], axis=1).max())*1000)
            records[mode] = dict(animation=str(source.relative_to(ROOT)), animation_sha256=sha(source),
                original_notes=str(npath.relative_to(ROOT)), original_notes_sha256=sha(npath),
                metrics=metrics(animation, original), saved_fk_residual_mm=fk, saved_pad_residual_mm=pad,
                wall_seconds=provenance['seconds'], provenance=provenance, motion={},
                hierarchy=hierarchy_measure(animation) if mode != 'planned' else None)
        baseline = animations['planned']
        identities = {}
        for mode in ('unlocked', 'locked'):
            treatment = animations[mode]
            identities[mode] = {k: baseline[k] == treatment[k] for k in
                ('fingering', 'scheduled_note_events', 'key_action_ledger')}
            identities[mode].update(original_notes=notes['planned'] == notes[mode],
                ownership=baseline['hand_order']['ownership'] == treatment['hand_order']['ownership'],
                code_source_hashes=baseline['experiment_provenance']['input_sha256'] == treatment['experiment_provenance']['input_sha256'],
                assigned_keys_activation=all(a['hands'][s]['assigned_keys'] == b['hands'][s]['assigned_keys'] and
                    a['hands'][s]['activation'] == b['hands'][s]['activation']
                    for a, b in zip(baseline['frames'], treatment['frames']) for s in ('L', 'R')),
                times=[f['t'] for f in baseline['frames']] == [f['t'] for f in treatment['frames']])
        unlocked, locked = (animations[m] for m in ('unlocked', 'locked'))
        changes = {k: [unlocked['experiment_provenance']['overrides'][k], v]
            for k, v in locked['experiment_provenance']['overrides'].items()
            if unlocked['experiment_provenance']['overrides'][k] != v}
        identities['sole_unlocked_locked_flag'] = set(changes) == {'CONTACT_LOCK_ASSIGNED'}
        if not all(all(v.values()) if isinstance(v, dict) else v for v in identities.values()):
            raise ValueError('Matched experimental identity differs')
        wrist_differences = {}
        for side in ('L', 'R'):
            common = np.ones((len(baseline['frames']), 5), bool)
            for animation in animations.values():
                common &= np.asarray([[p is None and h['activation'][f] < .05 for f, p in enumerate(h['assigned_keys'])]
                    for h in (fr['hands'][side] for fr in animation['frames'])])
            pairs = common[1:] & common[:-1]
            for mode, animation in animations.items():
                local = local_pads(animation, side)
                delta = np.diff(local, axis=0)
                records[mode]['motion'][side] = dict(common_idle_pairs=pairs.sum(0).tolist(),
                    common_idle_path_mm=((np.linalg.norm(delta, axis=2)*pairs).sum(0)*1000).tolist(),
                    all_digits_local_path_mm=(np.linalg.norm(delta, axis=2).sum(0)*1000).tolist(),
                    sampled_local_pad_acceleration_max_m_s2=float(np.linalg.norm(np.diff(local, n=2, axis=0), axis=2).max()*case['fps']**2),
                    scope='Same idle pairs across all three treatments. Sampled wrist-local path/acceleration, not energy or comfort.')
            p = np.asarray([f['hands'][side]['root']['pos'] for f in baseline['frames']])
            r = np.asarray([f['hands'][side]['root']['rot'] for f in baseline['frames']])
            wrist_differences[side] = {m: dict(maximum_translation_difference_mm=float(np.linalg.norm(
                np.asarray([f['hands'][side]['root']['pos'] for f in a['frames']])-p, axis=1).max()*1000),
                maximum_rotation_matrix_difference=float(np.abs(np.asarray([f['hands'][side]['root']['rot'] for f in a['frames']])-r).max()))
                for m, a in animations.items() if m != 'planned'}
        holds = {m: differences(records['planned']['metrics']['holds'], records[m]['metrics']['holds']) for m in ('unlocked', 'locked')}
        holds['locked_vs_unlocked'] = differences(records['unlocked']['metrics']['holds'], records['locked']['metrics']['holds'])
        times = baseline['start'] + np.asarray([f['t'] for f in baseline['frames']])
        first = min((n['onset'] for n in records['planned']['metrics']['onsets']), default=baseline['start'])
        anchor = int(np.argmin(abs(times-first)))
        depths = []
        for fr in baseline['frames']:
            pads = np.concatenate([fr['hands'][s]['pads'] for s in ('L', 'R')])
            distance, _ = scene_from_animation(baseline, fr, music_desk=True).closest(pads)
            depths.append(float(max(0., -distance.min())*1000))
        anchors = {anchor, int(np.argmax(depths))}
        if case['id'] == 'brahms_regression':
            anchors.add(32)
        if len(anchors) == 1:
            anchors.add((anchor+len(times)//2) % len(times))
        cases.append(dict(case=case, identities=identities, sole_factor_flags=changes,
            original_hold_changes=holds, saved_wrist_differences=wrist_differences,
            selected_surface_frames=sorted(anchors), baseline_instrument_pad_depth_mm=depths,
            records=records, performance_accepted=False, hierarchy_promoted=False))
    report = dict(schema='contact-priority-motion-report/v1', status='reported', cases=cases,
        experiment=str(manifest.relative_to(ROOT)), experiment_sha256=sha(manifest),
        generation_receipts_sha256=sha(REFERENCE / 'generation_receipts.json'),
        measured_code_sha256={str(p.relative_to(ROOT)): sha(p) for p in
            (Path(__file__), ROOT / 'lab/hand_order_report.py', ROOT / 'lab/normal_hand_report.py',
             ROOT / 'blockout/contact.py', ROOT / 'blockout/piano_geometry.py')},
        extra_primary_stage_in_unlocked_and_locked=True, no_equal_total_compute_claim=True,
        performance_accepted=False, hierarchy_promoted=False,
        limitations=['3.5-second sampled windows, not complete scores', 'Primary solver contact can remain infeasible',
            'Primary pad export is instrumentation; saved final pad is independently reconstructed',
            'Surface parity/self/instrument verification separate and pending', 'No physiological comfort, forces, action/retrigger or CCD proof'])
    output = ROOT / 'lab/realism_results/contact_priority_20261013.motion.json'
    with output.open('x') as stream:
        stream.write(json.dumps(report, indent=2) + '\n')
    for c in cases:
        print(json.dumps(dict(case=c['case']['id'], song=c['case']['song']['id'],
            surface_frames=c['selected_surface_frames'], identities=c['identities'],
            scores={m: {k: r['metrics'][k] for k in ('original_score_onsets', 'onset_passes',
                'original_score_hold_samples', 'supported_hold_samples', 'maximum_joint_speed_rad_s')}
                for m, r in c['records'].items()}, hierarchy={m: {k: r['hierarchy'][k] for k in
                    ('assigned_secondary_checks', 'primary_supported_to_secondary_unsupported', 'maximum_assigned_pad_displacement_mm')}
                    for m, r in c['records'].items() if r['hierarchy'] is not None}), indent=2))


if __name__ == '__main__':
    main()
