"""An algebraic lower bound for any declared pinned-endpoint native repair.

The interval enclosure relaxes rate constraints, making it conservative: no
admissible path can obtain a peak third-difference smaller than this bound.
This does NOT bound human comfort or the derivative of an interpolating curve.
"""
import argparse
import json
import os
from pathlib import Path
import sys

os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.native_joint_path import difference_matrix
from blockout.rig.skin_contact import pose_vector
from lab.native_joint_path_trial import publish, sha


def certify(directory):
    protocol = json.loads((directory/'PROTOCOL.json').read_text())
    source_path = ROOT/protocol['source']
    if sha(source_path) != protocol['source_sha256']:
        raise ValueError('Frozen source changed')
    source = json.loads(source_path.read_text())
    candidate = json.loads((directory/'all_joint.anim.json').read_text())
    rigs = {s: HandRig(s) for s in ('L', 'R')}
    def angles(animation):
        return np.array([np.r_[*[pose_vector(rig, f['hands'][s])[6:]
                                 for s, rig in rigs.items()]] for f in animation['frames']])
    q, c = angles(source), angles(candidate)
    lower, upper = np.r_[*[r.lo for r in rigs.values()]], np.r_[*[r.hi for r in rigs.values()]]
    budget = np.deg2rad(protocol['deviation_degrees'])
    a, b = np.maximum(lower, q-budget), np.minimum(upper, q+budget)
    pins = np.zeros(len(q), bool)
    pins[:protocol['boundary_pin_frames']] = pins[-protocol['boundary_pin_frames']:] = True
    a[pins] = b[pins] = q[pins]
    if not np.array_equal(c[pins], q[pins]):
        raise AssertionError('Candidate changed endpoint coordinates')
    dt = float(source['frames'][1]['t']-source['frames'][0]['t'])
    witnesses = []
    for order in (2, 3):
        D = difference_matrix(len(q), order)
        # Each row has both positive and negative coefficients.
        positive, negative = np.maximum(D, 0), np.minimum(D, 0)
        interval_lower, interval_upper = positive@a+negative@b, positive@b+negative@a
        bounds = np.maximum(np.maximum(interval_lower, -interval_upper), 0)/dt**order
        row, channel = np.unravel_index(int(np.argmax(bounds)), bounds.shape)
        column = int(channel % 20)
        side = 'L' if channel < 20 else 'R'
        rig = rigs[side]
        nonzero = np.flatnonzero(D[row])
        dofs = [d for chain in rig.chains for d in chain.dofs]
        witness = dict(order=order, side=side, coordinate_index=column,
            label=f'{side}/{dofs[column][0]}/{dofs[column][1]}',
            native_frame_range=[int(nonzero[0]), int(nonzero[-1])],
            lower_bound_native_derivative=float(bounds[row, channel]),
            source_native_derivative=float((D@q)[row, channel]/dt**order),
            candidate_native_derivative=float((D@c)[row, channel]/dt**order),
            interval_rad_frame_units=[float(interval_lower[row, channel]), float(interval_upper[row, channel])],
            coefficients=D[row, nonzero].tolist(), pinned_frames=nonzero[pins[nonzero]].tolist(),
            source_coordinates_rad=q[nonzero, channel].tolist(),
            allowed_lower_rad=a[nonzero, channel].tolist(), allowed_upper_rad=b[nonzero, channel].tolist(),
            candidate_attains_bound=bool(abs(abs((D@c)[row, channel]/dt**order)-bounds[row, channel]) < 1e-5),
            units='rad/s2' if order == 2 else 'rad/s3')
        witnesses.append(witness)
    certificate = dict(schema='native-angle-pinned-endpoint-certificate/v1', status='reported',
        source_sha256=sha(source_path), candidate_sha256=sha(directory/'all_joint.anim.json'),
        protocol_sha256=sha(directory/'PROTOCOL.json'), code_sha256=sha(Path(__file__)),
        derivative_scope='Native uniform-clock finite differences, not continuous curve or comfort',
        method='Interval min/max of each Dn row over source plus/minus6deg and anatomy, exact first/last3 pins; relaxation ignores speed constraints.',
        witnesses=witnesses, performance_accepted=False, rig_promoted=False)
    # v1 empty artifact from a serialization failure is retained, not overwritten.
    publish(directory/'ENDPOINT_CERTIFICATE_v2.json', certificate)
    print(json.dumps(certificate, indent=2), flush=True)
    return certificate


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    certify(args.directory.resolve())
