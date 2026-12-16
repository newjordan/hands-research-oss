"""Immutable native upper-key measurement; diagnostics are not proof or acceptance."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import time

import mpmath
import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.interval_upper import UpperKeyIntervals
from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_context_preparation_audit import value
from lab.piano_interval_contact_trial import coefficients, digest, held_sources_for_segment


def temporal_pieces(proto, patch, start, end):
    records = {r['source_id']: r for r in proto['source_records']}
    windows = [(records[sid]['start']-proto['spec']['attack_lead'],
                records[sid]['end']+proto['spec']['release_tail'], f, records[sid]['pitch'])
               for sid, f in patch['roles']]
    boundaries = sorted({start, end} | {t for lo, hi, _, _ in windows for t in (lo, hi) if start < t < end})
    pieces = []
    for lo, hi in zip(boundaries, boundaries[1:]):
        mid, allowed = (lo+hi)/2, [None]*5
        for a, b, f, p in windows:
            if a <= mid <= b:
                if allowed[f] is not None:
                    raise ValueError('multiple candidate keys for one digit: split/selection extension needed')
                allowed[f] = p
        if len([p for p in allowed if p is not None]) != len(set(p for p in allowed if p is not None)):
            raise ValueError('duplicate key owners unsupported')
        pieces.append((lo, hi, allowed))
    # Native windows are closed. At coincident window edges the exact event
    # can have a third policy (both ending and beginning permissions), not either
    # neighboring open-time policy. Refuse such unsupported singleton states.
    for t in boundaries:
        exact = [None]*5
        for a, b, f, p in windows:
            if a <= t <= b:
                if exact[f] is not None:
                    raise ValueError('multiple candidate keys at exact policy boundary')
                exact[f] = p
        if len([p for p in exact if p is not None]) != len(set(p for p in exact if p is not None)):
            raise ValueError('duplicate key owners at exact policy boundary')
        adjacent = [policy for lo, hi, policy in pieces if lo <= t <= hi]
        if exact not in adjacent:
            raise ValueError('isolated boundary policy requires explicit point grading')
    return pieces


def split_at(ci, controls, fraction):
    left, right = [], []
    for row in controls:
        levels = [row]
        while len(levels[-1]) > 1:
            levels.append([(1-fraction)*a+fraction*b for a, b in zip(levels[-1], levels[-1][1:])])
        left.append([v[0] for v in levels])
        right.append([v[-1] for v in levels[::-1]])
    return left, right


def restrict(ci, controls, start, duration, lo, hi):
    # Frozen binary64 clock constants, all quotient arithmetic outward rounded.
    a = ci.s(0) if lo == start else (ci.s(lo)-ci.s(start))/ci.s(duration)
    b = ci.s(1) if hi == start+duration else (ci.s(hi)-ci.s(start))/ci.s(duration)
    if a.a < 0 or b.b > 1 or a.b >= b.a:
        raise ValueError('invalid restricted temporal domain')
    left = controls if b.a == b.b == 1 else split_at(ci, controls, b)[0]
    sub = left if a.a == a.b == 0 else split_at(ci, left, a/b)[1]
    return sub, a, b


def native(rig, rotation, coord, allowed, tolerance, finger):
    rr, rp, points = rig.points(np.r_[coord[:3], np.zeros(3), coord[3:]], rotation)
    samples = [ch.samples(pt, rot) for ch, pt, rot in zip(rig.chains, points, rig._rots)]
    keyboard = {k['pitch']: k for k in piano.keyboard()}
    depths, keys = {}, [None]*5
    for f, pitch in enumerate(allowed):
        if pitch is None:
            continue
        pad = rig.chains[f].effector(points[f], rig._rots[f])
        k = keyboard[pitch]
        if pad_on_key(pad, k, keyboard):
            travel = k['top']-key_surface(k, pad[1], 1.)
            depths[pitch] = float(np.clip((k['top']-pad[2])/max(travel, 1e-9), 0., 1.))
            keys[f] = pitch
    residuals = piano._key_env(depths, [p is not None for p in keys], rig=rig,
                               pressing_keys=keys)(samples, rr, rp)
    start = sum(len(s) for s in samples[:finger])
    residuals = np.asarray(residuals[start:start+len(samples[finger])])
    return tolerance-residuals, samples[finger], depths, keys


def partition(grade):
    cells = grade['cells']
    assert cells and cells[0]['start'] == 0 and cells[-1]['end'] == 1
    assert all(a['end'] == b['start'] for a, b in zip(cells, cells[1:]))
    assert all(c['start'] < c['end'] for c in cells)
    assert sum(grade['partition_fraction'].values()) == 1
    assert grade['status'] == ('witnessed_violation' if grade['partition_fraction']['witnessed_violation'] else
                               'unresolved' if grade['partition_fraction']['unresolved'] else 'certified')


def boundary_diagnostics(ci):
    """Independent native emitter measurements at give/skip/search branch edges."""
    k = next(k for k in ci.keyboard.values() if not k['black'] and k['pitch'] == 69)
    x = k['x']+k['w']/2-k['gap']-.8*.002
    rows = []
    for z in (.019999, .02, .020001, -.009):
        for dx in (-1e-8, 1e-8):
            c, w = np.array([x+dx, .02, z+.001]), .002
            sample = (2, .8, c, z, w)
            allowed = [None, 69, None, None, None]
            depths = {69: ci.s(.9)}
            ownership = [(False, False), (True, True)]+[(False, False)]*3
            margin = ci.section_margin(1, (2, .8, ci.array(c), ci.s(z), ci.s(w)),
                                       .0005, depths, allowed, ownership)
            samples = [[], [sample], [], [], []]
            actual = .0005-piano._key_env({69: .9}, [False, True, False, False, False],
                pressing_keys=allowed)(samples, np.eye(3), np.zeros(3))[0]
            miss = max(float(margin.a)-actual, actual-float(margin.b), 0.)
            assert miss < 2e-15, ('boundary enclosure miss', z, dx, miss)
            rows.append(dict(low=z, give_edge_dx=dx, native_margin=float(actual),
                interval=[math.nextafter(float(margin.a), -math.inf), math.nextafter(float(margin.b), math.inf)],
                floating_difference=miss))
    # Native white/clamped/black-search branches, with a nonuniform depth map.
    depth = {69: .8, 70: .4, 71: .9}
    DW, DB = piano._depth_arrays(depth)
    xs = [float(v-piano._MID_C) for v in (0., piano.WHITE_W, 3*piano.WHITE_W,
          len(piano._WHITES)*piano.WHITE_W)]
    xs += [float(ci.keyboard[p]['x']+dx) for p in (69, 71)
           for dx in (-piano.WHITE_W/2, 0., piano.WHITE_W/2)]
    xs += list(map(float, piano._BLACK_X[:2]))+[float(ci.keyboard[70]['x'])]
    misses = []
    for x0 in xs:
        for delta in (-2e-10, 0., 2e-10):
            for y in (-.001, .02, piano.WHITE_L-piano.BLACK_L, piano.FALLBOARD_Y):
                x = x0+delta
                z = ci.surface(ci.iv.mpf([x-2e-13, x+2e-13]), ci.iv.mpf([y-2e-13, y+2e-13]),
                               {p: ci.s(d) for p, d in depth.items()})
                actual = float(piano.surface_soft_v(np.array([x]), np.array([y]), DW, DB)[0])
                miss = max(float(z.a)-actual, actual-float(z.b), 0.)
                # Exact-real extension is not a binary64 execution proof. Near a
                # zero rail cancellation native floating arithmetic differs by
                # ~2e-20m even on a narrow coordinate box; record it explicitly.
                assert miss < 2e-15, ('surface branch discrepancy', x, y, miss)
                misses.append(miss)
    return dict(section_boundary_measurements=rows, surface_branch_sites=len(misses), max_surface_miss=max(misses))


def run(roots, out, max_depth, max_cells):
    sources = ['blockout/rig/interval_upper.py', 'blockout/rig/interval_keybed.py',
        'blockout/rig/interval_contact.py', 'lab/piano_interval_upper_trial.py',
        'lab/piano_interval_contact_trial.py', 'lab/piano_context_preparation_audit.py',
        'blockout/piano.py', 'blockout/rig/hand.py', 'blockout/rig/ik.py',
        'blockout/rig/skeleton.py', 'blockout/rig/skin_contact.py', 'blockout/rig_qa.py',
        'blockout/rig/furelise_cal.json', 'blockout/rig/comfort.json',
        'blockout/rig/comfort_mediapipe.json', 'blockout/hand_model/skeleton.json',
        'blockout/human_ref.json', 'requirements-interval-contact.txt']
    sources += [str(r/n) for r in roots for n in ('PATCH.json', 'PROTOCOL.json')]
    captured = {p: Path(p).read_bytes() for p in sources}
    hashes = {p: hashlib.sha256(data).hexdigest() for p, data in captured.items()}
    out.mkdir(parents=True, exist_ok=False)
    (out/'source_snapshot').mkdir()
    for p, data in captured.items():
        archive = out/'source_snapshot'/hashes[p]
        if not archive.exists():
            archive.write_bytes(data)
    started, patches = time.perf_counter(), []
    for root in roots:
        proto, patch = (json.loads((root/n).read_text()) for n in ('PROTOCOL.json', 'PATCH.json'))
        assert os.environ.get('HAND_SCALE') == proto['hand_scale']
        rig = HandRig(proto['side'])
        frame = piano.hand_frame_from_plan(1 if proto['side'] == 'R' else -1, 0., 0., 0.)
        rotation, _ = rig.root_from_hand_frame(frame, np.zeros(3))
        ci = UpperKeyIntervals(rig, rotation, {k['pitch']: k for k in piano.keyboard()}, piano)
        q, v, a, ts = [np.asarray(patch[k], float) for k in ('coordinates', 'velocities', 'accelerations', 'times')]
        assert q.shape == v.shape == a.shape == (len(ts), 3+len(rig.lo))
        assert len(ts) >= 2 and np.isfinite(ts).all() and np.all(np.diff(ts) > 0)
        assert all(np.isfinite(x).all() for x in (q, v, a))
        # Preflight every held duty and every discontinuity before spending budget.
        for i in range(len(ts)-1):
            held_sources_for_segment(proto, patch, ts[i], ts[i+1])
        pieces = [temporal_pieces(proto, patch, ts[i], ts[i+1]) for i in range(len(ts)-1)]
        tolerance, grades = proto['spec']['environment_tolerance'], []
        branches = boundary_diagnostics(ci)
        for i, h in enumerate(np.diff(ts)):
            controls = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            power = coefficients(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            for piece, (lo, hi, allowed) in enumerate(pieces[i]):
                sub, aa, bb = restrict(ci, controls, float(ts[i]), float(h), lo, hi)
                ua, ub = float(aa.mid), float(bb.mid)
                for finger in range(5):
                    begin = time.perf_counter()
                    grade = ci.classify(sub, finger, tolerance, allowed=allowed,
                                        max_depth=max_depth, max_cells=max_cells)
                    partition(grade)
                    witnesses = {c['witness_fraction'] for c in grade['cells'] if c['status'] == 'witnessed_violation'}
                    sites = sorted(set(np.linspace(0, 1, 257).tolist()) | witnesses)
                    failures, reproduced, enclosure_miss, minimum, worst = 0, 0, 0., math.inf, None
                    for u in sites:
                        original_u = ua+(ub-ua)*u
                        coord = value(power, original_u)
                        margins, native_sections, _, _ = native(rig, rotation, coord, allowed, tolerance, finger)
                        failed = bool(np.min(margins) < 0)
                        failures += failed
                        reproduced += u in witnesses and failed
                        if np.min(margins) < minimum:
                            j = int(np.argmin(margins))
                            minimum = float(margins[j])
                            worst = dict(fraction=u, original_fraction=original_u, time=float(ts[i]+original_u*h),
                                         bone=native_sections[j][0], section_u=native_sections[j][1])
                        if u in (0., .25, .5, .75, 1.):
                            box = [ci.iv.mpf([float(z)-2e-13, float(z)+2e-13]) for z in coord]
                            enclosure = list(ci.margins(box, finger, tolerance).values())
                            enclosure_miss = max(enclosure_miss, max(max(float(z.a)-m, m-float(z.b), 0.)
                                for z, m in zip(enclosure, margins)))
                    assert reproduced == len(witnesses), 'native emitter did not reproduce witness'
                    assert enclosure_miss == 0., 'native upper residual outside small-box enclosure'
                    if grade['status'] == 'certified':
                        assert failures == 0, 'native replay contradicts certificate'
                    shallow = ci.classify(sub, finger, tolerance, allowed=allowed, max_depth=0, max_cells=1)
                    grade.update(segment=i, temporal_piece=piece, start=lo, end=hi, allowed=allowed,
                        finger=finger, restriction=dict(original_start=float(ts[i]), original_duration=float(h),
                        start_clock=lo, end_clock=hi, rule='exact (clock-original_start)/original_duration; endpoints 0 and 1'),
                        numeric_replay_sites=len(sites), numeric_replay_failed_sites=failures,
                        minimum_sampled_margin=minimum, worst_sampled_site=worst, witness_count=len(witnesses),
                        independently_reproduced_witnesses=reproduced, max_margin_enclosure_miss=enclosure_miss,
                        shallow_status=shallow['status'], elapsed=time.perf_counter()-begin)
                    grades.append(grade)
                    print(root.name, i, piece, finger, grade['status'], grade['evaluated_cells'],
                          'native_min_margin', minimum, flush=True)
        patches.append(dict(root=str(root), environment_tolerance=tolerance, branch_diagnostics=branches, grades=grades))
    assert all(digest(p) == h for p, h in hashes.items())
    assert all(digest(out/'source_snapshot'/h) == h for h in hashes.values())
    report = dict(schema='piano-interval-upper-research/v1', status='reported', patches=patches,
        scope='native upper-surface section residual, QA pose-inferred moving keys; not production actuation or full collision',
        policy='one allowed key/digit; split at attack/release window edges; certify both closed neighboring pieces',
        frozen_inputs='binary64 rig/constants/windows/endpoints/durations, exact-real outward interval extension',
        mpmath=mpmath.__version__, max_depth=max_depth, max_cells=max_cells, input_hashes=hashes,
        environment={k: os.environ.get(k) for k in ('HAND_SCALE', 'RIG_CAL_PARTS', 'RIG_NO_FURELISE', 'RIG_COMFORT', 'HAND_MODEL')},
        input_hashes_unchanged=True, production_motion_changed=False, performance_accepted=False,
        elapsed=time.perf_counter()-started)
    (out/'RESULT.json').write_text(json.dumps(report, indent=2)+'\n')
    print('RESULT', out/'RESULT.json', 'seconds', report['elapsed'], flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--roots', type=Path, nargs='+', required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--max-depth', type=int, default=20)
    p.add_argument('--max-cells', type=int, default=8191)
    args = p.parse_args()
    run(args.roots, args.out, args.max_depth, args.max_cells)
