"""Independent fixed-passage witness; does not import hand_continuity.

Checks the sole speed-possible 4->5 pair, all its predecessor/successor poses,
and the shared scalar velocity interval for the limiting joint. No geometry
admission, limit scaling or source retiming. Outputs must not already exist.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np


def scalar_interval(average, duration, speed, acceleration):
    """Exact possible endpoint velocities; opposite velocity is unconstrained.

    For final velocity w, largest average is the integral of
    min(speed, w+acceleration*(duration-t)), divided by duration.
    Invert that envelope for the lower endpoint; reflect for the upper.
    Initial and final endpoint intervals are identical by time reversal of the
    velocity function. This ignores position limits and other coordinates.
    """
    ah = acceleration*duration
    def lower(value):
        raw = (value-ah/2 if value <= speed-ah/2 else
               speed-math.sqrt(max(0., 2*ah*(speed-value))))
        return max(-speed, raw)
    return [lower(average), -lower(-average)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frozen', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Witness output already exists')
    root = args.frozen
    paths = [root/n for n in ('PROTOCOL.json', 'candidates.json', 'matrices.npz')]
    paths.append(Path(__file__))
    before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    protocol = json.loads(paths[0].read_text())
    rows = json.loads(paths[1].read_text())
    with np.load(paths[2], allow_pickle=False) as matrices:
        ids = [np.flatnonzero(np.isfinite(matrices[f'unary_{i:03d}'])) for i in range(len(rows))]
    times = np.array([row['time'] for row in rows])
    poses = [np.array([state['q'] for state in row['states']]) for row in rows]
    records = [r for r in protocol['source_records'] if r['source_id'] in protocol['selected_source_ids']]
    spec = protocol['spec']
    limits = np.array([spec['wrist_speed']]*3+[spec['joint_speed']]*(poses[0].shape[1]-3))
    def pair(i, a, b):
        held = [r['source_id'] for r in records if r['start'] <= times[i] and r['end'] > times[i+1]]
        aa, bb = (dict(rows[j]['states'][int(k)]['assignments']) for j, k in ((i, a), (i+1, b)))
        if any(aa[s] != bb[s] for s in held):
            return None
        velocity = (poses[i+1][b]-poses[i][a])/(times[i+1]-times[i])
        ratio = abs(velocity)/limits
        return max(float(max(ratio)), float(np.linalg.norm(velocity[:3])/spec['wrist_speed'])), int(np.argmax(ratio))
    pairs = [(int(a), int(b)) for a in ids[4] for b in ids[5]
             if pair(4, a, b) is not None and pair(4, a, b)[0] <= 1.]
    if pairs != [(80, 16)]:
        raise ValueError(f'Fixed passage witness changed: {pairs}')
    a, b = pairs[0]
    predecessors = [int(z) for z in ids[3] if pair(3, z, a) is not None and pair(3, z, a)[0] <= 1.]
    successors = [int(z) for z in ids[6] if pair(5, b, z) is not None and pair(5, b, z)[0] <= 1.]
    if predecessors != [81] or successors:
        raise ValueError('Fixed passage predecessor/successor witness changed')
    best_next = min((pair(5, b, z)[0], int(z), pair(5, b, z)[1])
                    for z in ids[6] if pair(5, b, z) is not None)
    x, y, z = poses[3][81], poses[4][a], poses[5][b]
    h0, h1 = times[4]-times[3], times[5]-times[4]
    vin, vout = (y-x)/h0, (z-y)/h1
    coordinate = int(np.argmax(abs(vout-vin)))
    acceleration, speed = spec['joint_acceleration'], spec['joint_speed']
    incoming = scalar_interval(float(vin[coordinate]), h0, speed, acceleration)
    outgoing = scalar_interval(float(vout[coordinate]), h1, speed, acceleration)
    lower_bound = float(abs(vout[coordinate]-vin[coordinate])/((h0+h1)/2))
    if coordinate != 12 or lower_bound <= acceleration or incoming[1] >= outgoing[0]:
        raise ValueError('Fixed passage acceleration obstruction did not reproduce')
    output = dict(schema='piano-independent-velocity-witness/v1', input_hashes=before,
        source_sha256=protocol['source_sha256'], independent_of_continuity_module=True,
        finite_saved_unary_masks_used=True, held_ownership_retained=True,
        sole_speed_pair=pairs[0], speed_predecessors_at_layer3=predecessors,
        speed_successors_at_layer6=successors,
        best_held_compatible_successor=dict(state=best_next[1], minimum_speed_ratio=best_next[0],
                                             coordinate=best_next[2]),
        limiting_coordinate=coordinate, interval_seconds=[float(h0), float(h1)],
        incoming_average_velocity=float(vin[coordinate]), outgoing_average_velocity=float(vout[coordinate]),
        speed_limit=speed, acceleration_limit=acceleration, acceleration_lower_bound=lower_bound,
        incoming_speed_capped_exact_scalar_interval=incoming,
        outgoing_speed_capped_exact_scalar_interval=outgoing,
        speed_capped_interval_gap=float(outgoing[0]-incoming[1]),
        sufficient_for_multicoordinate_motion=False, geometry_checked=False, performance_accepted=False)
    if {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths} != before:
        raise ValueError('Frozen inputs changed during independent audit')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x') as out:
        out.write(json.dumps(output, indent=2, allow_nan=False)+'\n')
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
