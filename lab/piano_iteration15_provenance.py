"""Supplement the iteration-15 audit with explicit historical/proc provenance.

Hash/JSON/log inspection only: no benchmark, optimization or performance gate.
Historical source drift must match a preserved source archive, not be hidden.
"""
import hashlib
import json
from pathlib import Path

from lab.piano_iteration15_audit import BASE, NAMES


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run():
    roots = [BASE/n for n in NAMES.values()]
    # Explicit historical claim roots, including incomplete attempts; no inference
    # that a directory, checkpoint or successful process means a playable result.
    roots += [BASE/n for n in [
        'piano_anchor_continuity_20261015',
        'piano_speed_capped_continuity_20261015',
        'piano_position_bounded_continuity_20261015',
        'piano_rigid_approach_20261015',
        'piano_pair_preparation_20261015',
        'piano_minimax_preparation_20261015',
        'piano_velocity_preparation_20261015',
        'piano_context_preparation_20261015_c2',
        'piano_interval_contact_20261015_v1',
        'piano_interval_contact_20261015_v2',
        'piano_interval_contact_20261015_v3',
        'piano_interval_contact_20261015_depth20',
        'piano_interval_contact_20261015_depth30',
        'piano_interval_contact_20261015_depth40',
        'piano_interval_keybed_20261015_v1',
        'piano_iteration12_20261015',
    ]]
    roots = list(dict.fromkeys(roots))
    archives = {}
    for root in roots:
        for p in sorted((root/'source_snapshot').rglob('*')):
            if p.is_file():
                archives.setdefault(digest(p), []).append(str(p))
    artifacts, states, references = {}, [], []
    for root in roots:
        for p in sorted(root.glob('*.json')):
            artifacts[str(p)] = digest(p)
            obj = json.loads(p.read_text())
            if not isinstance(obj, dict):
                continue
            flags = {k: obj[k] for k in ['performance_accepted', 'trajectory_admitted', 'context_accepted',
                     'optimizer_success', 'host_canonical_checkpoint', 'naturalness_validated',
                     'grace_validated', 'all_time_contact_certified', 'all_time_native_geometry_certified'] if k in obj}
            if flags:
                states.append(dict(artifact=str(p), flags=flags))
            for field in ['input_hashes', 'artifact_hashes', 'replay_input_hashes', 'replay_source_paths', 'artifacts']:
                value = obj.get(field)
                if not isinstance(value, dict):
                    continue
                for name, expected in value.items():
                    if isinstance(expected, dict):
                        expected = expected.get('sha256')
                    if not isinstance(expected, str) or len(expected) != 64 or any(c not in '0123456789abcdef' for c in expected):
                        continue
                    path = Path(name)
                    if not path.is_absolute() and str(path).startswith('rig_realism/'):
                        path = Path('..')/path
                    actual = digest(path) if path.is_file() else None
                    row = dict(artifact=str(p), field=field, source=name, expected=expected,
                               current=actual, state='live_match' if actual == expected else 'historical_drift' if actual else 'missing')
                    if actual != expected:
                        row['matching_archives'] = archives.get(expected, [])
                    references.append(row)
    # Negative status is data, not a hidden exception. An unrecoverable reference
    # makes the provenance conclusion inconclusive rather than rewriting history.
    issues = [r for r in references if r['state'] != 'live_match']
    unresolved = [r for r in issues if not r.get('matching_archives')]
    promoted = [s for s in states if any(s['flags'].get(k) is True for k in ['performance_accepted', 'trajectory_admitted', 'context_accepted'])]
    log_root = Path('/home/frosty40/.angelX/proc/home-frosty40-h3-927f08c09682d76d')
    names = ['1022-piano-interval-contact-f.log', '1023-piano-interval-keybed.log',
             '1024-piano-keybed-z-robustnes.log', '1025-piano-keybed-policy-fina.log']
    logs = []
    for name in names:
        p = log_root/name
        if not p.is_file():
            logs.append(dict(path=str(p), state='missing'))
            continue
        text = p.read_text()
        lines = [s for s in text.splitlines() if s.startswith('RESULT saved ')]
        outputs = []
        for line in lines:
            dest = Path(line.split('RESULT saved ', 1)[1].split()[0])
            outputs.append(dict(path=str(dest), exists=dest.is_file(), sha256=digest(dest) if dest.is_file() else None))
        logs.append(dict(path=str(p), sha256=digest(p), result_lines=lines, result_artifacts=outputs))
    result = dict(schema='piano-iteration15-provenance-audit/v1',
        explicit_roots=[str(p) for p in roots], input_artifact_hashes=artifacts,
        artifact_count=len(artifacts), hash_reference_count=len(references),
        live_matching=sum(r['state'] == 'live_match' for r in references),
        historical_or_missing_references=issues, unresolved_references=unresolved,
        state_flags=states, unexpected_promotions=promoted,
        retained_logs=logs, conclusion='reconciled' if not unresolved and not promoted else 'inconclusive',
        input_hashes={__file__: digest(Path(__file__)), 'lab/piano_iteration15_audit.py': digest(Path('lab/piano_iteration15_audit.py'))},
        performance_accepted=False, host_canonical_checkpoint=False,
        new_benchmark_or_optimization_run=False)
    p = BASE/'piano_iteration15_20261015_audit/PROVENANCE.json'
    with p.open('x') as f:
        f.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps({k: result[k] for k in ['artifact_count', 'hash_reference_count', 'live_matching', 'historical_or_missing_references', 'unresolved_references', 'unexpected_promotions', 'conclusion', 'performance_accepted']}, indent=2))


if __name__ == '__main__':
    run()
