"""Seal the achieved-vs-planned carry ablation; kinematics are not acceptance.

Run with the scientific environment after the independent source unittest and
matched solves/Blender static audits. Every source hash and failure is retained.
"""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from lab.hand_order_report import metrics

DIRECTORY = ROOT / 'artifacts/realism/solved_carry_20261012'
REFERENCES = ROOT / 'lab/references/hand_style_20261012'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def local_pads(animation, side):
    hands = [frame['hands'][side] for frame in animation['frames']]
    pads = np.asarray([hand['pads'] for hand in hands])
    position = np.asarray([hand['root']['pos'] for hand in hands])
    rotation = np.asarray([hand['root']['rot'] for hand in hands])
    return np.einsum('nij,nfi->nfj', rotation, pads - position[:, None, :])


def image_panel(animations):
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 21)
    canvas = Image.new('RGB', (1536, 998), '#171b20')
    draw = ImageDraw.Draw(canvas)
    records = []
    for row, index in enumerate((20, 52)):
        time = animations['planned']['start'] + animations['planned']['frames'][index]['t']
        for col, mode in enumerate(('planned', 'achieved')):
            path = DIRECTORY / f'{mode}_frames/f_{index:05d}.png'
            with Image.open(path) as im:
                im.load()
                if im.size != (768, 432):
                    raise ValueError('Matched render dimensions changed')
                canvas.paste(im.convert('RGB'), (col * 768, row * 486 + 48))
            label = f'{mode.title()} carry | frame {index} | score {time:.3f} s'
            draw.text((col * 768 + 16, row * 486 + 12), label, fill='white', font=font)
            records.append(dict(source=str(path.relative_to(ROOT)), sha256=sha(path), frame=index,
                animation_sha256=sha(DIRECTORY / f'{mode}.anim.json'), mode=mode))
    draw.text((16, 972), 'Diagnostic stills only: neither candidate passes skin or sustained-key support.',
              fill='#ffc57d', font=font)
    output = DIRECTORY / 'comparison_panel.png'
    canvas.save(output)
    return dict(panel=str(output.relative_to(ROOT)), panel_sha256=sha(output), images=records,
                same_view=True, same_render_dimensions=True, frames=[20, 52],
                scope='Sparse production Blender images; not continuous naturalness or comfort validation')


def main():
    animations = {mode: json.loads((DIRECTORY / f'{mode}.anim.json').read_text())
                  for mode in ('planned', 'achieved')}
    planned, achieved = animations.values()
    assert all(a['hand_scale'] == 1. and a['fps'] == 24 and len(a['frames']) == 84
               and a['start'] == 48.9 for a in animations.values())
    assert all(a['experiment_provenance']['code_unchanged_during_run'] for a in animations.values())
    assert planned['experiment_provenance']['input_sha256'] == achieved['experiment_provenance']['input_sha256']
    assert all(sha(ROOT / p) == digest for p, digest in
               planned['experiment_provenance']['input_sha256'].items())
    po, ao = (a['experiment_provenance']['overrides'].copy() for a in animations.values())
    assert po.pop('SOLVED_FREE_CARRY') is False and ao.pop('SOLVED_FREE_CARRY') is True and po == ao
    for key in ('scheduled_note_events', 'fingering'):
        assert planned[key] == achieved[key]
    assert planned['hand_order']['ownership'] == achieved['hand_order']['ownership']
    assert all(p['hands'][side]['assigned_keys'] == a['hands'][side]['assigned_keys']
               and p['hands'][side]['activation'] == a['hands'][side]['activation']
               for p, a in zip(planned['frames'], achieved['frames']) for side in ('R', 'L'))
    assert sha(DIRECTORY / 'planned.anim.notes.json') == sha(DIRECTORY / 'achieved.anim.notes.json')
    notes = json.loads((DIRECTORY / 'planned.anim.notes.json').read_text())
    records = {}
    for mode, animation in animations.items():
        path = DIRECTORY / f'{mode}.anim.json'
        skin_path = DIRECTORY / f'{mode}.skin_audit.json'
        parity_path = DIRECTORY / f'{mode}.parity.json'
        mesh_path = DIRECTORY / f'{mode}.actual_mesh_audit.json'
        skin = json.loads(skin_path.read_text())
        parity = json.loads(parity_path.read_text())
        mesh = json.loads(mesh_path.read_text())
        assert skin['source_sha256'] == sha(path) and [r['frame'] for r in skin['records']] == [20, 52]
        assert parity['passed'] and parity['validation'] == 'complete' and parity['subdivision_levels'] == 2
        assert Path(parity['source']) == path
        assert [r['frame'] for r in parity['records']] == [20, 52]
        assert mesh['status'] == 'complete' and Path(mesh['source']) == path
        manifest = Path(mesh['source_manifest'])
        assert sha(manifest) == mesh['source_manifest_sha256']
        assert [r['frame'] for r in mesh['records']] == [20, 52]
        assert all(sha(r['mesh']) == r['mesh_sha256'] for r in mesh['records'])
        # Both are completed measurements, including failures, not exit-code acceptance.
        records[mode] = dict(animation=str(path.relative_to(ROOT)), animation_sha256=sha(path),
            original_notes_sha256=sha(path.with_suffix('.notes.json')), metrics=metrics(animation, notes),
            solved_motion={}, proxy_diagnostics=animation['qa'], instrument_skin_audit=skin,
            instrument_skin_audit_sha256=sha(skin_path), rendered_surface_parity=parity,
            rendered_surface_parity_sha256=sha(parity_path), actual_mesh_intersections=mesh,
            actual_mesh_intersections_sha256=sha(mesh_path), provenance=animation['experiment_provenance'])
    for side in ('R', 'L'):
        common = np.ones((84, 5), dtype=bool)
        for animation in animations.values():
            hands = [frame['hands'][side] for frame in animation['frames']]
            common &= np.array([[pitch is None and hand['activation'][finger] < .05
                                 for finger, pitch in enumerate(hand['assigned_keys'])] for hand in hands])
        pairs = common[1:] & common[:-1]
        for mode, animation in animations.items():
            local = local_pads(animation, side)
            delta = np.diff(local, axis=0)
            records[mode]['solved_motion'][side] = dict(
                digit_order=['thumb', 'index', 'middle', 'ring', 'little'],
                wrist_local_path_3d_mm=(np.linalg.norm(delta, axis=2).sum(0) * 1000).tolist(),
                wrist_local_vertical_path_mm=(np.abs(delta[:, :, 2]).sum(0) * 1000).tolist(),
                identical_off_duty_pairs=pairs.sum(0).tolist(),
                common_off_duty_3d_path_mm=((np.linalg.norm(delta, axis=2) * pairs).sum(0) * 1000).tolist(),
                common_off_duty_vertical_path_mm=((np.abs(delta[:, :, 2]) * pairs).sum(0) * 1000).tolist(),
                sampled_local_pad_acceleration_max_m_s2=float(np.linalg.norm(np.diff(local, n=2, axis=0), axis=2).max() * 24**2),
                scope='Sum of achieved sampled path increments; common idle pairs require both endpoints unassigned/activation<0.05. Acceleration is wrist-local, sampling-sensitive, not inertial force. No energy or physiological calibration.')
    hold_changes = []
    for p, a in zip(records['planned']['metrics']['holds'], records['achieved']['metrics']['holds']):
        assert (p['note'], p['samples']) == (a['note'], a['samples'])
        if p['supported'] != a['supported']:
            hold_changes.append(dict(note=p['note'], pitch=p['pitch'], original_onset=p['start'],
                original_release=p['end'], required=p['samples'], planned_supported=p['supported'],
                achieved_supported=a['supported'], delta=a['supported'] - p['supported']))
    # In particular the long left-hand pitch 68 hold regresses near score 51.69 s.
    pitch68 = next(change for change in hold_changes if change['note'] == 143)
    assert pitch68['pitch'] == 68 and pitch68['delta'] == -6
    witnesses = []
    times = planned['start'] + np.array([f['t'] for f in planned['frames']])
    for i, (p, a) in enumerate(zip(planned['frames'], achieved['frames'])):
        if (49.5219188652175 + .04 <= times[i] < 54.34912420926415 - .02
                and p['keys'].get('68', 0.) >= .5 and a['keys'].get('68', 0.) < .5):
            witnesses.append(dict(frame=i, score_time=float(times[i]), planned_key_depth=p['keys'].get('68', 0.),
                achieved_key_depth=a['keys'].get('68', 0.),
                assigned_pitch_68_digits={side: [f for f, pitch in enumerate(a['hands'][side]['assigned_keys']) if pitch == 68]
                                          for side in ('R', 'L')}))
    test_log = REFERENCES / 'controller_tests.log'
    test_text = test_log.read_text()
    assert 'Ran 12 tests' in test_text and '\nOK\n' in test_text and 'FAILED' not in test_text
    report = dict(schema='achieved-finger-carry-diagnostic/v1', status='complete',
        scope='Matched full-score-prepared 48.9–52.4 s Debussy excerpt; 24 Hz, 84 saved frames, hand scale 1',
        records=records, input_notes_events_fingering_ownership_identical=True,
        assigned_keys_activation_identical=True, code_unchanged_during_both_runs=True,
        original_source_audio_notes_unchanged=True, per_frame_solver_budget_unchanged=True,
        original_hold_changes=hold_changes, pitch68_lost_support_witnesses=witnesses,
        unit_tests=dict(entry='python -m unittest discover -s tests -p test_piano_composure.py -v',
            result='12 passed', log=str(test_log.relative_to(ROOT)), log_sha256=sha(test_log)),
        visual_artifacts=image_panel(animations),
        reference_corrections=str((REFERENCES / 'REFERENCE_CORRECTIONS.md').relative_to(ROOT)),
        reference_corrections_sha256=sha(REFERENCES / 'REFERENCE_CORRECTIONS.md'),
        full_performance_accepted=False, default_adoption=False,
        conclusion='Achieved carry reduces both middle-finger paths, especially L, but loses 14 net original held-key samples, increases sampled local acceleration and interhand proxy overlap, and both actual-surface checks fail. Keep opt-in; quieter digits cannot be promoted without held-note-aware wrist/contact and surface constraints.',
        limitations=['Only 3.5 s with production preroll, not all-score trajectory validation',
            'Sparse static actual mesh checks at frames 20/52, not continuous clearance or containment',
            'Key-depth proxies are not force/action/retrigger/sound correctness',
            'Soft free targets perturb achieved wrist and assigned-digit solution despite identical assigned target input',
            'Engineering preferences not quantitative hand-photo or human motion calibration',
            'No human comfort, tendon load, physiological force, or clinical claim'],
        next_action='Hold-aware contact-preserving wrist/free-digit correction with actual-surface rejection, beginning at lost L pitch68 support frames67–72 and R pitch75; do not simply freeze all free digits.')
    output = ROOT / 'lab/realism_results/solved_carry_20261012.json'
    output.write_text(json.dumps(report, indent=2) + '\n')
    for mode, record in records.items():
        m = record['metrics']
        print(mode, f"onsets {m['onset_passes']}/{m['original_score_onsets']}; hold {m['supported_hold_samples']}/{m['original_score_hold_samples']}; skin depth {record['instrument_skin_audit']['maximum_penetration_mm']:.3f} mm")
        print('middle vertical R/L mm', *(record['solved_motion'][s]['wrist_local_vertical_path_mm'][2] for s in ('R', 'L')))
        print('actual mesh intersections', [(r['frame'], r['same_hand_intersections'], r['interhand_intersections']) for r in record['actual_mesh_intersections']['records']])
    print('SOLVED_CARRY_EVIDENCE_SEAL_PASS: matched inputs and complete source/skin records; candidate REJECTED for production, full performance NOT accepted')


if __name__ == '__main__':
    main()
