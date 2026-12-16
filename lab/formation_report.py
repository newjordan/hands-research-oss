"""Seal the matched Debussy working-formation trials without accepting physical realism."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from lab.hand_order_report import metrics


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    records, animations = {}, {}
    for mode in ['baseline', 'carry', 'compact']:
        path = ROOT / f'artifacts/realism/formation_{mode}.anim.json'
        animation = json.loads(path.read_text())
        notes_path = path.with_suffix('.notes.json')
        score = json.loads(notes_path.read_text())
        skin_path = ROOT / f'artifacts/realism/formation_{mode}.skin_audit.json'
        skin = json.loads(skin_path.read_text())
        assert skin['source_sha256'] == sha(path)
        assert animation['experiment_provenance']['code_unchanged_during_run']
        assert len(animation['frames']) == 84 and animation['start'] == 48.9
        motion = {}
        for side in ['R', 'L']:
            hands = [frame['hands'][side] for frame in animation['frames']]
            pads = np.asarray([h['pads'] for h in hands])
            position = np.asarray([h['root']['pos'] for h in hands])
            rotation = np.asarray([h['root']['rot'] for h in hands])
            # root rotation maps local columns to world; row vectors use @ R.
            local = np.einsum('nij,nfi->nfj', rotation, pads - position[:, None, :])
            motion[side] = dict(middle_wrist_local_vertical_path_mm=float(np.abs(np.diff(local[:, 2, 2])).sum() * 1000),
                middle_world_vertical_path_mm=float(np.abs(np.diff(pads[:, 2, 2])).sum() * 1000),
                all_finger_wrist_local_vertical_path_mm=float(np.abs(np.diff(local[:, :, 2], axis=0)).sum() * 1000),
                planned=animation['experiment_provenance']['target_motion'][side],
                scope='Sum of sampled path increments, not mechanical energy, force or physiological calibration')
        records[mode] = dict(animation=str(path), animation_sha256=sha(path), notes_sha256=sha(notes_path),
            metrics=metrics(animation, score), solved_motion=motion,
            proxy_diagnostics=animation['qa'], skin_audit=skin,
            skin_audit_path=str(skin_path), skin_audit_sha256=sha(skin_path),
            provenance=animation['experiment_provenance'], full_performance_accepted=False)
        animations[mode] = animation
    baseline, carry = animations['baseline'], animations['carry']
    assert len({r['notes_sha256'] for r in records.values()}) == 1
    assert all(r['provenance']['input_sha256'] == records['baseline']['provenance']['input_sha256'] for r in records.values())
    assert baseline['scheduled_note_events'] == carry['scheduled_note_events']
    assert baseline['fingering'] == carry['fingering']
    assert baseline['hand_order']['ownership'] == carry['hand_order']['ownership']
    receipt_path = ROOT / 'artifacts/realism/finger_continuity_test_receipt.json'
    tests = json.loads(receipt_path.read_text())
    assert tests['status'] == 'passed' and tests['tests'] == 54
    assert all(sha(ROOT / p) == expected for p, expected in tests['code_sha256'].items())
    assert sha(tests['log']) == tests['log_sha256']
    render_path = ROOT / 'artifacts/realism/formation_render_receipt.json'
    render = json.loads(render_path.read_text())
    assert render['status'] == 'verified' and sha(render['video']) == render['video_sha256']
    render['visual_review'] = dict(reviewed=True, frames=4,
        scope='Sparse saved actual render inspection; not physiology, key correctness or continuous-clearance proof',
        observation='Carry-only looks more gathered in the sampled frames. Compact trial produces lifted, splayed/folded fingers and crowding; neither naturalness nor physical acceptance established.')
    report = dict(schema='finger-formation-debussy-comparison/v1', status='complete',
        scope='Matched 48.9–52.4 s Debussy passage, full-score preparation, 24 Hz solve, scale 1',
        records=records, unit_tests=tests, render=render,
        carry_only_events_fingering_ownership_identical=True, all_treatment_inputs_identical=True,
        original_source_notes_unchanged=True, original_audio_unchanged=True,
        per_frame_solver_budget_unchanged=True,
        default_adoption=False, full_performance_accepted=False,
        conclusion='Carry-only reduces sampled R middle-finger motion while retaining 9/9 onset checks and improving gate coverage; L local middle motion and finger-crossing proxy regress. Compact ownership reduces interhand proxy overlap but loses an onset, lowers gate coverage and increases middle-finger motion. Both controls remain opt-in; no production promotion.',
        limitations=['Only one 3.5-second passage', 'Both sampled actual production skin poses fail instrument clearance in every treatment',
            'Self/interhand actual surfaces and continuous paths unverified', 'Proxy overlaps/crossings are not actual-surface clearance',
            'Source note ledger still schedules 2044 of 2046 performed voices without new key-action reconciliation',
            'Original-gate proxy coverage is not actual fingertip force/support', 'No energy measurement or full naturalness acceptance',
            'Compact preference changes whole-score ownership/fingering/preparation; not an isolated skin-only factor'],
        next_loop='Use carry-only as the next baseline candidate, constrain solved wrist-local digit travel and actual surfaces; replace single-group recruitment penalty with phrase-level held-note-aware allocation and a feasible idle-hand parking/transport plan.')
    output = ROOT / 'lab/realism_results/finger_formation_20261012.json'
    output.write_text(json.dumps(report, indent=2) + '\n')
    for mode, record in records.items():
        m = record['metrics']
        print(mode, f"onsets {m['onset_passes']}/{m['original_score_onsets']}; original gate {m['hold_coverage']:.3%}; "
              f"R/L local middle vertical path {record['solved_motion']['R']['middle_wrist_local_vertical_path_mm']:.2f}/"
              f"{record['solved_motion']['L']['middle_wrist_local_vertical_path_mm']:.2f} mm; "
              f"sampled actual skin depth {record['skin_audit']['maximum_penetration_mm']:.2f} mm")
    print('FROZEN_FORMATION_REPORT_PASS: source and tested code hashes retained; full realism unaccepted')


if __name__ == '__main__':
    main()
