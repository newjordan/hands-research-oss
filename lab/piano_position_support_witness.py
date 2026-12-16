"""Independent frozen replay of unavoidable joint-position excursions.

No import of hand_continuity or its position-envelope inverse. Reuses the prior
independent integrated velocity-envelope bisection, and inverts direct braking
excursions by bisection. This verifies necessary-condition counts, NOT motion.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from lab.piano_velocity_support_witness import endpoint_support


def position_cap(room, horizon, acceleration, speed):
    """Largest speed within the speed box whose forced excursion fits the room."""
    left, right = np.zeros_like(room), np.broadcast_to(speed, room.shape).copy()
    for _ in range(64):
        w = (left+right)/2.
        t = np.minimum(horizon, w/acceleration)
        excursion = w*t-acceleration*t*t/2.
        inside = excursion <= room
        left, right = np.where(inside, w, left), np.where(inside, right, w)
    return (left+right)/2.


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--measured', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        p.error('Immutable output already exists')
    measured = json.loads(args.measured.read_text())
    limits = measured['limits']
    low, high, speed, acceleration = (np.array(limits[k]) for k in
                                     ('lower', 'upper', 'speed', 'acceleration'))
    coordinates = np.arange(3, len(low))  # Native wrist box is not anatomy.
    if not all(measured[key]['position_bounded_coordinates'] == list(coordinates)
               for key in ('baseline', 'expanded')):
        raise ValueError('Expected anatomical joint coordinates only')
    roots = {key: Path(measured[key]['frozen_directory']) for key in ('baseline', 'expanded')}
    paths = [args.measured, Path(__file__), Path('lab/piano_velocity_support_witness.py')]
    paths += [root/name for root in roots.values() for name in
              ('PROTOCOL.json', 'candidates.json', 'matrices.npz')]
    before = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
    output = dict(schema='piano-independent-position-support/v1', input_hashes=before,
        independent_of_continuity_module=True,
        method='64-step bisection of integrated velocity envelopes and direct braking excursions',
        scope='anatomical joint limits; wrist candidate-search box excluded',
        tolerance_in_speed_units=64.*np.finfo(float).eps,
        sufficient_for_motion=False, native_geometry_rerun=False, performance_accepted=False)
    tolerance = output['tolerance_in_speed_units']
    for key, root in roots.items():
        protocol = json.loads((root/'PROTOCOL.json').read_text())
        rows = json.loads((root/'candidates.json').read_text())
        times = np.array([r['time'] for r in rows])
        if list(times) != protocol['times']:
            raise ValueError('Frozen clocks changed')
        with np.load(root/'matrices.npz', allow_pickle=False) as saved:
            ids = [np.flatnonzero(np.isfinite(saved[f'unary_{i:03d}'])) for i in range(len(rows))]
        poses = [np.array([row['states'][int(j)]['q'] for j in ii]).reshape(-1, len(low))
                 for row, ii in zip(rows, ids)]
        owners = [[dict(row['states'][int(j)]['assignments']) for j in ii] for row, ii in zip(rows, ids)]
        records = [r for r in protocol['source_records'] if r['source_id'] in protocol['selected_source_ids']]
        edges, secants, projections = [], [], []
        for i, h in enumerate(np.diff(times)):
            s = (poses[i+1][None, :, :]-poses[i][:, None, :])/h
            e = np.all(abs(s) <= speed, axis=2)
            e &= np.linalg.norm(s[:, :, :3], axis=2) <= limits['root_speed']
            held = [r['source_id'] for r in records if r['start'] <= times[i] and r['end'] > times[i+1]]
            for a, b in zip(*np.nonzero(e)):
                if any(owners[i][a][sid] != owners[i+1][b][sid] for sid in held):
                    e[a, b] = False
            lin = np.zeros_like(s)
            hin = np.zeros_like(s)
            if e.any():
                lin[e], hin[e] = endpoint_support(s[e], h, speed, acceleration)
            projections.append((lin, hin))
            edges.append(e)
            secants.append(s)
        centres = []
        for ref in measured[key]['centres']:
            i = ref['centre_layer']
            h0, h1 = times[i]-times[i-1], times[i+1]-times[i]
            q = poses[i][:, coordinates]
            below, above = q-low[coordinates], high[coordinates]-q
            a_joint, v_joint = acceleration[coordinates], speed[coordinates]
            plow = -np.minimum(position_cap(above, h0, a_joint, v_joint),
                               position_cap(below, h1, a_joint, v_joint))
            phigh = np.minimum(position_cap(below, h0, a_joint, v_joint),
                               position_cap(above, h1, a_joint, v_joint))
            old_count = new_count = 0
            ambiguous_retained = 0
            witnesses = []
            for a, b in zip(*np.nonzero(edges[i-1])):
                for c in np.flatnonzero(edges[i][b]):
                    jump = secants[i][b, c]-secants[i-1][a, b]
                    ratio = max(np.max(abs(jump)/acceleration/((h0+h1)/2.)),
                                np.linalg.norm(jump[:3])/limits['root_acceleration']/((h0+h1)/2.))
                    if ratio > 1.:
                        continue
                    shared_low = np.maximum(projections[i-1][0][a, b], projections[i][0][b, c])
                    shared_high = np.minimum(projections[i-1][1][a, b], projections[i][1][b, c])
                    if np.max((shared_low-shared_high)/speed) > tolerance:
                        continue
                    old_count += 1
                    gaps = (np.maximum(shared_low[coordinates], plow[b])-
                            np.minimum(shared_high[coordinates], phigh[b]))/v_joint
                    j = int(np.argmax(gaps))
                    gap = float(gaps[j])
                    if gap <= tolerance:
                        new_count += 1
                        ambiguous_retained += int(abs(gap) < 1.e-10)
                        continue
                    if gap < 1.e-10:
                        raise ValueError('Near-boundary rejection requires separate numerical review')
                    k = int(coordinates[j])
                    # Any shared velocity has at least this outward magnitude.
                    positive = shared_low[k] > phigh[b, j]
                    w = float(shared_low[k] if positive else -shared_high[k])
                    rooms = (float(below[b, j]), float(above[b, j])) if positive else (
                             float(above[b, j]), float(below[b, j]))
                    excursions = []
                    for h, room in zip((h0, h1), rooms):
                        t = min(float(h), w/float(acceleration[k]))
                        excursions.append(w*t-float(acceleration[k])*t*t/2.-room)
                    witnesses.append(dict(left_state=int(ids[i-1][a]), middle_state=int(ids[i][b]),
                        right_state=int(ids[i+1][c]), coordinate=k, gap_ratio=gap,
                        shared_velocity_interval=[float(shared_low[k]), float(shared_high[k])],
                        position_velocity_interval=[float(plow[b, j]), float(phigh[b, j])],
                        middle_position=float(poses[i][b, k]), lower_limit=float(low[k]),
                        upper_limit=float(high[k]), acceleration_limit=float(acceleration[k]),
                        interval_seconds=[float(h0), float(h1)],
                        unavoidable_limit_excess_lower_bound=max(excursions),
                        forced_side='incoming' if excursions[0] >= excursions[1] else 'outgoing'))
            if (old_count != ref['velocity_supported_triples']
                    or new_count != ref['position_supported_triples']):
                raise ValueError(f'Count mismatch at {key} centre {i}: {old_count}, {new_count}')
            centres.append(dict(centre_layer=i, time=float(times[i]), velocity_supported_triples=old_count,
                position_supported_triples=new_count, additional_rejections=old_count-new_count,
                near_boundary_retained=ambiguous_retained,
                strongest_rejection=max(witnesses, key=lambda w: w['gap_ratio']) if witnesses else None))
        output[key] = dict(centres=centres, all_counts_match=True,
                          additional_rejections=sum(c['additional_rejections'] for c in centres))
    if {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths} != before:
        raise ValueError('Audit inputs changed during replay')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x') as stream:
        stream.write(json.dumps(output, indent=2, allow_nan=False)+'\n')
    print(json.dumps({key: output[key]['additional_rejections'] for key in roots}))
    print('All position-support counts independently reproduced; performance_accepted=False')


if __name__ == '__main__':
    main()
