"""Measure unique nominal key-depth attacks on unchanged saved candidates.

Bisection and native/de Casteljau replay are diagnostics only. The continuous
claim requires BOTH whole-window threshold confinement and strict interval rate.
No physical action, grace acceptance, musical policy or synthesis hooks.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from blockout.contact import key_depth, on_key
from blockout.rig.interval_key_transversality import KeyTransversalityIntervals, transverse_event
from lab.piano_key_threshold_trial import put
from lab.piano_moving_arrival_audit_v3 import bezier, casteljau
from lab.piano_pose_slack_trial import graph_from_protocol


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def partition(grade):
    """Independent exact dyadic leaf tiling check (not float fraction sums)."""
    edge = 0.
    for leaf in grade['cells']:
        assert leaf['start'] == edge and edge < leaf['end'] <= 1.
        edge = leaf['end']
    assert edge == 1.


def measure(candidate, out):
    protocol = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    c = json.loads(candidate.read_text())
    g = graph_from_protocol(json.loads(protocol.read_text()))
    ci = KeyTransversalityIntervals(g.rig, g.rotation, g.keyboard)
    ts = np.asarray(c['times'], float)
    q, v, a = [np.asarray(c[k], float) for k in ('coordinates', 'velocities', 'accelerations')]
    nets = [bezier(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(h))[0]
            for i, h in enumerate(np.diff(ts))]

    def native(t, finger, pitch):
        i = min(len(nets)-1, max(0, int(np.searchsorted(ts, t, side='right')-1)))
        u = (t-ts[i])/(ts[i+1]-ts[i])
        pad = g._geometry(casteljau(nets[i], u))[2][finger]
        return key_depth(pitch, pad, g.keyboard, .010), on_key(pitch, pad, g.keyboard)

    out.mkdir(parents=True, exist_ok=False)
    # Archive actual implementation and imports used by the interval/replay paths.
    sources = {str(p): sha(p) for root in ('blockout', 'lab')
               for p in Path(root).rglob('*.py') if '__pycache__' not in p.parts}
    sources[str(protocol)] = sha(protocol)
    sources[str(candidate)] = sha(candidate)
    sources['blockout/hand_model/skeleton.json'] = sha(Path('blockout/hand_model/skeleton.json'))
    put(out/'SOURCES.json', sources)
    (out/'sources').mkdir()
    for path, digest in sources.items():
        blob = out/'sources'/digest
        if not blob.exists():
            blob.write_bytes(Path(path).read_bytes())
    put(out/'CANDIDATE.json', c)
    summaries = []
    all_events = []
    for source, finger in c['roles']:
        pitch = g.by_id[source].pitch
        for threshold in (.2, .5, .8):
            # Proposal only: find a sign change with independent endpoint controls.
            intervals = [(l, r) for l, r in zip(ts, ts[1:])
                         if native(l, finger, pitch)[0] < threshold < native(r, finger, pitch)[0]]
            if len(intervals) != 1:
                raise ValueError('expected a unique proposing segment, NOT a root certificate')
            left, right = map(float, intervals[0])
            for _ in range(45):
                mid = (left+right)/2
                if native(mid, finger, pitch)[0] < threshold:
                    left = mid
                else:
                    right = mid
            hint = (left+right)/2
            bracket = (hint-1e-6, hint+1e-6)
            event = transverse_event(g, c, source, finger, threshold, bracket)
            for part in event['confinement']['parts']+event['rate_parts']:
                partition(part)
            # Reconstruct complete clipping schedule, don't just trust leaf counts.
            expected = [(i, max(float(ts[i]), bracket[0]), min(float(ts[i+1]), bracket[1]))
                        for i in range(len(ts)-1)
                        if max(ts[i], bracket[0]) < min(ts[i+1], bracket[1])]
            assert [(p['segment'], p['start'], p['end']) for p in event['rate_parts']] == expected
            relations = [(ts[0], bracket[0], 'below'), (*bracket, 'engaged'),
                         (bracket[1], ts[-1], 'above')]
            expected_conf = [(i, max(float(ts[i]), l), min(float(ts[i+1]), r), rel)
                             for i in range(len(ts)-1) for l, r, rel in relations
                             if max(ts[i], l) < min(ts[i+1], r)]
            assert [(p['segment'], p['start'], p['end'], p['relation'])
                    for p in event['confinement']['parts']] == expected_conf
            put(out/f'EVENT_{source}_{threshold}.json', event)
            # Native replay at the bracket ends plus a centered secant. No sampled
            # replay can promote an unresolved continuous classification.
            dl, ol = native(bracket[0], finger, pitch)
            dr, ore = native(bracket[1], finger, pitch)
            secant = (dr-dl)/(bracket[1]-bracket[0])
            summary = dict(source=source, finger=finger, pitch=pitch, threshold=threshold,
                status=event['status'], bracket=list(bracket),
                before_score_ms=[1000*(g.by_id[source].start-bracket[1]),
                                 1000*(g.by_id[source].start-bracket[0])],
                root_uniqueness_certified=event['root_uniqueness_certified'],
                depth_rate_at_root_per_s=event['depth_rate_at_unique_root_per_s'],
                diagnostic_depth_bracket=[dl, dr], diagnostic_engaged_ends=[ol, ore],
                diagnostic_secant_depth_rate_per_s=secant,
                evaluated_cells=event['evaluated_cells'],
                confinement_leaves=sum(len(p['cells']) for p in event['confinement']['parts']),
                rate_leaves=sum(len(p['cells']) for p in event['rate_parts']))
            if event['status'] == 'certified':
                assert ol and ore and dl < threshold < dr
                assert summary['depth_rate_at_root_per_s'][0] < secant < summary['depth_rate_at_root_per_s'][1]
            summaries.append(summary)
            all_events.append(event)
            print('TRANSVERSE_EVENT', json.dumps(summary), flush=True)

    # Declared negative controls exercise the actual saved motion, not synthetic
    # fixtures. Deliberately opposite direction, and an exhausted full-span query.
    event = all_events[0]
    part = event['rate_parts'][0]
    i, lo, hi = part['segment'], part['start'], part['end']
    B = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(ts[i+1]-ts[i]))
    net = ci.restrict_time(B, float(ts[i]), float(ts[i+1]), lo, hi)
    reverse = ci.classify_rate(net, event['finger'], event['pitch'], event['threshold'],
        ci.s(hi)-ci.s(lo), direction='decreasing')
    budget = ci.classify_rate(B, event['finger'], event['pitch'], event['threshold'],
        ci.s(ts[i+1])-ci.s(ts[i]), max_depth=0, max_cells=1)
    put(out/'REVERSE_DIRECTION.json', reverse)
    put(out/'BUDGET.json', budget)
    partition(reverse)
    partition(budget)
    assert reverse['status'] == 'witnessed_violation'
    assert budget['status'] == 'unresolved'
    result = dict(schema='native-key-transversality-trial/v1', status='reported',
        candidate=str(candidate), candidate_sha256=sha(candidate), protocol_sha256=sha(protocol),
        source_hashes=len(sources), events=summaries,
        event_verdicts={s: sum(e['status'] == s for e in summaries)
                        for s in ('certified', 'witnessed_violation', 'unresolved')},
        reverse_direction_status=reverse['status'], budget_status=budget['status'],
        leaf_and_piece_coverage_checked=True, diagnostic_replay_is_certificate=False,
        threshold_acoustically_calibrated=False, physical_note_on_certified=False,
        full_safety_certified=False, grace_calibrated=False, performance_accepted=False)
    put(out/'SUMMARY.json', result)
    print('TRANSVERSALITY_TRIAL', json.dumps(result), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    measure(a.candidate, a.out)


if __name__ == '__main__':
    main()
