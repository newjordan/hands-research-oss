"""Bounded evidence checks + zero-overlap diagnostic, not performance acceptance."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.interval_self import SelfIntervals
from lab.piano_context_preparation_audit import value
from lab.piano_interval_contact_trial import coefficients, digest
from lab.piano_interval_self_trial import native_clearances, partition


def run(evidence, controls, out):
    checks = 0

    def require(condition, message):
        nonlocal checks
        assert condition, message
        checks += 1

    paths = [evidence/'RESULT.json', evidence/'SUMMARY.json', controls/'RESULT.json']
    raw = {str(p): p.read_bytes() for p in paths}
    result, summary, negative = [json.loads(raw[str(p)]) for p in paths]
    evidence_hashes = {p: hashlib.sha256(data).hexdigest() for p, data in raw.items()}
    require(summary['evidence_sha256'] == evidence_hashes[str(paths[0])], 'summary identity')
    for root, data in ((evidence, result), (controls, negative)):
        for path, sha in data['input_hashes'].items():
            require(digest(path) == sha, 'current source identity '+path)
            require(digest(root/'sources'/sha) == sha, 'archived source identity '+path)
    total_poses = total_pairs = total_boxes = 0
    counts, zero_witnesses = [], []
    for p in result['patches']:
        root = Path(p['root'])
        proto, patch = [json.loads((root/n).read_text()) for n in ('PROTOCOL.json', 'PATCH.json')]
        require(os.environ.get('HAND_SCALE') == proto['hand_scale'], 'hand scale')
        rig = HandRig(proto['side'])
        frame = piano.hand_frame_from_plan(1 if proto['side'] == 'R' else -1, 0., 0., 0.)
        rotation, _ = rig.root_from_hand_frame(frame, np.zeros(3))
        ci = SelfIntervals(rig, rotation, {})
        n_pairs = len(rig._skin_pairs)
        require(p['native_pair_count'] == n_pairs == 78, 'all native pairs')
        require(p['pair_ids'] == [[list(rig._skin_ids[int(j)]) for j in pair] for pair in rig._skin_pairs], 'pair identities')
        q, v, a, ts = [np.asarray(patch[k], float) for k in ('coordinates', 'velocities', 'accelerations', 'times')]
        require([s['segment'] for s in p['segments']] == list(range(len(ts)-1)), 'all segments')
        probes, cells = {}, 0
        for s in p['segments']:
            i = s['segment']
            require(s['start'] == ts[i] and s['end'] == ts[i+1], 'segment times')
            require([g['pair_index'] for g in s['grades']] == list(range(n_pairs)), 'complete pair grades')
            total_poses += s['numeric_replay_pose_sites']
            total_pairs += s['numeric_pair_checks']
            require(s['numeric_failed_pair_checks'] == 0, 'native diagnostic failures')
            for g in s['grades']:
                partition(g)
                require(g['status'] == 'certified', 'all-time proxy status')
                require(all(c['lower_margin'] >= 0 for c in g['cells']), 'nonnegative displayed certificate bounds')
                require(g['numeric_replay_sites'] == 257 and g['numeric_replay_failed_sites'] == 0, 'pair replay')
                require(g['small_box_enclosure_miss'] == 0, 'small-box comparison')
                total_boxes += 5
                probes[g['budget_probe_status']] = probes.get(g['budget_probe_status'], 0)+1
                cells += g['evaluated_cells']
        # On the UNMODIFIED third segment, test the tightest sampled pair against
        # zero overlap, a diagnostic criterion only. Saved policy stays -.0005m.
        s = p['segments'][-1]
        g = min(s['grades'], key=lambda g: g['minimum_sampled_clearance'])
        i, j = s['segment'], g['pair_index']
        h = ts[i+1]-ts[i]
        curve = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
        grade = ci.classify(curve, j, 0., max_depth=20, max_cells=4095)
        partition(grade)
        require(grade['status'] == 'witnessed_violation', 'zero overlap counterexample')
        coeff = coefficients(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
        witnesses = []
        for c in grade['cells']:
            if c['status'] != 'witnessed_violation':
                continue
            u = c['witness_fraction']
            native = float(native_clearances(rig, rotation, value(coeff, u))[j])
            require(native < 0., 'native zero overlap witness')
            require(c['witness_margin'][1] < 0., 'displayed definite negative bound')
            witnesses.append(dict(fraction=u, time=float(ts[i]+u*h), native_clearance=native,
                                  exact_real_clearance_enclosure=c['witness_margin']))
        zero_witnesses.append(dict(root=str(root), segment=i, pair_index=j, bones=g['bones'],
            diagnostic_minimum=0., saved_minimum=p['minimum_self_clearance'],
            status=grade['status'], witnesses=witnesses, evaluated_cells=grade['evaluated_cells'],
            note='Zero-overlap diagnostic, NOT a saved-policy failure or changed policy'))
        counts.append(dict(root=str(root), pair_segments=n_pairs*len(p['segments']),
            certified=n_pairs*len(p['segments']), evaluated_cells=cells, budget_probes=probes,
            sampled_minimum_clearance=min(s['minimum_sampled_clearance'] for s in p['segments'])))
    for c in negative['negative_controls']:
        require(c['grade']['status'] == 'witnessed_violation', 'negative-control status')
        require(c['native_clearance'] < c['minimum_clearance'], 'negative-control native witness')
        require(c['saved_motion_changed'] is False, 'diagnostic copy only')
        partition(c['grade'])
    for path, sha in result['input_hashes'].items():
        require(digest(path) == sha, 'source stable after audit')
    require(all(digest(p) == sha for p, sha in evidence_hashes.items()), 'evidence stable after audit')
    out.mkdir(parents=True, exist_ok=False)
    own = Path(__file__)
    own_bytes = own.read_bytes()
    (out/'SOURCE.py').write_bytes(own_bytes)
    final = dict(schema='piano-interval-self-evidence/v1', status='reported',
        local_evidence_assertions_satisfied=checks, not_host_checkpoint=True,
        evidence_hashes=evidence_hashes, source_sha256=hashlib.sha256(own_bytes).hexdigest(),
        patches=counts, numeric_replay_pose_sites=total_poses, numeric_pair_checks=total_pairs,
        small_box_pair_checks=total_boxes, numeric_failed_pair_checks=0,
        zero_overlap_diagnostics=zero_witnesses,
        negative_controls=[{k: c[k] for k in ('root','joint_index','offset_radians','pair_index','bones',
                           'native_clearance','minimum_clearance','tested_candidates')} for c in negative['negative_controls']],
        environment={k: os.environ.get(k) for k in ('HAND_SCALE','RIG_CAL_PARTS','RIG_LIMITS','RIG_NO_FURELISE','RIG_COMFORT','HAND_MODEL')},
        python=sys.version, numpy=np.__version__, production_motion_changed=False,
        performance_accepted=False)
    (out/'RESULT.json').write_text(json.dumps(final, indent=2)+'\n')
    print(json.dumps(final, indent=2), flush=True)


if __name__ == '__main__':
    run(*(Path(p) for p in sys.argv[1:]))
