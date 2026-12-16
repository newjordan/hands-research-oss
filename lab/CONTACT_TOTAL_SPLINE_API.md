# Experimental total-angle contact spline

`blockout.rig.contact_spline` is an **opt-in experimental evaluator**, not a production pose filter. It optimizes actual native joint angles instead of appending a shared pulse to an interpolated source trajectory.

## Contract

`fit_contact_spline(times, values, lower, upper, *, deviation_rad, slacks=None, collocation_times=None, iterations=120, speed_weight=1., acceleration_weight=.1, jerk_weight=.01, initial_path=None, progress=None)` returns `(ContactJointSpline, report)` or raises `ValueError`.

- Input: at least four strictly increasing physical times and finite NxD joint angles in radians. No retiming is performed.
- Endpoint positions are exact. Interior native positions may move within the caller's positive trust budget.
- All cubic B-spline coefficients obey the anatomical bounds, providing a conservative continuous angle-bound guarantee.
- Integrated squared velocity, acceleration and jerk use four-node Gaussian quadrature per knot interval. They are independent of display FPS.
- Simple interior knots make joint position, velocity and acceleration continuous **inside** the interval. Source wrist/arm channels and joins to other paths are not made C2.
- `slacks(t, q)` supplies fixed-length finite inequalities (nonnegative means feasible). Empty, nonfinite or changing-length results fail closed. These local optimization witnesses do not certify collision/contact.
- Solver failure or unacceptable residual raises; the last numerical iterate is not returned as a usable path.
- An optional starting path must have identical knots, shape, exact endpoint positions and bounded coefficients. It is only a numerical initialization, not accepted geometry. A progress observer receives objective and minimum optimizer slack.
- A callback object may implement `jacobian(t, q)` returning finite fixed-shape M×D derivatives; otherwise joint finite differences are used. The bass experiment's sparse derivatives are justified by its actual subdivided skin weights, not by assuming inactive fingers never affect the palm.

`path.at(physical_time, derivative=0)` evaluates orders 0–3 and rejects out-of-domain/nonfinite times. `descriptor()` / `from_descriptor()` serialize the actual evaluator, not a baked display sampling. Input arrays are copied and held read-only.

## Independent evidence required

Use full limit-skin solid/triangle and complete self-intersection audits, independently skin-derived hinge travel, original score-owned hold/release obligations, matched joint and material-motion measurements, and actual Blender parity. A passing optimizer is not a passing performance. Neither a sampled clearance check nor C2 joint angles imply continuous collision-free or natural whole-hand movement.

The bounded bass experiment is `lab/contact_spline_trial.py`; its anatomical scale, source clock, original note ledger, wrist/root, opposite hand and accepted endpoint poses are retained. Those endpoint poses differ from the surrounding source; external entry/exit remain an explicit blocker. No default pipeline or previously published performance preview is replaced.
