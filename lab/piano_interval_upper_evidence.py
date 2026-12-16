"""Audit immutable upper-key evidence and measure diagnostic-only controls."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.interval_upper import UpperKeyIntervals
from lab.piano_context_preparation_audit import value
from lab.piano_interval_contact_trial import coefficients, digest
from lab.piano_interval_upper_trial import native, partition, temporal_pieces


def audit(evidence, out):
    out.mkdir(parents=True, exist_ok=False)
    report = json.loads((evidence/'RESULT.json').read_text())
    checks = 0

    def require(condition, label):
        nonlocal checks
        if not condition:
            raise AssertionError(label)
        checks += 1

    require(report['status'] == 'reported', 'research claim')
    require(report['production_motion_changed'] is False, 'motion unchanged')
    require(report['performance_accepted'] is False, 'no performance acceptance')
    sources = dict(report['input_hashes'])
    sources.update({p: digest(p) for p in ('lab/piano_interval_upper_evidence.py',
                                         'lab/HAND_INTERVAL_UPPER_API.md')})
    sources[str(evidence/'RESULT.json')] = digest(evidence/'RESULT.json')
    (out/'source_snapshot').mkdir()
    for path, h in sources.items():
        data = Path(path).read_bytes()
        require(hashlib.sha256(data).hexdigest() == h, 'live source hash '+path)
        archive = out/'source_snapshot'/h
        if not archive.exists():
            archive.write_bytes(data)
        if path in report['input_hashes']:
            require(digest(evidence/'source_snapshot'/h) == h, 'trial archive hash')
    totals = Counter()
    summaries, controls, policy_sites, boundary_guards = [], [], [], []
    boundary_records = dict(source_records=[dict(source_id=0, start=0., end=.5, pitch=69),
                                            dict(source_id=1, start=.5, end=1., pitch=71)],
                            spec=dict(attack_lead=0., release_tail=0.))
    for kind, roles in (('two_keys_one_digit_at_exact_join', [[0, 1], [1, 1]]),
                        ('third_singleton_policy_at_exact_join', [[0, 1], [1, 2]])):
        try:
            temporal_pieces(boundary_records, dict(roles=roles), 0., 1.)
        except ValueError as e:
            boundary_guards.append(dict(kind=kind, error=str(e)))
            checks += 1
        else:
            raise AssertionError('unsupported exact-boundary policy accepted')
    for record in report['patches']:
        root = Path(record['root'])
        proto, patch = [json.loads((root/name).read_text()) for name in ('PROTOCOL.json', 'PATCH.json')]
        require(os.environ.get('HAND_SCALE') == proto['hand_scale'], 'scale')
        rig = HandRig(proto['side'])
        frame = piano.hand_frame_from_plan(1 if proto['side'] == 'R' else -1, 0., 0., 0.)
        rotation, _ = rig.root_from_hand_frame(frame, np.zeros(3))
        ci = UpperKeyIntervals(rig, rotation, {k['pitch']: k for k in piano.keyboard()}, piano)
        q, v, a, ts = [np.asarray(patch[k], float) for k in ('coordinates', 'velocities', 'accelerations', 'times')]
        expected = {(i, j, f) for i in range(len(ts)-1)
                    for j, _ in enumerate(temporal_pieces(proto, patch, ts[i], ts[i+1])) for f in range(5)}
        grades = record['grades']
        require(len(grades) == len(expected), 'complete grade count')
        require({(g['segment'], g['temporal_piece'], g['finger']) for g in grades} == expected,
                'complete unique segment/piece/digit grades')
        for g in grades:
            partition(g)
            checks += 5
            totals[g['status']] += 1
            totals['processed_cells'] += g['evaluated_cells']
            totals['leaves'] += len(g['cells'])
            totals['native_sites'] += g['numeric_replay_sites']
            totals['failed_native_sites'] += g['numeric_replay_failed_sites']
            totals['shallow_'+g['shallow_status']] += 1
            require(g['max_margin_enclosure_miss'] == 0, 'small-box residual enclosure')
            require(g['witness_count'] == g['independently_reproduced_witnesses'], 'witness replay count')
            if g['status'] == 'certified':
                require(g['numeric_replay_failed_sites'] == 0, 'certified native replay')
                require(all(c['status'] == 'certified' and c['lower_margin'] >= 0 for c in g['cells']),
                        'all certified leaves')
            i, f = g['segment'], g['finger']
            h = float(ts[i+1]-ts[i])
            power = coefficients(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            for c in g['cells']:
                require(c['status'] in ('certified', 'unresolved', 'witnessed_violation'), 'leaf status')
                if c['status'] != 'witnessed_violation':
                    continue
                u = c['witness_fraction']
                t = g['start']+(g['end']-g['start'])*u
                coord = value(power, (t-ts[i])/h)
                margins, sections, _, keys = native(rig, rotation, coord, g['allowed'], record['environment_tolerance'], f)
                j = int(np.argmin(margins))
                require(margins[j] < 0, 'independent audit witness replay')
                require(all(v[1] < 0 and v[0] <= v[1] for v in c['failing_margins'].values()),
                        'outward negative witness display')
                controls.append(dict(kind='saved_curve_failure', root=str(root), segment=i, finger=f,
                    time=float(t), fraction=u, bone=sections[j][0], section_u=sections[j][1],
                    native_margin=float(margins[j]), key=keys[f], interval_margins=c['failing_margins']))
        # Probe both neighboring policy pieces at the exact event and nextafter
        # clocks; this independently checks that the saved piece coverage has not
        # confused attack/release allowances with source note boundaries.
        for i in range(len(ts)-1):
            pieces = temporal_pieces(proto, patch, ts[i], ts[i+1])
            h = float(ts[i+1]-ts[i])
            power = coefficients(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            for left, right in zip(pieces, pieces[1:]):
                event = left[1]
                require(event == right[0], 'policy pieces contiguous')
                for t in (np.nextafter(event, -np.inf), event, np.nextafter(event, np.inf)):
                    actual = [None]*5
                    records = {r['source_id']: r for r in proto['source_records']}
                    for sid, digit in patch['roles']:
                        duty = records[sid]
                        if duty['start']-proto['spec']['attack_lead'] <= t <= duty['end']+proto['spec']['release_tail']:
                            require(actual[digit] is None, 'single policy key at event')
                            actual[digit] = duty['pitch']
                    require(actual in (left[2], right[2]), 'actual event policy covered')
                    coord = value(power, (t-ts[i])/h)
                    minimum = min(float(np.min(native(rig, rotation, coord, actual,
                        record['environment_tolerance'], f)[0])) for f in range(5))
                    require(minimum >= 0, 'native policy-boundary replay')
                    policy_sites.append(dict(root=str(root), time=float(t), allowed=actual, minimum_margin=minimum))
        summaries.append(dict(root=str(root), statuses=dict(Counter(g['status'] for g in grades)),
            minimum_sampled_margin=min(g['minimum_sampled_margin'] for g in grades),
            minimum_certified_bound=min(c['lower_margin'] for g in grades for c in g['cells'] if c['status']=='certified'),
            complete_grades=len(grades)))
        # Diagnostic-only constant copies: loss of compression permission and a
        # translated hand, without writing or modifying any production PATCH.
        for kind, pose, allowed in (
                ('remove_press_permission', q[-1].copy(), [None]*5),
                ('translate_z_minus_3mm', q[-1].copy()+np.r_[0., 0., -.003, np.zeros(len(rig.lo))],
                 grades[-1]['allowed'])):
            numeric = [native(rig, rotation, pose, allowed, record['environment_tolerance'], f)[0] for f in range(5)]
            f = min(range(5), key=lambda j: np.min(numeric[j]))
            require(float(np.min(numeric[f])) < 0, 'selected diagnostic native failure')
            constant = ci.bernstein(pose, np.zeros_like(pose), np.zeros_like(pose),
                                    pose, np.zeros_like(pose), np.zeros_like(pose), 1.)
            grade = ci.classify(constant, f, record['environment_tolerance'], allowed=allowed,
                                max_depth=0, max_cells=1)
            partition(grade)
            require(grade['status'] == 'witnessed_violation', 'diagnostic exact interval failure')
            controls.append(dict(kind=kind, diagnostic_only=True, root=str(root), finger=f, allowed=allowed,
                coordinate_sha256=hashlib.sha256(pose.tobytes()).hexdigest(), coordinates=pose.tolist(),
                native_margin=float(np.min(numeric[f])), grade=grade))
        # Reject unsupported requests without mutating or relaxing a physical gate.
        constant = ci.bernstein(q[0], np.zeros_like(q[0]), np.zeros_like(q[0]),
                                q[0], np.zeros_like(q[0]), np.zeros_like(q[0]), 1.)
        requests = [dict(allowed=[None]*4), dict(allowed=[69, 69, None, None, None]),
                    dict(allowed=[None]*5, max_depth=-1), dict(allowed=[None]*5, max_cells=0)]
        for kwargs in requests:
            try:
                ci.classify(constant, 0, record['environment_tolerance'], **kwargs)
            except ValueError:
                checks += 1
            else:
                raise AssertionError('invalid request admitted')
    require(totals['unresolved'] == 0, 'no unresolved full-budget grades')
    require(totals['witnessed_violation'] == 2, 'two separate rejected-curve failures')
    require(len(policy_sites) == 6, 'all newly split event clocks and nextafter sites')
    require(len([c for c in controls if c.get('diagnostic_only')]) == 4, 'four definite diagnostic controls')
    for path, h in sources.items():
        require(digest(path) == h and digest(out/'source_snapshot'/h) == h, 'unchanged and archived bytes')
    result = dict(schema='piano-interval-upper-evidence/v1', status='reported',
        scope='bounded local evidence consistency assertions, not interval soundness proof or host acceptance',
        evidence=str(evidence), evidence_sha256=digest(evidence/'RESULT.json'), totals=dict(totals),
        summaries=summaries, controls=controls, policy_event_sites=policy_sites,
        boundary_guard_controls=boundary_guards,
        local_assertions=checks, input_hashes=sources, production_motion_changed=False,
        performance_accepted=False)
    (out/'RESULT.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(local_assertions=checks, totals=dict(totals), summaries=summaries,
                         diagnostic_controls=4, policy_event_sites=len(policy_sites)), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    audit(args.evidence, args.out)
