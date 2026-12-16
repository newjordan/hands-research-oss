"""Independent saved-artifact endpoint and connected necessary-condition audit.

No candidate IK and no imports of hand_pair_preparation or hand_continuity.
Velocity projections are inverted by bisection of integrated speed envelopes;
position support is inverted from the maximal-braking excursion, also by bisection.
These are necessary relaxations, never continuous trajectory certification.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.hand_potential import Budget, Duty, Layer, Limits, State
from blockout.rig.piano_potential import NativeMatrix, NativeSpec
from blockout.rig_qa import key_surface, pad_on_key


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def endpoint_projection(mean, dt, speed, acceleration):
    """Invert integral min(V,w+A*t)/dt numerically, not the production inverse."""
    def lower(target):
        low = np.broadcast_to(-speed, target.shape).copy()
        high = np.broadcast_to(speed, target.shape).copy()
        for _ in range(56):
            mid = (low+high)/2
            rise = np.minimum(dt, (speed-mid)/acceleration)
            largest = (mid*rise+.5*acceleration*rise**2+speed*(dt-rise))/dt
            high = np.where(largest >= target, mid, high)
            low = np.where(largest < target, mid, low)
        return (low+high)/2
    return lower(mean), -lower(-mean)


def position_projection(q, low, high, hin, hout, speed, acceleration):
    def cap(room, duration):
        left, right = np.zeros_like(room), np.broadcast_to(speed, room.shape).copy()
        for _ in range(56):
            w = (left+right)/2
            t = np.minimum(duration, w/acceleration)
            excursion = w*t-.5*acceleration*t*t
            left = np.where(excursion <= room, w, left)
            right = np.where(excursion > room, w, right)
        return (left+right)/2
    return (-np.minimum(cap(high-q, hin), cap(q-low, hout)),
            np.minimum(cap(q-low, hin), cap(high-q, hout)))


def independent_continuity(rows, unary, duties, limits):
    speed, acc = np.asarray(limits.speed), np.asarray(limits.acceleration)
    times = np.array([r['time'] for r in rows])
    ids = [np.flatnonzero(np.isfinite(a)) for a in unary]
    qs = [np.array([r['states'][j]['q'] for j in idx]).reshape((-1, len(speed))) for r, idx in zip(rows, ids)]
    edges, secants, projections = [], [], []
    for i, dt in enumerate(np.diff(times)):
        mean = (qs[i+1][None, :, :]-qs[i][:, None, :])/dt
        mask = np.all(abs(mean) <= speed, axis=2)
        mask &= np.linalg.norm(mean[:, :, :3], axis=2) <= limits.root_speed
        held = [d.source_id for d in duties if d.start <= times[i] and times[i+1] < d.end]
        maps = [[dict(rows[k]['states'][j]['assignments']) for j in ids[k]] for k in (i, i+1)]
        for a, b in zip(*np.nonzero(mask)):
            if any(maps[0][a].get(sid) != maps[1][b].get(sid) for sid in held):
                mask[a, b] = False
        lo, hi = np.full_like(mean, np.nan), np.full_like(mean, np.nan)
        if mask.any():
            lo[mask], hi[mask] = endpoint_projection(np.clip(mean[mask], -speed, speed), dt, speed, acc)
        edges.append(mask)
        secants.append(mean)
        projections.append((lo, hi))
    reachable = edges[0].copy()
    first_dead = 0 if not len(ids[0]) else 1 if not reachable.any() else None
    centres = []
    for i in range(1, len(rows)-1):
        pl, ph = position_projection(qs[i][:, 3:], np.asarray(limits.lower)[3:], np.asarray(limits.upper)[3:],
                                    times[i]-times[i-1], times[i+1]-times[i], speed[3:], acc[3:])
        counts = dict(centre_layer=i, speed_possible_triples=0, average_acceleration_possible_triples=0,
                      velocity_supported_triples=0, position_supported_triples=0)
        next_reachable = np.zeros_like(edges[i])
        span = (times[i+1]-times[i-1])/2
        for b in range(len(ids[i])):
            right = np.flatnonzero(edges[i][b])
            if not len(right):
                continue
            for a in np.flatnonzero(edges[i-1][:, b]):
                counts['speed_possible_triples'] += len(right)
                jump = secants[i][b, right]-secants[i-1][a, b]
                keep = np.max(abs(jump)/acc, axis=1) <= span*(1+64*np.finfo(float).eps)
                keep &= np.linalg.norm(jump[:, :3], axis=1) <= limits.root_acceleration*span*(1+64*np.finfo(float).eps)
                counts['average_acceleration_possible_triples'] += int(keep.sum())
                low = np.maximum(projections[i-1][0][a, b], projections[i][0][b, right])
                high = np.minimum(projections[i-1][1][a, b], projections[i][1][b, right])
                keep &= np.max((low-high)/speed, axis=1) <= 64*np.finfo(float).eps
                counts['velocity_supported_triples'] += int(keep.sum())
                low[:, 3:] = np.maximum(low[:, 3:], pl[b])
                high[:, 3:] = np.minimum(high[:, 3:], ph[b])
                keep &= np.max((low[:, 3:]-high[:, 3:])/speed[3:], axis=1) <= 64*np.finfo(float).eps
                counts['position_supported_triples'] += int(keep.sum())
                if reachable[a, b]:
                    next_reachable[b, right[keep]] = True
        if first_dead is None and not next_reachable.any():
            first_dead = i+1
        reachable = next_reachable
        counts['connected_reachable_pairs'] = int(reachable.sum())
        centres.append(counts)
    return dict(first_disconnected_layer=first_dead, boundaries=[int(e.sum()) for e in edges], centres=centres)



def boundary_grades(rows, unary, limits, prior_counts, left=4):
    """Transparent lower-bound grades; not calibrated aesthetic scores."""
    speed = np.asarray(limits.speed)
    dt = rows[left+1]['time']-rows[left]['time']
    ids = [np.flatnonzero(np.isfinite(unary[j])) for j in (left, left+1)]
    records = []
    for label in ('any', 'new-new', 'any-new'):
        best, count = None, 0
        for a in ids[0]:
            for b in ids[1]:
                if label == 'new-new' and (a < prior_counts[left] or b < prior_counts[left+1]):
                    continue
                if label == 'any-new' and b < prior_counts[left+1]:
                    continue
                q = np.asarray(rows[left]['states'][a]['q'])
                r = np.asarray(rows[left+1]['states'][b]['q'])
                means = (r-q)/dt
                coordinate = int(np.argmax(abs(means)/speed))
                ratio = max(float(np.max(abs(means)/speed)), float(np.linalg.norm(means[:3])/limits.root_speed))
                count += int(ratio <= 1.)
                if best is None or ratio < best['speed_ratio']:
                    best = dict(left_state=int(a), right_state=int(b), coordinate=coordinate, speed_ratio=ratio,
                                minimum_duration_seconds=ratio*dt, required_speed=float(abs(means[coordinate])),
                                allowed_speed=float(speed[coordinate]),
                                left_name=rows[left]['states'][a]['name'], right_name=rows[left+1]['states'][b]['name'])
        records.append(dict(family=label, speed_possible_pairs=count, best=best))
    return dict(boundary=[left, left+1], duration_seconds=dt, grades=records,
                sufficient_for_motion=False, aesthetics_calibrated=False)


def audit(root):
    root = Path(root)
    proto = json.loads((root/'PROTOCOL.json').read_text())
    if os.environ.get('HAND_SCALE') != proto['hand_scale']:
        raise ValueError('HAND_SCALE must match')
    if {p: digest(p) for p in proto['input_hashes']} != proto['input_hashes']:
        raise ValueError('Inputs changed')
    result = json.loads((root/'RESULT.json').read_text())
    rows = json.loads((root/'candidates.json').read_text())
    pairs = json.loads((root/'pairs.json').read_text())
    roles = json.loads((root/'roles.json').read_text())
    frozen = Path(proto['frozen'])
    old_rows = json.loads((frozen/'candidates.json').read_text())
    paths = [root/n for n in ('PROTOCOL.json', 'RESULT.json', 'candidates.json', 'pairs.json', 'roles.json',
                              'CONTINUITY.json', 'matrices.npz')]+[Path(__file__)]
    hashes = {str(p): digest(p) for p in paths}
    graph = NativeMatrix.__new__(NativeMatrix)
    graph.piano, graph.spec, graph.side = piano, NativeSpec(**proto['spec']), proto['side']
    graph.rig = HandRig(graph.side)
    graph.keyboard = {k['pitch']: k for k in piano.keyboard()}
    graph.frame = piano.hand_frame_from_plan(1 if graph.side == 'R' else -1, 0., 0., 0.)
    graph.rotation, _ = graph.rig.root_from_hand_frame(graph.frame, np.zeros(3))
    graph.duties = tuple(Duty(r['source_id'], r['pitch'], r['start'], r['end'])
                         for r in proto['source_records'] if r['source_id'] in proto['selected_source_ids'])
    graph.by_id = {d.source_id: d for d in graph.duties}
    n = len(graph.rig.lo)
    graph.limits = Limits(tuple(np.r_[[-1., -.25, -.03], graph.rig.lo]),
        tuple(np.r_[[1.5, .10, .18], graph.rig.hi]), (graph.spec.wrist_speed,)*3+(graph.spec.joint_speed,)*n,
        (graph.spec.wrist_acceleration,)*3+(graph.spec.joint_acceleration,)*n,
        graph.spec.wrist_speed, graph.spec.wrist_acceleration)
    graph.roles = {k: tuple(map(tuple, v)) for k, v in roles.items()}
    graph.layers = tuple(Layer(r['time'], tuple(State(s['name'], tuple(s['q']), tuple(map(tuple, s['assignments'])),
                              s['comfort'], s['naturalness']) for s in r['states'])) for r in rows)
    graph.budget = Budget(**proto['budget'])
    static_counts, min_margin, checked = {}, float('inf'), 0
    with np.load(root/'matrices.npz', allow_pickle=False) as arrays, np.load(frozen/'matrices.npz', allow_pickle=False) as old:
        unary = [arrays[f'unary_{i:03d}'] for i in range(len(rows))]
        for i, (before, after) in enumerate(zip(old_rows, rows)):
            size = len(before['states'])
            assert after['time'] == before['time'] and after['states'][:size] == before['states']
            np.testing.assert_array_equal(old[f'unary_{i:03d}'], unary[i][:size])
            if i+1 < len(rows):
                size2 = len(old_rows[i+1]['states'])
                np.testing.assert_array_equal(old[f'transition_{i:03d}'], arrays[f'transition_{i:03d}'][:size, :size2])
        # Native forward geometry only; no rerun of proposal IK.
        for p in pairs['proposals']:
            i = p['layer']
            state = next(s for s in graph.layers[i].states if s.name == p['name'])
            index = next(k for k, s in enumerate(graph.layers[i].states) if s.name == p['name'])
            donor = graph.layers[p['donor_layer']].states[p['donor_state']]
            q, qd = np.asarray(state.q), np.asarray(donor.q)
            locked = list(range(3))
            for f in range(5):
                if f not in (p['old_digit'], p['new_digit']):
                    locked.extend(range(3+graph.rig.sl[f], 3+graph.rig.sl[f+1]))
            if p['phase'] != 'release':
                locked.extend(range(3+graph.rig.sl[p['old_digit']], 3+graph.rig.sl[p['old_digit']+1]))
            np.testing.assert_array_equal(q[locked], qd[locked])
            expected = {(sid, f) for sid, f in graph.roles[state.name]
                        if graph.by_id[sid].start <= rows[i]['time'] < graph.by_id[sid].end}
            assert set(state.assignments) == expected
            _, _, pads, _, _ = graph._geometry(q)
            if p['hover_height'] is not None:
                sid = p['new_source'] if p['phase'] == 'prepare' else p['old_source']
                finger = p['new_digit'] if p['phase'] == 'prepare' else p['old_digit']
                pad = pads[finger]
                margin = pad[2]-key_surface(graph.keyboard[graph.by_id[sid].pitch], pad[1], 0.)-p['hover_height']
                min_margin = min(min_margin, float(margin))
                assert margin >= -1e-12
            reasons = graph.geometry_reasons(rows[i]['time'], q, state.assignments, graph.roles[state.name])
            passed = not reasons and np.all(q >= graph.limits.lower) and np.all(q <= graph.limits.upper)
            assert bool(np.isfinite(unary[i][index])) == bool(passed)
            entry = static_counts.setdefault(i, dict(proposed=0, admitted=0, reasons={}))
            entry['proposed'] += 1
            entry['admitted'] += int(passed)
            for reason in reasons:
                entry['reasons'][reason] = entry['reasons'].get(reason, 0)+1
            checked += 1
        # New post-release variants must preserve the same next-contact digit.
        for p in pairs['proposals']:
            if p['phase'] != 'release':
                continue
            shared = next(x for x in pairs['proposals'] if x['request'] == p['request'] and x['phase'] == 'handoff')
            qa = next(s for s in rows[p['layer']]['states'] if s['name'] == p['name'])['q']
            qb = next(s for s in rows[shared['layer']]['states'] if s['name'] == shared['name'])['q']
            f = p['new_digit']
            np.testing.assert_array_equal(qa[3+graph.rig.sl[f]:3+graph.rig.sl[f+1]], qb[3+graph.rig.sl[f]:3+graph.rig.sl[f+1]])
        measured = independent_continuity(rows, unary, graph.duties, graph.limits)
        saved = json.loads((root/'CONTINUITY.json').read_text())
        assert measured['first_disconnected_layer'] == saved['first_disconnected_layer']
        assert measured['boundaries'] == [b['speed_possible_pairs'] for b in saved['boundaries']]
        for a, b in zip(measured['centres'], saved['centres']):
            for key in ('speed_possible_triples', 'average_acceleration_possible_triples',
                        'velocity_supported_triples', 'position_supported_triples'):
                assert a[key] == b[key], (a['centre_layer'], key, a[key], b[key])
    assert {p: digest(p) for p in hashes} == hashes
    grades = boundary_grades(rows, unary, graph.limits, result['prior_counts'])
    return dict(schema='piano-paired-preparation-independent/v1', boundary_grades=grades, proposals_checked=checked,
                all_original_candidates_and_costs_unchanged=True, all_locks_and_hover_floors_checked=True,
                static_counts=static_counts, minimum_hover_margin=min_margin if checked else None,
                independent_continuity=measured, input_hashes=hashes, input_hashes_unchanged=True,
                performance_accepted=False, continuous_geometry_certified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    data = audit(args.directory)
    (args.directory/'INDEPENDENT.json').write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')
    print(json.dumps(data, indent=2, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
