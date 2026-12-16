"""Replay frozen duty counts, actual rendered measurements and all input hashes.

Evidence seal only: no actuation, clinical comfort or general-rig acceptance.
Historical controller code must match its immutable local snapshot, not a newer
solver revision. Success means these reported measurements are reproducible.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.contact_feasibility_trial import save, sha

ART = ROOT/'artifacts/realism/hard_contact_20261013'
SNAPSHOTS = [ROOT/f'lab/references/hard_contact_20261013/{version}_source_snapshot'
             for version in ('v1','v2')]


def check_hash(relative, expected):
    path = ROOT/relative
    if not path.exists() or sha(path) != expected:
        raise AssertionError(f'Input identity changed: {relative}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    rows = []
    for name in args.runs.split(','):
        root = ART/name
        report = json.loads((root/'report.json').read_text())
        source = json.loads((ROOT/report['source']).read_text())
        duty_doc = json.loads((ROOT/report['duties']).read_text())
        animation = json.loads((root/'diagnostic.anim.json').read_text())
        rendered = json.loads((root/'rendered_mesh_audit.json').read_text())
        parity = json.loads((root/'production.json').read_text())
        if (source['hand_scale'] != .7284 or animation['hand_scale'] != .7284
                or report['hand_scale'] != .7284 or parity['hand_scale'] != .7284):
            raise AssertionError('Hand size was not preserved')
        check_hash(report['source'], report['source_sha256'])
        check_hash(report['duties'], report['duties_sha256'])
        for relative, digest in report['code_sha256'].items():
            current = ROOT/relative
            if sha(current) != digest and not any((snapshot/relative).exists() and
                    sha(snapshot/relative) == digest for snapshot in SNAPSHOTS):
                raise AssertionError(f'No matching current or archived code: {relative}')
        for relative, digest in rendered['inputs'].items():
            check_hash(relative, digest)
        if parity['passed'] is not True or parity['validation'] != 'complete':
            raise AssertionError('Production topology parity is incomplete')
        attempted = report['attempted_frames']
        if attempted != [r['frame'] for r in report['records']]:
            raise AssertionError('Frame accounting changed')
        actual = {r['frame']:r for r in rendered['records']}
        if set(actual) != set(attempted):
            raise AssertionError('Rendered measurements omit attempted frames')
        if report['mode'] == 'continue' and any(b != a+1 for a,b in zip(attempted,attempted[1:])):
            raise AssertionError('Chronological continuation skipped a frame')
        accepted = []; counts = {role:dict(total=0,supported=0,commanded_supported=0) for role in ('held','moving')}
        for rec in report['records']:
            index = rec['frame']; old = source['frames'][index]; new = animation['frames'][index]
            if old['keys'] != new['keys']:
                raise AssertionError('A key command changed')
            hand = report['side']
            for key in ('assigned_keys','activation'):
                if old['hands'][hand][key] != new['hands'][hand][key]:
                    raise AssertionError(f'Original {key} changed')
            duties = [e for e in duty_doc['events'] if e['start']+.04 <= old['t'] < e['end']-.02]
            if duties != rec['original_duties']:
                raise AssertionError('Original duties were dropped or re-timed')
            measurement = actual[index]
            if rec['accepted'] and not measurement['actual_rendered_geometry_feasible']:
                raise AssertionError('Accepted pose fails actual rendered audit')
            if rec['accepted']: accepted.append(index)
            expected = [(e['suggested_finger'],e['pitch'],e['role']) for e in duties]
            observed = [(e['finger'],e['pitch'],e['role']) for e in measurement['contacts']]
            if expected != observed:
                raise AssertionError('Independent contact audit omitted a duty')
            for event in measurement['contacts']:
                count = counts[event['role']];count['total'] += 1
                count['supported'] += int(event['supported_both'])
                count['commanded_supported'] += int(event['supported_both'] and
                    float(old['keys'].get(str(event['pitch']),0.)) >= .8)
        rows.append(dict(run=name,frames=attempted,accepted_frames=accepted,counts=counts,
            all_requested_frames_attempted=report['all_requested_frames_attempted'],
            rendered_clear_frames=[r['frame'] for r in rendered['records'] if
                r['instrument']['instrument_clear'] and r['self_intersections']==0],
            worst_rendered_penetration_mm=max(r['instrument']['maximum_penetration_mm'] for r in rendered['records']),
            maximum_parity_error_mm=max(r['maximum_error_mm'] for r in parity['records']),
            source_sha256=report['source_sha256'],duties_sha256=report['duties_sha256'],
            report_sha256=sha(root/'report.json'),rendered_audit_sha256=sha(root/'rendered_mesh_audit.json'),
            evidence_replayed=True, performance_accepted=False,rig_promoted=False))
    supplements = []
    for path in (ART/'rolling_seed_connected_v1/source_rendered_mesh_audit.json',
                 ART/'mozart_challenge12_v2/challenge_rendered_audit.json',
                 ART/'mozart_challenge15_v1/challenge_rendered_audit.json'):
        d = json.loads(path.read_text())
        for relative,digest in d['inputs'].items():
            check_hash(relative,digest)
        if d['performance_accepted'] or d['rig_promoted']:
            raise AssertionError('Supplementary audit mislabeled rig acceptance')
        supplements.append(dict(source=str(path.relative_to(ROOT)),sha256=sha(path),
            evidence_replayed=True,performance_accepted=False,rig_promoted=False))
    for name in ('video_receipt.json','strict_video_receipt.json'):
        receipt_path = ART/name
        receipt = json.loads(receipt_path.read_text())
        check_hash(receipt['video'],receipt['video_sha256'])
        for relative,digest in receipt.get('source_frames',receipt.get('inputs',{})).items():
            check_hash(relative,digest)
        if receipt['native_fps'] != 24 or receipt['unique_frames'] != 10 or receipt['repeated_dropped_or_interpolated_frames']:
            raise AssertionError('Diagnostic video changed original frame timing')
        supplements.append(dict(source=str(receipt_path.relative_to(ROOT)),sha256=sha(receipt_path),
            evidence_replayed=True,performance_accepted=False,rig_promoted=False))
    result = dict(schema='piano-hard-contact-evidence-seal/v1',status='reported',
        code_sha256=sha(Path(__file__)),records=rows,supplements=supplements,evidence_replayed=True,
        performance_accepted=False,rig_promoted=False,
        exclusions=['force','skin-derived key actuation','continuous time','interhand collision',
                    'volume containment','positive minimum separation','clinical comfort','general repertoire acceptance'])
    save(args.out.resolve(),result)
    print(json.dumps(result,indent=2))
    print('EVIDENCE_REPLAY_OK; PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')


if __name__ == '__main__':
    main()
