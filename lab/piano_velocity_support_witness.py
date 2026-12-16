"""Independent frozen-passage audit of speed-capped velocity-support rejection.

Does not import hand_continuity or use its inverse formula. Endpoint support is
found by bisection on integrated Lipschitz velocity envelopes. This is an audit
of a necessary relaxation, not a native geometry or performance admission test.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def endpoint_support(average, h, speed, acceleration):
    """Invert the integrated max/min endpoint envelope by 64 bisections."""
    def least_endpoint(value):
        left, right = -speed.copy(), speed.copy()
        for _ in range(64):
            w = (left+right)/2.
            ramp = np.minimum(h, np.maximum(0., (speed-w)/acceleration))
            # Integral min(V, w+A*t), evaluated as two elementary areas.
            maximum_mean = (w*ramp+acceleration*ramp*ramp/2.+speed*(h-ramp))/h
            below = maximum_mean < value
            left, right = np.where(below, w, left), np.where(below, right, w)
        return (left+right)/2.
    return least_endpoint(average), -least_endpoint(-average)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--measured', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Immutable output already exists')
    measured = json.loads(args.measured.read_text())
    paths = [args.measured, Path(__file__)]
    for key in ('baseline', 'expanded'):
        root = Path(measured[key]['frozen_directory'])
        paths.extend(root/n for n in ('PROTOCOL.json', 'candidates.json', 'matrices.npz'))
    before = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    output = dict(schema='piano-independent-velocity-support/v1', input_hashes=before,
        method='Bisection of integrated scalar velocity envelopes; no inverse-formula import',
        independent_of_continuity_module=True, sufficient_for_motion=False,
        continuous_geometry_certified=False, performance_accepted=False)
    for key in ('baseline', 'expanded'):
        reference = measured[key]
        root = Path(reference['frozen_directory'])
        protocol = json.loads((root/'PROTOCOL.json').read_text())
        rows = json.loads((root/'candidates.json').read_text())
        times = np.array([r['time'] for r in rows])
        if list(times) != protocol['times']:
            raise ValueError('Frozen candidate clock changed')
        poses = [np.array([s['q'] for s in row['states']]) for row in rows]
        spec = protocol['spec']
        speed = np.array([spec['wrist_speed']]*3+[spec['joint_speed']]*(poses[0].shape[1]-3))
        acceleration = np.array([spec['wrist_acceleration']]*3+
                                [spec['joint_acceleration']]*(poses[0].shape[1]-3))
        records = [r for r in protocol['source_records'] if r['source_id'] in protocol['selected_source_ids']]
        with np.load(root/'matrices.npz', allow_pickle=False) as saved:
            ids = [np.flatnonzero(np.isfinite(saved[f'unary_{i:03d}'])) for i in range(len(rows))]
        allowed, velocities = [], []
        for i in range(len(rows)-1):
            h = times[i+1]-times[i]
            v = (poses[i+1][ids[i+1]][None, :, :]-poses[i][ids[i]][:, None, :])/h
            mask = (np.max(abs(v)/speed, axis=2) <= 1.)
            mask &= np.linalg.norm(v[:, :, :3], axis=2) <= spec['wrist_speed']
            held = [r['source_id'] for r in records if r['start'] <= times[i] and r['end'] > times[i+1]]
            for a, sa in enumerate(ids[i]):
                aa = dict(rows[i]['states'][int(sa)]['assignments'])
                for b, sb in enumerate(ids[i+1]):
                    bb = dict(rows[i+1]['states'][int(sb)]['assignments'])
                    if any(aa[s] != bb[s] for s in held):
                        mask[a, b] = False
            allowed.append(mask)
            velocities.append(v)
        centres = []
        for centre in reference['centres']:
            i = centre['centre_layer']
            old_count = new_count = 0
            witnesses = []
            h0, h1 = times[i]-times[i-1], times[i+1]-times[i]
            for a, b in zip(*np.nonzero(allowed[i-1])):
                for c in np.flatnonzero(allowed[i][b]):
                    vin, vout = velocities[i-1][a, b], velocities[i][b, c]
                    lower = abs(vout-vin)/((h0+h1)/2.)
                    ratio = max(float(np.max(lower/acceleration)),
                                float(np.linalg.norm(vout[:3]-vin[:3])/((h0+h1)/2.)/spec['wrist_acceleration']))
                    if ratio > 1.:
                        continue
                    old_count += 1
                    lin, hin = endpoint_support(vin, h0, speed, acceleration)
                    lout, hout = endpoint_support(vout, h1, speed, acceleration)
                    gaps = np.maximum(lin, lout)-np.minimum(hin, hout)
                    j = int(np.argmax(gaps/speed))
                    normalized = float(gaps[j]/speed[j])
                    if abs(normalized) < 1.e-10:
                        raise ValueError('Numerically borderline classification requires explicit treatment')
                    if normalized <= 0.:
                        new_count += 1
                    else:
                        # One strongest new impossibility witness per centre;
                        # all masks and ownership checks precede this record.
                        witnesses.append(dict(left_state=int(ids[i-1][a]), middle_state=int(ids[i][b]),
                            right_state=int(ids[i+1][c]), coordinate=j,
                            state_names=[rows[k]['states'][int(s)]['name'] for k, s in
                                ((i-1, ids[i-1][a]), (i, ids[i][b]), (i+1, ids[i+1][c]))],
                            average_acceleration_ratio=ratio, incoming_mean=float(vin[j]),
                            outgoing_mean=float(vout[j]), incoming_interval=[float(lin[j]), float(hin[j])],
                            outgoing_interval=[float(lout[j]), float(hout[j])],
                            signed_gap=float(gaps[j]), gap_ratio=normalized,
                            speed_limit=float(speed[j]), acceleration_limit=float(acceleration[j]),
                            interval_seconds=[float(h0), float(h1)]))
            if (old_count != centre['average_acceleration_possible_triples']
                    or new_count != centre['velocity_supported_triples']):
                raise ValueError(f'Independent count mismatch at {key} centre {i}')
            centres.append(dict(centre_layer=i, time=float(times[i]),
                average_acceleration_possible_triples=old_count, velocity_supported_triples=new_count,
                additional_rejections=old_count-new_count,
                strongest_rejection=max(witnesses, key=lambda w: w['gap_ratio']) if witnesses else None))
        output[key] = dict(centres=centres, all_counts_match=True,
            additional_rejections=sum(c['additional_rejections'] for c in centres))
    if {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths} != before:
        raise ValueError('Frozen audit inputs changed')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x') as stream:
        stream.write(json.dumps(output, indent=2, allow_nan=False)+'\n')
    print(json.dumps({key: output[key]['additional_rejections'] for key in ('baseline', 'expanded')}))
    print('All frozen-passage counts independently reproduced; performance_accepted=False')


if __name__ == '__main__':
    main()
