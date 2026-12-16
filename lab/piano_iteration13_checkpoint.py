"""Iteration-13 evidence inventory; NOT host/performance acceptance or a general proof.

Verifies the saved measurement partitions, witnesses, unchanged inputs and
precision-budget distinction. Does not rerun optimization or weaken any gate.
"""
import hashlib
import json
from pathlib import Path


def run():
    base = Path('artifacts/realism')
    root = base/'piano_interval_contact_20261015_final'
    checks = []
    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)
    def read(path):
        return json.loads(path.read_text())
    def digest(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    result = read(root/'RESULT.json')
    sensitivity = read(root/'KNOT_SENSITIVITY.json')
    for label, obj in [('main', result), ('sensitivity', sensitivity)]:
        check(f'{label}: recorded input hashes still match',
              all(digest(p) == h for p, h in obj['input_hashes'].items()))
        check(f'{label}: unchanged-input claim recorded', obj['input_hashes_unchanged'])
        check(f'{label}: not production/performance acceptance',
              obj['production_motion_changed'] is False and obj['performance_accepted'] is False)
    check('mpmath pinned at measured version', result['mpmath'] == '1.3.0')
    check('complete measured pair of patches', len(result['patches']) == 2)
    clear, jerk = (p['segments'] for p in result['patches'])
    check('three source segments per patch', len(clear) == len(jerk) == 3)
    check('clearance patch held-contact proxy all-time certified', all(r['status'] == 'certified' for r in clear))
    check('rejected jerk patch contains definite contact-loss witness',
          [r['status'] for r in jerk] == ['certified', 'certified', 'witnessed_violation'])
    for pi, patch in enumerate(result['patches']):
        for si, row in enumerate(patch['segments']):
            label = f'patch{pi}/segment{si}'
            cells = row['cells']
            check(label+': full contiguous partition', cells[0]['start'] == 0. and cells[-1]['end'] == 1.
                  and all(c['start'] < c['end'] for c in cells)
                  and all(a['end'] == b['start'] for a, b in zip(cells, cells[1:])))
            check(label+': fractions account for entire interval', sum(row['partition_fraction'].values()) == 1.)
            check(label+': budget never implied pass', row['budget_probe_status'] == 'unresolved')
            check(label+': native FK cross-check enclosed', row['max_pad_enclosure_miss'] == 0.)
            check(label+': every interval witness independently reproduced',
                  row['witness_count'] == row['independently_reproduced_witnesses'])
            if row['status'] == 'certified':
                check(label+': only certified leaves with nonnegative margins and clear replay',
                      all(c['status'] == 'certified' and c['lower_margin'] >= 0 for c in cells)
                      and row['numeric_replay_failed_sites'] == 0)
    check('jerk loss is lower bed bound, not merely uncertified',
          any(c['reason'] == 'hold_lower' and c['status'] == 'witnessed_violation' for c in jerk[2]['cells']))
    check('jerk failed sample count remains 33', jerk[2]['numeric_replay_failed_sites'] == 33)
    for name in ('piano_interval_contact_20261015_v3', 'piano_interval_contact_20261015_depth20',
                 'piano_interval_contact_20261015_depth30'):
        old = read(base/name/'RESULT.json')
        row = old['patches'][0]['segments'][2]
        check(name+': shallow budget correctly unresolved, not violation', row['status'] == 'unresolved'
              and row['partition_fraction']['unresolved'] > 0 and row['witness_count'] == 0)
        # These historical sources are snapshotted, not silently declared unchanged.
        for p, h in old['input_hashes'].items():
            candidate = Path(p)
            if digest(candidate) != h and candidate.name in ('interval_contact.py', 'piano_interval_contact_trial.py'):
                candidate = base/'piano_interval_contact_20261015_v3/source_snapshot'/candidate.name
            check(name+': current or snapshotted original '+Path(p).name, digest(candidate) == h)
    orig, shifted = sensitivity['rows']
    check('positive but subnanometre source margin', 0 < orig['interval_hitpad_rear_margin'][0] < 2e-10)
    check('1nm perturbation independently fails contact', orig['native_contact'] and orig['interval_contact_certified']
          and not shifted['native_contact'] and shifted['interval_contact_rejected']
          and shifted['interval_hitpad_rear_margin'][1] < 0)
    report = dict(schema='piano-local-evidence-inventory/v1', iteration=13, local_evidence_checks=len(checks),
        checks=checks, explicit_result='local evidence inventory satisfied; NOT performance acceptance',
        host_canonical_checkpoint=False, performance_accepted=False,
        hashes={str(p): digest(p) for p in [root/'RESULT.json', root/'KNOT_SENSITIVITY.json', Path(__file__)]})
    path = root/'CHECKPOINT.json'
    if path.exists():
        check('identical checkpoint retry', read(path) == report)
    else:
        with path.open('x') as stream:
            stream.write(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    run()
