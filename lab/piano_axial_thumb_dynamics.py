"""Exact native-joint polynomial audit for the experimental thumb ramp.

Checks the polynomial against saved native samples before taking extrema.
Root dynamics and source joins are explicitly not certified by joint extrema.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from numpy.polynomial import Polynomial

from blockout.rig.skin_contact import pose_vector
from lab.piano_axial_thumb_curve import ThumbCurve
from lab.piano_axial_level_curve import sha
from lab.piano_preparation_curve import PHASE, extrema


def joint_polynomials(curve):
    joint, _ = curve.base.polynomials(curve.controls)
    for j in range(4):
        joint[j] += PHASE*curve.thumb_delta[j]
        joint[8+j] = Polynomial([curve.q0[j]])+PHASE*(curve.q1[j]-curve.q0[j])
        joint[12+j] += PHASE*curve.ring_delta[j]
        first, second = np.deg2rad([curve.little_first_deg[j], curve.little_second_deg[j]])
        joint[16+j] = Polynomial([first])+PHASE*(second-first)
    return joint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('trial', 'first', 'second', 'endpoint', 'thumb', 'samples'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError('Fresh result path required')
    files = [args.trial/'curve.json', args.trial/'solver.py', args.first, args.second,
             args.endpoint/'RESULT.json', args.endpoint/'candidate.anim.json', args.thumb,
             args.samples, Path(__file__), Path(__file__).with_name('piano_axial_thumb_curve.py'),
             Path(__file__).with_name('piano_axial_level_curve.py'),
             Path(__file__).with_name('piano_axial_little_curve.py'),
             Path(__file__).with_name('piano_preparation_curve.py')]
    inputs = {str(p.resolve()): sha(p) for p in files}
    curve = ThumbCurve(args.trial, args.first, args.second, args.endpoint, thumb=args.thumb)
    animation = json.loads(args.samples.read_bytes())
    polys = joint_polynomials(curve)
    if len(polys) != len(curve.rig.lo):
        raise ValueError('Polynomial/native DOF dimension differs')
    first_time = curve.frame(0.)['t']
    errors = []
    for frame in animation['frames']:
        u = (frame['t']-first_time)/curve.duration
        if not -1e-10 <= u <= 1+1e-10:
            raise ValueError('Sample lies outside the native curve')
        q = pose_vector(curve.rig, frame['hands']['R'])[6:]
        errors.append(float(np.max(np.abs(q-np.array([p(u) for p in polys])))))
    if not errors or max(errors) > 1e-11:
        raise ValueError('Joint polynomial does not match the saved native samples')
    values = {}
    per_digit = {}
    for order, name in ((1, 'speed_rad_s'), (2, 'acceleration_rad_s2'), (3, 'jerk_rad_s3')):
        peak = [max(abs(v) for v in extrema(p.deriv(order)))/curve.duration**order for p in polys]
        values[name] = float(max(peak))
        per_digit[name] = [float(max(peak[4*i:4*i+4])) for i in range(5)]
    bounds = np.array([extrema(p) for p in polys])
    excess = float(max(0., np.max(curve.rig.lo-bounds[:, 0]), np.max(bounds[:, 1]-curve.rig.hi)))
    if inputs != {str(p.resolve()): sha(p) for p in files}:
        raise ValueError('Input changed during dynamics audit')
    report = dict(status='reported', inputs=inputs, analytic=values, per_digit=per_digit,
        maximum_sample_polynomial_error_rad=max(errors), joint_extrema_rad=bounds.tolist(),
        maximum_bound_excess_rad=excess, velocity_below_existing_12_rad_s=values['speed_rad_s'] < 12.,
        root_dynamics_validated=False, source_joins_validated=False,
        continuous_clearance_proven=False, naturalness_accepted=False, promoted=False,
        scope='Exact polynomial joint extrema conditional on the recorded continuous formula; no acceleration/jerk comfort admission')
    with args.out.open('x') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print('THUMB_DYNAMICS_REPORTED', values, 'bound_excess', excess,
          'sample_error', max(errors), flush=True)


if __name__ == '__main__':
    main()
