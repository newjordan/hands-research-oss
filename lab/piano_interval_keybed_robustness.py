"""Additional mechanical-bed robustness measurements, not performance acceptance.

Fixed downward wrist translation is affine in every native bed margin: floor
uses x/y only, section low shifts by dz. An interval z shift [-delta,0] thus
certifies a one-sided positional uncertainty for the entire unchanged curve.
It does NOT certify joints, contacts, motion derivatives or other collisions.
"""
import json
from pathlib import Path
import time

import numpy as np
from scipy.optimize import minimize_scalar

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.interval_keybed import KeybedIntervals
from lab.piano_context_preparation_audit import value
from lab.piano_interval_contact_trial import coefficients, digest
from lab.piano_interval_keybed_trial import native_margins


def run():
    out = Path('artifacts/realism/piano_interval_keybed_20261015_robustness')
    out.mkdir(exist_ok=False)
    root = Path('artifacts/realism/piano_clearance_preparation_20261015_all_digits')
    sources = [root/'PATCH.json', root/'PROTOCOL.json', Path(__file__),
               Path('blockout/rig/interval_keybed.py'), Path('lab/piano_interval_keybed_trial.py'),
               Path('blockout/rig/interval_contact.py'), Path('blockout/piano.py')]
    hashes = {str(p): digest(p) for p in sources}
    proto, patch = (json.loads((root/n).read_text()) for n in ('PROTOCOL.json', 'PATCH.json'))
    rig = HandRig(proto['side'])
    frame = piano.hand_frame_from_plan(1 if proto['side'] == 'R' else -1, 0., 0., 0.)
    rotation, _ = rig.root_from_hand_frame(frame, np.zeros(3))
    ci = KeybedIntervals(rig, rotation, {k['pitch']: k for k in piano.keyboard()}, piano)
    q, v, a, ts = [np.asarray(patch[k], float) for k in ('coordinates', 'velocities', 'accelerations', 'times')]
    tolerance = proto['spec']['environment_tolerance']
    begin, robust, thin = time.perf_counter(), [], []
    delta = .5e-6
    for i, h in enumerate(np.diff(ts)):
        for finger in range(5):
            c = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            # Deliberately add interval uncertainty to every z control. Independent
            # control uncertainty is an overapproximation of a common translation.
            c[2] = [z+ci.iv.mpf([-delta, 0.]) for z in c[2]]
            result = ci.classify(c, finger, tolerance, max_depth=24, max_cells=32767)
            result.update(segment=i, finger=finger, wrist_z_perturbation=[-delta, 0.])
            robust.append(result)
            print('z uncertainty', i, finger, result['status'], result['evaluated_cells'], flush=True)
        if i in (1, 2):
            finger = i
            power = coefficients(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            def objective(u):
                return float(min(native_margins(rig, rotation, value(power, u), tolerance, finger)[0]))
            # A local numerical extremum only: interval robustness above makes
            # the distinct all-time lower-bound claim. No numerical global proof.
            fit = minimize_scalar(objective, bounds=(.4, .8) if i == 1 else (.06, .2),
                                  method='bounded', options={'xatol': 1e-13})
            u = float(fit.x)
            coord = value(power, u)
            controls = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            n, m = u.as_integer_ratio()
            # Evaluate the exact interval Bernstein curve at the binary64 u.
            local_u = ci.s(n)/ci.s(m)
            point = []
            for row in controls:
                while len(row) > 1:
                    row = [(1-local_u)*x+local_u*y for x, y in zip(row, row[1:])]
                point.append(row[0])
            shifts = []
            for dz in (0., -.5e-6, -.6e-6, -1e-6):
                box = point.copy(); box[2] = box[2]+ci.s(dz)
                margins = ci.margins(box, finger, tolerance)
                j, margin = min(margins.items(), key=lambda kv: float(kv[1].b))
                shifted = coord.copy(); shifted[2] += dz
                native = native_margins(rig, rotation, shifted, tolerance, finger)[0]
                shifts.append(dict(wrist_z_shift=dz, section=j, interval_margin=[float(margin.a), float(margin.b)],
                    native_minimum_margin=float(min(native)), definite_interval_failure=bool(margin.b < 0),
                    native_failure=bool(min(native) < 0)))
            thin.append(dict(segment=i, finger=finger, fraction=u, time=float(ts[i]+u*h),
                local_numeric_fit_success=bool(fit.success), local_numeric_minimum=float(fit.fun), shifts=shifts))
    # A small computation budget cannot falsely turn an unbounded box into pass.
    shallow = []
    for i, finger in ((1, 1), (2, 2)):
        h = ts[i+1]-ts[i]
        c = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
        probe = ci.classify(c, finger, tolerance, max_depth=0, max_cells=1)
        assert probe['status'] == 'unresolved'
        shallow.append(dict(segment=i, finger=finger, **probe))
    invalid = []
    good = ci.bernstein(q[0], v[0], a[0], q[1], v[1], a[1], ts[1]-ts[0])
    for args, kwargs in [((good, 5, tolerance), {}), ((good, 1, float('nan')), {}),
                         ((good, 1, tolerance), {'max_depth': -1}),
                         ((good, 1, tolerance), {'max_cells': 0}),
                         ((good[:-1], 1, tolerance), {})]:
        try:
            ci.classify(*args, **kwargs)
        except ValueError as exc:
            invalid.append(str(exc))
        else:
            raise AssertionError('malformed request accepted')
    report = dict(schema='piano-keybed-robustness-research/v1', root=str(root),
        scope='native mechanical bed only; one-sided wrist-z uncertainty, no performance admission',
        robust_grades=robust, local_numeric_extrema=thin, shallow_budget_probes=shallow,
        invalid_request_rejections=invalid, input_hashes=hashes,
        input_hashes_unchanged=all(digest(p) == h for p, h in hashes.items()),
        production_motion_changed=False, performance_accepted=False, elapsed=time.perf_counter()-begin)
    assert report['input_hashes_unchanged']
    (out/'RESULT.json').write_text(json.dumps(report, indent=2)+'\n')
    print('RESULT saved', out/'RESULT.json', report['elapsed'], flush=True)


if __name__ == '__main__':
    run()
