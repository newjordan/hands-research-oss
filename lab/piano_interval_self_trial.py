"""Measure native self-separation proxy on immutable patches; NOT admission.

From rig_realism: HAND_SCALE=.7284 PYTHONPATH=. ../mv_tools/.venv/bin/python
-m lab.piano_interval_self_trial --roots ... --out <fresh-directory>
All native different-finger pairs are required. Native power-basis replay and
small-box comparisons are diagnostics separate from the interval certificate.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import time

import mpmath
import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.interval_self import SelfIntervals
from lab.piano_context_preparation_audit import value
from lab.piano_interval_contact_trial import coefficients, digest


def partition(grade):
    cells = grade['cells']
    assert cells and cells[0]['start'] == 0. and cells[-1]['end'] == 1.
    assert all(c['start'] < c['end'] for c in cells)
    assert all(a['end'] == b['start'] for a, b in zip(cells, cells[1:]))
    assert sum(grade['partition_fraction'].values()) == 1.
    fractions = {s: sum(c['end']-c['start'] for c in cells if c['status'] == s)
                 for s in ('certified', 'witnessed_violation', 'unresolved')}
    assert fractions == grade['partition_fraction']
    status = ('witnessed_violation' if fractions['witnessed_violation'] else
              'unresolved' if fractions['unresolved'] else 'certified')
    assert grade['status'] == status


def native_clearances(rig, rotation, coord):
    return rig.finger_clearances(np.r_[coord[:3], np.zeros(3), coord[3:]], rotation)


def run(roots, out, max_depth, max_cells):
    sources = ['blockout/rig/interval_self.py', 'blockout/rig/interval_contact.py',
               'lab/piano_interval_self_trial.py', 'lab/piano_interval_contact_trial.py',
               'lab/piano_context_preparation_audit.py', 'blockout/rig/hand.py',
               'blockout/rig/ik.py', 'blockout/rig/skeleton.py', 'blockout/rig/skin_contact.py',
               'blockout/piano.py', 'blockout/rig/furelise_cal.json',
               'blockout/rig/comfort.json', 'blockout/rig/comfort_mediapipe.json',
               'blockout/hand_model/skeleton.json', 'blockout/human_ref.json',
               'requirements-interval-contact.txt']
    sources += [str(root/name) for root in roots for name in ('PATCH.json', 'PROTOCOL.json')]
    captured = {p: Path(p).read_bytes() for p in sources}
    hashes = {p: hashlib.sha256(data).hexdigest() for p, data in captured.items()}
    out.mkdir(parents=True, exist_ok=False)
    (out/'sources').mkdir()
    for p, data in captured.items():
        path = out/'sources'/hashes[p]
        if not path.exists():
            path.write_bytes(data)
    begin, patches = time.perf_counter(), []
    for root in roots:
        proto, patch = (json.loads(captured[str(root/n)]) for n in ('PROTOCOL.json', 'PATCH.json'))
        assert os.environ.get('HAND_SCALE') == proto['hand_scale']
        rig = HandRig(proto['side'])
        frame = piano.hand_frame_from_plan(1 if proto['side'] == 'R' else -1, 0., 0., 0.)
        rotation, _ = rig.root_from_hand_frame(frame, np.zeros(3))
        ci = SelfIntervals(rig, rotation, {})
        q, v, a, ts = [np.asarray(patch[k], float) for k in ('coordinates', 'velocities', 'accelerations', 'times')]
        assert q.shape == v.shape == a.shape == (len(ts), 3+len(rig.lo))
        assert len(ts) >= 2 and np.isfinite(ts).all() and np.all(np.diff(ts) > 0)
        assert all(np.isfinite(z).all() for z in (q, v, a))
        minimum = proto['spec']['minimum_self_clearance']
        assert np.isfinite(minimum)
        pair_ids = [[list(rig._skin_ids[int(j)]) for j in pair] for pair in rig._skin_pairs]
        segments = []
        for i, h in enumerate(np.diff(ts)):
            started = time.perf_counter()
            controls = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            coeff = coefficients(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            replay = [native_clearances(rig, rotation, value(coeff, u)) for u in np.linspace(0, 1, 257)]
            replay = np.asarray(replay)
            grades = []
            for j, pair in enumerate(rig._skin_pairs):
                grade = ci.classify(controls, j, minimum, max_depth=max_depth, max_cells=max_cells)
                partition(grade)
                miss = 0.
                for u in (0., .25, .5, .75, 1.):
                    coord = value(coeff, u)
                    box = [ci.iv.mpf([float(z)-2e-13, float(z)+2e-13]) for z in coord]
                    enclosed = ci.pair_clearance(box, pair)
                    native = native_clearances(rig, rotation, coord)[j]
                    miss = max(miss, float(enclosed.a)-native, native-float(enclosed.b))
                assert miss == 0., ('small-box native enclosure diagnostic failed', i, j, miss)
                witnesses = []
                for cell in grade['cells']:
                    if cell['status'] != 'witnessed_violation':
                        continue
                    u = cell['witness_fraction']
                    native = float(native_clearances(rig, rotation, value(coeff, u))[j])
                    assert native < minimum, ('interval witness not reproduced', i, j)
                    witnesses.append(dict(fraction=u, time=float(ts[i]+u*h), native_clearance=native))
                failures = int(np.sum(replay[:, j] < minimum))
                if grade['status'] == 'certified':
                    assert failures == 0, ('certificate contradicted by native replay', i, j)
                probe = ci.classify(controls, j, minimum, max_depth=0, max_cells=1)
                partition(probe)
                grade.update(pair_index=j, bones=pair_ids[j], numeric_replay_sites=257,
                    numeric_replay_failed_sites=failures,
                    minimum_sampled_clearance=float(np.min(replay[:, j])),
                    small_box_enclosure_miss=miss, witnesses=witnesses,
                    budget_probe_status=probe['status'])
                grades.append(grade)
            row = dict(segment=i, start=float(ts[i]), end=float(ts[i+1]), grades=grades,
                status_counts=dict(Counter(g['status'] for g in grades)),
                evaluated_cells=sum(g['evaluated_cells'] for g in grades),
                minimum_sampled_clearance=float(np.min(replay)),
                numeric_replay_pose_sites=257, numeric_pair_checks=int(replay.size),
                numeric_failed_pair_checks=int(np.sum(replay < minimum)),
                elapsed=time.perf_counter()-started)
            segments.append(row)
            # An interrupted measurement remains explicitly partial; RESULT is
            # only emitted after complete all-pair/all-segment coverage.
            (out/f'{root.name}_segment{i}.json').write_text(json.dumps(row, indent=2)+'\n')
            print(root.name, i, row['status_counts'], 'cells', row['evaluated_cells'],
                  'min_native', row['minimum_sampled_clearance'], 'elapsed', row['elapsed'], flush=True)
        patches.append(dict(root=str(root), minimum_self_clearance=minimum,
            native_pair_count=len(pair_ids), pair_ids=pair_ids, segments=segments))
    assert all(digest(p) == sha for p, sha in hashes.items()), 'source changed during measurement'
    assert all(digest(out/'sources'/sha) == sha for sha in hashes.values())
    result = dict(schema='piano-interval-self-research/v1', status='reported',
        scope='native different-finger closest-axis skin-tube proxy ONLY, not complete skin or safety',
        method='30-dps outward interval FK, five-candidate branch hull, Bernstein subdivision',
        frozen_inputs='binary64 reconstructed rig constants, native branch knots and axial radius, exact-real Hermite endpoints/duration',
        patches=patches, max_depth=max_depth, max_cells=max_cells, mpmath=mpmath.__version__,
        input_hashes=hashes, input_hashes_unchanged=True,
        environment={k: os.environ.get(k) for k in ('HAND_SCALE', 'RIG_CAL_PARTS', 'RIG_NO_FURELISE', 'RIG_COMFORT', 'HAND_MODEL')},
        production_motion_changed=False, performance_accepted=False, elapsed=time.perf_counter()-begin)
    (out/'RESULT.json').write_text(json.dumps(result, indent=2)+'\n')
    summary = dict(schema='piano-interval-self-summary/v1', status='reported',
        evidence_sha256=digest(out/'RESULT.json'), input_hashes=hashes,
        patches=[dict(root=p['root'], minimum_self_clearance=p['minimum_self_clearance'],
            native_pair_count=p['native_pair_count'],
            segments=[{k: v for k, v in s.items() if k != 'grades'} for s in p['segments']],
            budget_probe_counts=dict(Counter(g['budget_probe_status'] for s in p['segments'] for g in s['grades'])),
            witness_count=sum(len(g['witnesses']) for s in p['segments'] for g in s['grades'])) for p in patches],
        snapshot_references_checked=len(hashes), production_motion_changed=False, performance_accepted=False,
        limitations=['native clearance proxy only; thumb metacarpal, same-finger pairs, palm and mesh excluded',
                     'negative allowed clearance is not zero overlap',
                     'native finite replay is diagnostic, not all-time proof',
                     'witness-containing widths are not violation duration',
                     'frozen exact-real proxy, not all native binary64 paths',
                     'unresolved never admits'], elapsed=result['elapsed'])
    (out/'SUMMARY.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--roots', type=Path, nargs='+', required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--max-depth', type=int, default=18)
    parser.add_argument('--max-cells', type=int, default=4095)
    args = parser.parse_args()
    run(args.roots, args.out, args.max_depth, args.max_cells)
