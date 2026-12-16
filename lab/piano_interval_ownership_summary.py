"""Reconcile immutable ownership evidence with existing contact/bed subgrades.

This inventories saved partitions and patch identity; it does NOT rerun interval
FK or accept performance. Missing or conflicting evidence raises, never passes.
Run from rig_realism with PYTHONPATH=.; --out must not already exist.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path('artifacts/realism')
OWNERSHIP = ROOT/'piano_interval_ownership_20261015_iteration16'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text())


def partition(grade):
    cells = sorted(grade['cells'], key=lambda c: c['start'])
    if not cells or cells[0]['start'] != 0 or cells[-1]['end'] != 1:
        raise ValueError('incomplete partition')
    end = 0.
    fractions = dict.fromkeys(('certified', 'witnessed_violation', 'unresolved'), 0.)
    for cell in cells:
        if cell['start'] != end or not cell['start'] < cell['end']:
            raise ValueError('overlap, gap or empty partition cell')
        fractions[cell['status']] += cell['end']-cell['start']
        end = cell['end']
    status = ('witnessed_violation' if fractions['witnessed_violation'] else
              'unresolved' if fractions['unresolved'] else 'certified')
    if fractions != grade['partition_fraction'] or status != grade['status']:
        raise ValueError('grade disagrees with its partition')
    return len(cells)


def summarize(out):
    paths = {
        'ownership': OWNERSHIP/'RESULT.json',
        'negative_control': OWNERSHIP/'negative_control_replay/RESULT.json',
        'qa_contact': ROOT/'piano_interval_contact_20261015_final/RESULT.json',
        'mechanical_bed': ROOT/'piano_interval_keybed_20261015_final/RESULT.json',
    }
    hashes = {str(p): digest(p) for p in paths.values()}
    reports = {name: load(path) for name, path in paths.items()}
    own, negative = reports['ownership'], reports['negative_control']
    if own['predicate'] != 'production-ownership' or negative['predicate'] != own['predicate']:
        raise ValueError('wrong ownership predicate')
    snapshot_count = 0
    for name in ('ownership', 'negative_control'):
        for file, sha in reports[name]['input_hashes'].items():
            if digest(Path(file)) != sha or digest(paths[name].parent/'sources'/sha) != sha:
                raise ValueError('input/snapshot mismatch: '+file)
            snapshot_count += 1
    rows = []
    for patch in own['patches']:
        root = Path(patch['root'])
        identity = {str(root/f): digest(root/f) for f in ('PATCH.json', 'PROTOCOL.json')}
        # Only joint identity/time/policy evidence is combined. This is not a
        # claim that historical interval executions used today's runner bytes.
        matches = {}
        for name in ('ownership', 'qa_contact', 'mechanical_bed'):
            report = reports[name]
            if any(report['input_hashes'].get(p) != sha for p, sha in identity.items()):
                raise ValueError('different patch/protocol: '+name)
            pp = [p for p in report['patches'] if p['root'] == str(root)]
            if len(pp) != 1:
                raise ValueError('missing or duplicate patch grade')
            matches[name] = pp[0]
        grades = {name: pp['grades' if name == 'mechanical_bed' else 'segments']
                  for name, pp in matches.items()}
        bounds = []
        for name, gs in grades.items():
            for grade in gs:
                partition(grade)
            # Refuse duplicated/missing segments/fingers when summarizing.
            indices = [(g['segment'], g['finger']) for g in gs]
            expected = ({(i, f) for i in range(3) for f in range(5)}
                        if name == 'mechanical_bed' else {(0, 1), (1, 1), (2, 2)})
            if len(indices) != len(set(indices)) or set(indices) != expected:
                raise ValueError('missing/duplicate grade coverage')
            for g in gs:
                times = (g['start'], g['end'])
                reference = next(s for s in patch['segments'] if s['segment'] == g['segment'])
                if times != (reference['start'], reference['end']):
                    raise ValueError('different time coverage')
        for grade in grades['ownership']:
            if grade['status'] != 'certified' or grade['numeric_replay_failed_sites'] != 0:
                raise ValueError('unexpected nominal ownership outcome')
            if grade['budget_probe_status'] != 'unresolved':
                raise ValueError('unexpected measured budget probe')
            bounds.append(min(c['lower_margin'] for c in grade['cells']))
        rows.append(dict(root=str(root), input_hashes=identity,
            interval_status_counts={name: dict(Counter(g['status'] for g in gs))
                                    for name, gs in grades.items()},
            ownership_replay_sites=sum(g['numeric_replay_sites'] for g in grades['ownership']),
            ownership_replay_failures=sum(g['numeric_replay_failed_sites'] for g in grades['ownership']),
            ownership_evaluated_cells=[g['evaluated_cells'] for g in grades['ownership']],
            ownership_own_rectangle_lower_bounds_m=bounds,
            ownership_low_budget_statuses=[g['budget_probe_status'] for g in grades['ownership']],
            qa_contact_failures_in_current_native_replay=sum(g['numeric_qa_contact_failed_sites'] for g in grades['ownership'])))
    witnesses = []
    for patch in negative['patches']:
        for grade in patch['segments']:
            partition(grade)
            cells = [c for c in grade['cells'] if c['status'] == 'witnessed_violation']
            if (grade['status'] != 'witnessed_violation'
                    or grade['independently_reproduced_witnesses'] != len(cells)):
                raise ValueError('negative control witness not reproduced')
            for cell in cells:
                u = (cell['start']+cell['end'])/2
                witnesses.append(dict(segment=grade['segment'], reason=cell['reason'],
                    time=grade['start']+u*(grade['end']-grade['start']),
                    native_failed_sites=grade['numeric_replay_failed_sites'],
                    native_sites=grade['numeric_replay_sites']))
    if len(witnesses) != 3:
        raise ValueError('missing negative control coverage')
    if any(digest(Path(p)) != sha for p, sha in hashes.items()):
        raise ValueError('evidence changed during inventory')
    result = dict(schema='piano-ownership-grade-inventory/v1', status='reported',
        meaning='Evidence identity/partition inventory, NOT performance acceptance or re-proof of historical intervals',
        evidence_hashes=hashes, current_input_and_snapshot_references_checked=snapshot_count,
        patches=rows, negative_control_witnesses=witnesses,
        production_motion_changed=False, performance_accepted=False,
        limitations=['ownership excludes contact height, thumb orientation, dynamics, complete skin and timing',
                     'reported rectangle margin excludes occlusion distances and is not a tracking tolerance',
                     'witness-containing widths are not failure duration',
                     'exact-real proxy certificates do not establish all native floating-point rounding paths'])
    with out.open('x') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    summarize(parser.parse_args().out)
