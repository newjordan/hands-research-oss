"""Seal identities and measurements without accepting a continuous performance."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'lab/references/contact_priority_20261013'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text())


def main():
    experiment = load(REF / 'experiment.json')
    receipts = load(REF / 'generation_receipts.json')
    motion_path = ROOT / 'lab/realism_results/contact_priority_20261013.motion.json'
    support_path = ROOT / 'lab/realism_results/contact_priority_20261013.support.json'
    motion, support = load(motion_path), load(support_path)
    video = load(REF / 'video_receipt.json')
    assert receipts['code_unchanged_during_run'] and len(receipts['receipts']) == 9
    assert all(r['exit_code'] == 0 for r in receipts['receipts'])
    assert all(sha(ROOT / p) == h for p, h in experiment['input_sha256'].items())
    assert sha(REF / 'experiment.json') == receipts['experiment_sha256'] == motion['experiment_sha256']
    inventory = {}
    for path in (REF / 'experiment.json', REF / 'generation_receipts.json', motion_path, support_path):
        inventory[str(path.relative_to(ROOT))] = sha(path)
    for case in motion['cases']:
        for mode, record in case['records'].items():
            assert sha(ROOT / record['animation']) == record['animation_sha256']
            assert sha(ROOT / record['original_notes']) == record['original_notes_sha256']
            assert record['saved_fk_residual_mm'] == record['saved_pad_residual_mm'] == 0.
            if mode == 'locked':
                assert record['hierarchy']['maximum_assigned_pad_displacement_mm'] == 0.
                assert record['hierarchy']['maximum_exported_locked_coordinate_change'] == 0.
            for side in ('L', 'R'):
                if mode != 'planned':
                    assert all(v == 0. for v in case['saved_wrist_differences'][side][mode].values())
    surfaces = []
    for case in motion['cases']:
        source = REF / f"surface_results_{case['case']['id']}.json"
        data = load(source)
        for record in data['records']:
            for key, item in record['reports'].items():
                path = ROOT / item['source']
                assert sha(path) == item['sha256']
                inventory[item['source']] = item['sha256']
                report = load(path)
                if key == 'parity':
                    assert report['passed'] and report['validation'] == 'complete'
                    assert report['hand_scale'] == .7284 and report['subdivision_levels'] == 2
            assert not record['actual_triangles']['surface_intersection_clear']
            assert not record['instrument']['instrument_clear']
        inventory[str(source.relative_to(ROOT))] = sha(source)
        surfaces.append(data)
    assert sha(ROOT / video['video']) == video['video_sha256']
    assert sha(ROOT / video['comparison']) == video['comparison_sha256']
    for name, digest in video['animation_sha256'].items():
        assert sha(ROOT / name) == digest
    inventory[video['video']] = video['video_sha256']
    inventory[video['comparison']] = video['comparison_sha256']
    result = dict(schema='contact-priority-evidence-seal/v1', status='reported',
                  artifact_sha256=inventory, generation_trials=9, frames_per_trial=84,
                  exact_local_lock_checks=sum(c['records']['locked']['hierarchy']['assigned_secondary_checks']
                                              for c in motion['cases']),
                  actual_surface_records=surfaces, support_summary=[{k: r[k] for k in
                      ('case', 'treatment', 'assigned_observations', 'supported_assigned_observations',
                       'original_held_observations', 'supported_original_held_observations')}
                      for r in support['records']],
                  performance_accepted=False, hierarchy_promoted=False,
                  conclusion='Exact local locking does not preserve trajectory contact. Keep opt-in; next constrain actual finite distal support across neighboring frames.',
                  limitations=['3.5-second diagnostics', 'No unlocked-control actual surface audit',
                               'No continuous-time, positive distance, containment, force or comfort proof'])
    output = ROOT / 'lab/realism_results/contact_priority_20261013.sealed.json'
    with output.open('x') as stream:
        json.dump(result, stream, indent=2); stream.write('\n')
    print(json.dumps(dict(status=result['status'], generation_trials=9,
        exact_local_lock_checks=result['exact_local_lock_checks'], production_surface_instants=24,
        performance_accepted=False, hierarchy_promoted=False), indent=2))


if __name__ == '__main__':
    main()
