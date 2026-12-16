"""Bounded evidence reconciliation, not optimization or performance acceptance.

Run from rig_realism with HAND_SCALE=.7284 and the existing project environment.
Reads immutable trial artifacts, checks provenance/partitions and coverage, and
replays only 3*257 existing held-pad sites against strict production ownership.
A successful inventory is NOT a host checkpoint or acceptance of piano playing.
"""
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from blockout import piano
from blockout.contact import on_key, key_depth
from blockout.rig.hand import HandRig
from blockout.rig_qa import pad_on_key
from lab.piano_context_preparation_audit import value
from lab.piano_interval_contact_trial import coefficients, held_sources_for_segment

BASE = Path('artifacts/realism')
NAMES = {
    'c2': 'piano_c2_preparation_20261015_coordinated_v3',
    'clear': 'piano_clearance_preparation_20261015_all_digits',
    'jerk': 'piano_jerk_ablation_20261015_fixed_poses',
    'guarded': 'piano_jerk_continuation_20261015_guarded_v2',
    'strict': 'piano_jerk_continuation_20261015_position_guard_v3',
    'context': 'piano_context_preparation_20261015_bounded_v2',
    'contact': 'piano_interval_contact_20261015_final',
    'bed': 'piano_interval_keybed_20261015_final',
    'robust': 'piano_interval_keybed_20261015_robustness',
}


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run():
    checks, inventory = [], {}

    def check(label, condition):
        if not condition:
            raise AssertionError(label)
        checks.append(label)

    def read(key, name='RESULT.json'):
        p = BASE/NAMES[key]/name
        inventory[str(p)] = digest(p)
        return json.loads(p.read_text())

    r = {k: read(k) for k in NAMES}
    a = {k: read(k, 'INDEPENDENT_AUDIT.json') for k in ('c2', 'clear', 'jerk', 'guarded', 'strict', 'context')}
    proto, patch = read('clear', 'PROTOCOL.json'), read('clear', 'PATCH.json')
    boundary = read('clear', 'BOUNDARY_GRADE.json')
    timing, replay = read('clear', 'PROXY_TIMING_GRADE.json'), read('clear', 'PROXY_TIMING_INDEPENDENT_REPLAY.json')
    sensitivity = read('contact', 'KNOT_SENSITIVITY.json')
    # Include the existing inventories without mislabelling their assertions as
    # newly executed classifier/geometry tests.
    for key in ('clear', 'contact', 'bed'):
        read(key, 'CHECKPOINT.json')
    old12 = BASE/'piano_iteration12_20261015/CHECKPOINT.json'
    inventory[str(old12)] = digest(old12)

    check('all inspected results explicitly reject performance acceptance',
          all(x['performance_accepted'] is False for x in r.values()))
    check('clearance optimizer nonconvergence is retained', not r['clear']['optimizer_success'] and not r['clear']['trajectory_admitted'])
    check('epigraph feasibility and physical feasibility are distinct',
          r['clear']['minimum_scaled_constraint_margin'] < 0 and
          a['clear']['all_time_position_speed_acceleration_within_limits'])
    transition = {k: {'sample_sites': sum(s['samples'] for s in a[k]['segments']),
                      'geometry_failed_sites': sum(s['native_geometry_failures'] for s in a[k]['segments']),
                      'reason_counts': {reason: sum(s['native_reason_counts'].get(reason, 0) for s in a[k]['segments'])
                                        for reason in sorted({z for s in a[k]['segments'] for z in s['native_reason_counts']})}}
                  for k in a}
    check('C2 to clearance sampled collision delta reproduced from artifacts',
          transition['c2']['geometry_failed_sites'] == 3075 and transition['clear']['geometry_failed_sites'] == 0)
    check('frozen neighbor speed impossibility inventory retained',
          [b['neighbor_candidates'] for b in boundary['boundaries']] == [152, 126] and
          all(b['candidates_passing_speed_bound'] == 0 and b['best_speed_bound_utilization'] > 1 for b in boundary['boundaries']))
    jerk_reduction = 1-r['jerk']['dimensionless_integrated_squared_jerk']/r['strict']['original_dimensionless_integrated_squared_jerk']
    check('minimum jerk improvement is rejected for physical and contact failures',
          .58 < jerk_reduction < .60 and a['jerk']['exact_polynomial_position_margin'] < 0 and
          transition['jerk']['reason_counts']['instrument envelope collision'] == 164 and
          transition['jerk']['reason_counts']['source hold contact'] == 33)
    check('geometry-only continuation overshoots position bound',
          a['guarded']['sampled_geometry_clear'] and a['guarded']['exact_polynomial_position_margin'] < 0)
    check('position-guarded finite search produced no nonzero step', r['strict']['alpha'] == 0.)
    check('eight-knot proposal remains rejected',
          len(read('context', 'PATCH.json')['times']) == 8 and a['context']['context_accepted'] is False)
    check('independent geometric timing replay is not hammer timing', replay['all_roots_reproduced'] and replay['actual_hammer_timing_graded'] is False)
    timing_rows = replay['rows'] if 'rows' in replay else replay.get('roots', [])
    # Retain original field names instead of treating an inferred threshold as an onset requirement.
    timing_errors = [dict(source_id=x['source_id'], threshold=x['threshold'], onset_error_ms=x['onset_error_ms'])
                     for x in timing_rows if x.get('source_id') == 16]

    partitions = {}
    for key, list_key in [('contact', 'segments'), ('bed', 'grades')]:
        partitions[key] = []
        for p in r[key]['patches']:
            states = {}
            for s in p[list_key]:
                cells = s['cells']
                check(f'{key}/{p["root"]}/{s["segment"]}/{s["finger"]}: partition covers [0,1]',
                      cells[0]['start'] == 0 and cells[-1]['end'] == 1 and
                      all(c['start'] < c['end'] for c in cells) and
                      all(x['end'] == y['start'] for x, y in zip(cells, cells[1:])))
                check(f'{key}/{p["root"]}/{s["segment"]}/{s["finger"]}: status matches leaves',
                      (s['status'] == 'certified' and all(c['status'] == 'certified' for c in cells)) or
                      (s['status'] == 'witnessed_violation' and any(c['status'] == 'witnessed_violation' for c in cells)) or
                      (s['status'] == 'unresolved' and any(c['status'] == 'unresolved' for c in cells)))
                check(f'{key}/{p["root"]}/{s["segment"]}/{s["finger"]}: saved witness replay count agrees',
                      s['witness_count'] == s['independently_reproduced_witnesses'])
                states[s['status']] = states.get(s['status'], 0)+1
            partitions[key].append({'root': p['root'], 'states': states,
                'sample_sites': sum(s['numeric_replay_sites'] for s in p[list_key]),
                'sample_failed_sites': sum(s['numeric_replay_failed_sites'] for s in p[list_key])})
    check('clearance has three contact and fifteen bed certificates',
          partitions['contact'][0]['states'] == {'certified': 3} and partitions['bed'][0]['states'] == {'certified': 15})
    check('robust bed grades all certified for declared z interval',
          len(r['robust']['robust_grades']) == 15 and all(s['status'] == 'certified' and s['wrist_z_perturbation'] == [-5e-7, 0.] for s in r['robust']['robust_grades']))
    check('one micrometre downward point failure retained', any(
          sh['wrist_z_shift'] == -1e-6 and sh['definite_interval_failure'] and sh['native_failure']
          for site in r['robust']['local_numeric_extrema'] for sh in site['shifts']))
    check('shallow budgets remain unresolved', all(s['status'] == 'unresolved' for s in r['robust']['shallow_budget_probes']))
    check('per patch weighted bed tolerance is consistent', all(p['environment_tolerance'] == proto['spec']['environment_tolerance'] for p in r['bed']['patches']))
    policy = r['bed']['policy']
    overlap_allowance = policy['keybed_compliance']+proto['spec']['environment_tolerance']/np.sqrt(policy['keybed_weight'])
    check('weighted overlap allowance is .325 mm, not .8 mm', abs(overlap_allowance-.000325) < 1e-15)

    # Audit provenance against both current files and archived immutable sources.
    # A historical reference is not a claim that today's file is unchanged.
    archive_dirs = [BASE/n/'source_snapshot' for n in NAMES.values()]
    archive_dirs += [BASE/'piano_iteration12_20261015/source_snapshot', BASE/'piano_interval_contact_20261015_v3/source_snapshot']
    archives = {}
    for d in archive_dirs:
        if d.is_dir():
            for p in sorted(d.rglob('*')):
                if p.is_file():
                    archives.setdefault(digest(p), []).append(str(p))
    refs, drift, missing = 0, [], []
    for artifact in list(inventory):
        obj = json.loads(Path(artifact).read_text())
        for field in ('input_hashes', 'artifact_hashes', 'replay_input_hashes'):
            for path, expected in obj.get(field, {}).items():
                if isinstance(expected, dict):
                    expected = expected.get('sha256')
                if not isinstance(expected, str) or len(expected) != 64:
                    continue
                refs += 1
                p = Path(path)
                if not p.is_absolute() and str(p).startswith('rig_realism/'):
                    p = Path('..')/p
                if not p.exists():
                    missing.append({'artifact': artifact, 'field': field, 'source': path})
                elif digest(p) != expected:
                    drift.append({'artifact': artifact, 'field': field, 'source': path, 'expected': expected,
                                  'current': digest(p), 'matching_archives': archives.get(expected, [])})
    check('all recorded provenance references have live paths', not missing)
    check('historical source drift recoverable from matching immutable archives', all(d['matching_archives'] for d in drift))

    # Reproduce the actual midpoint omission without running an interval search.
    short = [{'source_id': 1, 'start': 0., 'end': 1.}, {'source_id': 2, 'start': .1, 'end': .2}]
    old_active = [x['source_id'] for x in short if x['start'] <= .5 < x['end']]
    rejection = None
    try:
        held_sources_for_segment({'selected_source_ids': [1, 2], 'source_records': short}, {'roles': [[1, 0], [2, 1]]}, 0., 1.)
    except ValueError as exc:
        rejection = str(exc)
    check('old midpoint filter omits short hold, new guard rejects before grading', old_active == [1] and rejection and 'split at duty edges' in rejection)
    coverage = []
    for key in ('clear', 'jerk'):
        pp, pt = read(key, 'PROTOCOL.json'), read(key, 'PATCH.json')
        coverage.append({'root': NAMES[key], 'segments': [[x['source_id'] for x, _ in held_sources_for_segment(pp, pt, lo, hi)] for lo, hi in zip(pt['times'], pt['times'][1:])]})
    check('saved clearance and jerk patches do not trigger coverage rejection', all(x['segments'] == [[15], [15], [16]] for x in coverage))

    # Two concrete, synthetic predicate counterexamples: not saved-patch errors.
    white = {'pitch': 60, 'black': False, 'x': 0., 'w': .024, 'y0': 0., 'l': .15, 'z': .012, 'gap': .0006}
    black = {'pitch': 61, 'black': True, 'x': .010, 'w': .010, 'y0': .05, 'l': .09, 'z': .024}
    examples = []
    for name, keys, pad in [
        ('five_micrometres_outside_white_x', {60: white}, [.024/2-.0006+5e-6, .025, .01]),
        ('exact_black_x_edge', {60: white, 61: black}, [.010-.010/2, .075, .01]),
    ]:
        qa, strict = bool(pad_on_key(pad, white, keys)), bool(on_key(60, pad, keys))
        check(f'QA/strict predicate separation: {name}', qa and not strict)
        examples.append(dict(name=name, pad=pad, qa_owned=qa, strict_owned=strict))

    assert os.environ.get('HAND_SCALE') == proto['hand_scale']
    rig = HandRig(proto['side'])
    frame = piano.hand_frame_from_plan(1 if proto['side'] == 'R' else -1, 0., 0., 0.)
    rotation, _ = rig.root_from_hand_frame(frame, np.zeros(3))
    keyboard = {k['pitch']: k for k in piano.keyboard()}
    q, v, acc = [np.asarray(patch[k], float) for k in ('coordinates', 'velocities', 'accelerations')]
    production_sites = []
    for i, (lo, hi) in enumerate(zip(patch['times'], patch['times'][1:])):
        c = coefficients(q[i], v[i], acc[i], q[i+1], v[i+1], acc[i+1], hi-lo)
        for rec, finger in held_sources_for_segment(proto, patch, lo, hi):
            qa_fail, strict_fail, min_depth = 0, 0, float('inf')
            for u in np.linspace(0., 1., 257):
                coord = value(c, u)
                _, _, pts = rig.points(np.r_[coord[:3], np.zeros(3), coord[3:]], rotation)
                pad = rig.chains[finger].effector(pts[finger], rig._rots[finger])
                qa_fail += not pad_on_key(pad, keyboard[rec['pitch']], keyboard)
                strict_fail += not on_key(rec['pitch'], pad, keyboard)
                min_depth = min(min_depth, key_depth(rec['pitch'], pad, keyboard, piano.KEY_TRAVEL))
            production_sites.append(dict(segment=i, source_id=rec['source_id'], finger=finger, sites=257,
                qa_ownership_failures=qa_fail, strict_ownership_failures=strict_fail, minimum_strict_depth=min_depth))
    # This is diagnostic data, not a requirement that evidence must come out green.
    # No finite replay is promoted into an all-time actuation certificate.
    own_sources = ['lab/piano_iteration15_audit.py', 'lab/piano_interval_contact_trial.py',
                   'tests/test_interval_contact_duty_coverage.py', 'blockout/contact.py']
    inventory.update({p: digest(Path(p)) for p in own_sources})
    for key in ('contact', 'bed', 'robust'):
        expected = r[key]['input_hashes'][str(BASE/NAMES['clear']/'PATCH.json')]
        check(f'{key}: same saved clearance motion hash', expected == digest(BASE/NAMES['clear']/'PATCH.json'))
    result = dict(schema='piano-iteration15-evidence-audit/v1', checks=checks, checks_satisfied=len(checks),
        transition=transition, partitions=partitions, boundary=boundary['boundaries'],
        timing_errors=timing_errors, jerk_reduction=jerk_reduction,
        weighted_bed_overlap_allowance=overlap_allowance,
        provenance=dict(hash_references=refs, live_matching=refs-len(drift)-len(missing), historical_drift=drift, missing=missing),
        duty_coverage=coverage, omission_example=dict(old_active=old_active, corrected_rejection=rejection),
        predicate_counterexamples=examples, saved_patch_strict_native_replay=production_sites,
        regression_result='28 tests OK (20 existing hand-potential + 8 coverage regressions); see VERIFICATION.txt',
        input_artifact_and_source_hashes=inventory,
        performance_accepted=False, full_actuation_certified=False, host_canonical_checkpoint=False,
        new_optimization_or_deployment_run=False)
    dest = BASE/'piano_iteration15_20261015_audit'
    dest.mkdir(exist_ok=False)
    text = json.dumps(result, indent=2, allow_nan=False)+'\n'
    (dest/'RESULT.json').write_text(text)
    print(json.dumps(dict(audit_checks_satisfied=len(checks), output=str(dest/'RESULT.json'),
        provenance=result['provenance'], saved_patch_strict_native_replay=production_sites,
        performance_accepted=False), indent=2))


if __name__ == '__main__':
    run()
