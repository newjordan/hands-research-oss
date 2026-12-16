"""Replay immutable measured action evidence; green means evidence, NOT rig acceptance."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.contact_feasibility_trial import sha, save

ART = ROOT/'artifacts/realism/skin_action_20261013'
REF = ROOT/'lab/references/skin_action_20261013'


def read(path, inventory):
    inventory[str(path.relative_to(ROOT))] = sha(path)
    return json.loads(path.read_text())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    inventory, findings = {}, {}
    expected = {
        'left_f13_v2_triangles': (1, 1), 'right_f38_v2_triangles': (1, 1),
        'mozart15_left_f42_v2': (1, 1), 'mozart15_right_f42_v2': (1, 1),
        'left_f13_v3_strict90': (1, 1), 'right_f38_v3_strict90': (1, 1),
        'right_fixed_command_f38_matched': (1, 0),
        'left_connected13_22_v2': (10, 10), 'right_connected33_45_v2': (12, 11),
        'brahms18_left_f42_v2': (1, 0), 'brahms18_right_f42_v2': (1, 0),
    }
    for name, (count, accepted) in expected.items():
        directory = ART/name
        report = read(directory/'report.json', inventory)
        audit = read(directory/'rendered_action_audit.json', inventory)
        parity = read(directory/'production.json', inventory)
        assert audit['validation'] == parity['validation'] == 'complete'
        assert parity['passed'] is True
        assert len(audit['records']) == count
        assert sum(r['accepted'] for r in audit['records']) == accepted
        assert report.get('hand_scale', .7284) == .7284
        assert not report['performance_accepted'] and not report['rig_promoted']
        for relative, digest in audit['inputs'].items():
            path = ROOT/relative
            assert sha(path) == digest, relative
            inventory[relative] = digest
        for r in audit['records']:
            if r['accepted']:
                assert r['instrument']['instrument_clear'] and r['self_intersections'] == 0
                assert r['original_held_complete']
                assert all(c['actuated'] and c['supported_both'] and c['command_matches_skin']
                           for c in r['original_duties'])
        findings[name] = dict(samples=count, action_clear=accepted,
            max_parity_error_mm=max(r['maximum_cpu_blender_error_mm'] for r in audit['records']),
            duties=[[dict(pitch=c['pitch'], depth=c.get('achieved_depth'),
                          skin_depth=c.get('independent_skin_depth'), actuated=c['actuated'])
                    for c in r['original_duties']] for r in audit['records']])
        if 'v3_strict90' in name:
            assert report['protocol']['minimum_depth'] == .9
            assert all(c['achieved_depth'] >= .9 for r in audit['records'] for c in r['original_duties'])
            for relative, digest in report['code_sha256'].items():
                assert sha(ROOT/relative) == digest, 'Final strict source changed: '+relative
                snapshot = REF/'source_snapshot'/relative
                assert sha(snapshot) == digest, 'Frozen source mismatch: '+relative
                inventory[str(snapshot.relative_to(ROOT))] = digest
    left = read(ART/'left_connected13_22_v2/motion_summary.json', inventory)
    right = read(ART/'right_connected33_45_v2/motion_summary.json', inventory)
    for motion in (left, right):
        for relative, digest in motion['input_sha256'].items():
            assert sha(ROOT/relative) == digest
        assert motion['candidate']['wrist_jerk_m_s3']['maximum'] > motion['baseline']['wrist_jerk_m_s3']['maximum']
        assert not motion['force_or_comfort_validated'] and not motion['performance_accepted']
    assert right['release_complete'] is False
    late = next(r for r in right['release'] if r['frame'] == 43 and r['pitch'] == 62)
    assert .4 < late['depth'] < .43 and not late['released']
    challenge = read(REF/'challenge18.json', inventory)
    assert challenge['candidate_index'] == 18
    assert challenge['song']['id'] == 'brahms_op118_2' and challenge['start'] == 234.375
    for name in ('brahms18_left_f42_v2', 'brahms18_right_f42_v2'):
        report = json.loads((ART/name/'report.json').read_text())
        source = ROOT/report['source']
        assert sha(source) == report['source_sha256']
        inventory[str(source.relative_to(ROOT))] = sha(source)
    for relative in ('RESULT.md','CONTINUATION_RESULT.md','REFERENCE_FINDING.md','PROTOCOL.md',
                     'API.md','REVIEW_FINDINGS.md','VISUAL_REVIEW.md','library_tests_stopfix.log',
                     'matthay_pdf16_hold_rest.png','matthay_pdf18_keybed_diagram.png'):
        path = REF/relative
        inventory[str(path.relative_to(ROOT))] = sha(path)
    assert 'Ran 9 tests' in (REF/'library_tests_stopfix.log').read_text()
    assert '\nOK\n' in (REF/'library_tests_stopfix.log').read_text()
    for name in ('left_connected13_22_v2','right_connected33_45_v2'):
        receipt = read(ART/name/'video_receipt.json', inventory)
        assert not receipt['repeated'] and not receipt['interpolated'] and not receipt['audio']
        assert sha(ROOT/receipt['output']) == receipt['output_sha256']
        inventory[receipt['output']] = receipt['output_sha256']
    # Previously rejected point-only trials remain explicit, never silently replaced.
    for name in ('left_f13_v1','right_f38_v1'):
        report = read(ART/name/'report.json', inventory)
        assert report['all_original_duties_actuated'] is False
    result = dict(schema='piano-skin-action-evidence-seal/v1', status='reported',
        code_sha256=sha(Path(__file__)), inputs=inventory, findings=findings,
        evidence_replayed=True, strict_static_action_clear=True,
        continuation_original90_accepted=False, release_complete=False,
        jerk_nonregression=False, periodic_repertoire_accepted=False,
        performance_accepted=False, rig_promoted=False,
        scope='sampled kinematic action; no force, comfort, continuous-time or full-score certificate')
    save(args.out, result)
    print('EVIDENCE_REPLAY_OK')
    print('STRICT_STATIC_ACTION_CLEAR; RELEASE_FAILED; JERK_WORSE; BRAHMS18_FAILED')
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')


if __name__ == '__main__':
    main()
