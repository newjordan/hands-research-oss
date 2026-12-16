"""Measure continuous mechanical-bed subgrades on immutable saved patches.

Numerical power-basis/native replay is separate diagnostic evidence, never an
all-time certificate. Run from rig_realism with the frozen HAND_SCALE.
"""
import argparse
import json
import os
from pathlib import Path
import time

import mpmath
import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.interval_keybed import KeybedIntervals
from lab.piano_context_preparation_audit import value
from lab.piano_interval_contact_trial import coefficients, digest


def native_margins(rig, rotation, coord, tolerance, finger):
    rr, rp, points = rig.points(np.r_[coord[:3], np.zeros(3), coord[3:]], rotation)
    samples = [ch.samples(pt, rot) for ch, pt, rot in zip(rig.chains, points, rig._rots)]
    rows = samples[finger]
    C = np.array([r[2] for r in rows])
    low, w = (np.array([r[k] for r in rows]) for k in (3, 4))
    floor = piano.surface_under_soft_v(C[:, 0], C[:, 1], .8*w,
                                      np.ones(len(piano._WHITES)), np.ones(len(piano._BLACKS)))
    margins = low+piano.KEYBED_COMPLIANCE+tolerance/np.sqrt(piano.KEYBED_STOP_W)-floor
    # Distinct native emitter: its bed suffix must match our scalar calculation.
    env = np.asarray(piano._key_env({}, [False]*5, rig=rig, pressing_keys=[None]*5)(samples, rr, rp))
    start = sum(len(s) for s in samples[:finger])
    n = sum(map(len, samples))
    residual = env[n+start:n+start+len(rows)]
    expected = np.sqrt(piano.KEYBED_STOP_W)*np.maximum(floor-low-piano.KEYBED_COMPLIANCE, 0.)
    assert np.max(abs(residual-expected)) < 2e-15
    return margins, rows


def run(roots, out, max_depth, max_cells):
    sources = ['blockout/rig/interval_keybed.py', 'blockout/rig/interval_contact.py',
               'lab/piano_interval_keybed_trial.py', 'lab/piano_interval_contact_trial.py',
               'lab/piano_context_preparation_audit.py', 'blockout/piano.py', 'blockout/rig/hand.py',
               'blockout/rig/ik.py', 'blockout/rig/skeleton.py', 'blockout/rig/skin_contact.py',
               'blockout/rig/furelise_cal.json', 'blockout/rig/comfort.json',
               'blockout/rig/comfort_mediapipe.json', 'blockout/hand_model/skeleton.json',
               'blockout/human_ref.json', 'requirements-interval-contact.txt']
    sources = [p for p in sources if Path(p).is_file()]
    sources += [str(root/name) for root in roots for name in ('PATCH.json', 'PROTOCOL.json')]
    hashes = {p: digest(p) for p in sources}
    out.mkdir(parents=True, exist_ok=False)
    begin, patches = time.perf_counter(), []
    for root in roots:
        proto, patch = (json.loads((root/n).read_text()) for n in ('PROTOCOL.json', 'PATCH.json'))
        assert os.environ.get('HAND_SCALE') == proto['hand_scale']
        rig = HandRig(proto['side'])
        frame = piano.hand_frame_from_plan(1 if proto['side'] == 'R' else -1, 0., 0., 0.)
        rotation, _ = rig.root_from_hand_frame(frame, np.zeros(3))
        ci = KeybedIntervals(rig, rotation, {k['pitch']: k for k in piano.keyboard()}, piano)
        q, v, a, ts = [np.asarray(patch[k], float) for k in ('coordinates', 'velocities', 'accelerations', 'times')]
        assert q.shape == v.shape == a.shape == (len(ts), 3+len(rig.lo))
        assert len(ts) >= 2 and np.isfinite(ts).all() and np.all(np.diff(ts) > 0)
        assert all(np.isfinite(x).all() for x in (q, v, a))
        tolerance = proto['spec']['environment_tolerance']
        segments = []
        for i, h in enumerate(np.diff(ts)):
            controls = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            c = coefficients(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            for finger in range(5):
                started = time.perf_counter()
                result = ci.classify(controls, finger, tolerance, max_depth=max_depth, max_cells=max_cells)
                witness_us = {cell['witness_fraction'] for cell in result['cells'] if cell['status'] == 'witnessed_violation'}
                us = sorted(set(np.linspace(0, 1, 257).tolist()) | witness_us)
                failed, reproduced, enclosure_miss = 0, 0, 0.
                minimum, worst = float('inf'), None
                for u in us:
                    coord = value(c, u)
                    margins, native = native_margins(rig, rotation, coord, tolerance, finger)
                    failed += bool(np.min(margins) < 0)
                    if u in witness_us:
                        reproduced += bool(np.min(margins) < 0)
                    if np.min(margins) < minimum:
                        minimum = float(np.min(margins))
                        k = int(np.argmin(margins))
                        worst = dict(fraction=u, time=float(ts[i]+u*h), bone=native[k][0], section_u=native[k][1])
                    if u in (0., .25, .5, .75, 1.):
                        box = [ci.iv.mpf([float(z)-2e-13, float(z)+2e-13]) for z in coord]
                        iv_margins = list(ci.margins(box, finger, tolerance).values())
                        enclosure_miss = max(enclosure_miss, max(max(float(z.a)-m, m-float(z.b), 0.)
                            for z, m in zip(iv_margins, margins)))
                assert reproduced == len(witness_us), 'interval collision witness not reproduced'
                assert enclosure_miss == 0., 'native scalar margin outside small-box interval enclosure'
                if result['status'] == 'certified':
                    assert failed == 0, 'keybed certificate contradicted by native replay'
                cells = result['cells']
                assert cells[0]['start'] == 0. and cells[-1]['end'] == 1.
                assert all(x['end'] == y['start'] for x, y in zip(cells, cells[1:]))
                assert sum(result['partition_fraction'].values()) == 1.
                result.update(segment=i, finger=finger, start=float(ts[i]), end=float(ts[i+1]),
                    numeric_replay_sites=len(us), numeric_replay_failed_sites=failed,
                    minimum_sampled_margin=minimum, worst_sampled_site=worst,
                    witness_count=len(witness_us), independently_reproduced_witnesses=reproduced,
                    max_margin_enclosure_miss=enclosure_miss, elapsed=time.perf_counter()-started)
                segments.append(result)
                print(root.name, i, finger, result['status'], result['evaluated_cells'],
                      result['partition_fraction'], 'sample_margin', minimum, flush=True)
        patches.append(dict(root=str(root), environment_tolerance=tolerance, grades=segments))
    assert all(digest(p) == h for p, h in hashes.items())
    report = dict(schema='piano-interval-keybed-research/v1', patches=patches,
        scope='all-time native 12-section/digit mechanical keybed residual ONLY; not complete collision safety',
        frozen_inputs='binary64 rig constants and Hermite endpoints/duration, exact-real interval extension',
        mpmath=mpmath.__version__, max_depth=max_depth, max_cells=max_cells,
        input_hashes=hashes, input_hashes_unchanged=True,
        policy=dict(environment_tolerance='per patch', keybed_compliance=piano.KEYBED_COMPLIANCE,
                    keybed_weight=piano.KEYBED_STOP_W, probe_width_multiplier='.8*.8',
                    penetration_limit_formula='KEYBED_COMPLIANCE + patch.environment_tolerance/sqrt(KEYBED_STOP_W)'),
        environment={k: os.environ.get(k) for k in ('HAND_SCALE', 'RIG_CAL_PARTS', 'RIG_NO_FURELISE', 'RIG_COMFORT', 'HAND_MODEL')},
        production_motion_changed=False, performance_accepted=False, elapsed=time.perf_counter()-begin)
    (out/'RESULT.json').write_text(json.dumps(report, indent=2)+'\n')
    print('RESULT saved', out/'RESULT.json', 'elapsed', report['elapsed'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--roots', nargs='+', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--max-depth', type=int, default=18)
    parser.add_argument('--max-cells', type=int, default=8191)
    args = parser.parse_args()
    run(args.roots, args.out, args.max_depth, args.max_cells)
