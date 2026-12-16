# Shared-velocity digit preparation — experimental API

## Scope

`blockout.rig.hand_velocity_preparation` is opt-in research code. Neither it nor
the runner is imported by the production planner. It proposes poses and shared
velocities; it does not admit trajectories or classify perceptual grace.

```python
from blockout.rig.hand_velocity_preparation import velocity_digit_patch
q, v, diagnostic = velocity_digit_patch(
    native_graph, hover_q, contact_q,
    digit=2, pitch=71,
    times=[1.578944, 1.656312, 1.677628, 1.754996],
    hover_height=0.002,
    max_iterations=200,
)
```

The actual experiment uses exact frozen clock values, not the rounded example.
Returns independent `(4, native_dimension)` position/velocity arrays and a
JSON-compatible diagnostic. The graph is not mutated. SciPy is imported lazily;
missing dependencies and native geometry exceptions propagate, not become
admissions.

## Input contract and locks

Graph exposes native `rig.sl`, `limits`, `keyboard`, `piano.hitpad`,
`spec.target_depth`, and `_geometry`. A pose contains wrist xyz followed by scalar
joint coordinates. Both seeds must be finite, correctly sized, within unchanged
limits, and bit-identical outside the selected digit. Digit must be a Python int
0..4, pitch must exist, four finite times must strictly increase, hover height
must be finite in (0, .03] m, and iteration cap a Python int in [1, 500]. Empty
key-target interiors and malformed inputs raise `ValueError` before optimizing.

Only the selected digit's coordinates are optimization variables. Wrist/other
digits remain exact seed locks. First/last velocities are zero; the two interior
velocity vectors are shared across adjacent cubic segments and individually
bounded by the original speed cap. Position bounds are the original anatomical
limits. Coordinates at all four anchors vary jointly, not by clamping or copying
a constant hover into both preparation anchors.

## Objective and diagnostics

For each segment, cubic Bernstein position controls and derivative controls are
computed by `cubic_controls(q, v, times)`. This helper accepts finite matching
2D q/v arrays, at least two anchors, and matching strictly increasing times. It
returns position/speed/acceleration control arrays; nonrepresentable arithmetic
raises `ValueError`. It has no graph or physical admission policy.

SLSQP minimizes an epigraph r that bounds normalized signed speed/acceleration
controls. **r is allowed above one.** Convex-hull joint positions are constrained
inside original bounds. Anchor pad targets use interior key x/y, original hover
floor with a .02 mm upper band, and contact target with +/- .01 mm z band.
These target bands do not replace any native source/collision gate.

`feasible` requires optimizer success, minimum scaled margin >= -1e-7, and each
hover-floor margin >= -1e-10 m. It means numerical proposal feasibility only.
Returned data include iteration count, epigraph, control-hull utilizations,
position margin, lock indices, and a separate conservative
`conservative_cubic_dynamics_within_limits` flag. That flag requires feasibility,
control ratios <=1 and in-bounds position controls. It is **still not geometry,
jerk or performance admission**. Failed optimization returns diagnostics and
candidate arrays with `feasible=False`; a caller must not silently use them.

Cubic speed-hull exceedance is not proof of actual overspeed; the speed
polynomial can remain below its hull. Cubic acceleration is affine, so its
control maximum is the actual segment acceleration maximum. The audit computes
actual scalar extrema independently and emits separate diagnostic labels:

- `cubic_joint_speed_exceeded` — actual polynomial overspeed;
- `cubic_joint_acceleration_exceeded` — actual acceleration over the limit;
- `sampled_native_geometry_rejected` — one or more native sample failures;
- `acceleration_discontinuous_no_bounded_jerk` — nonzero acceleration join jump.

These labels are deterministic diagnostics, not calibrated probabilities or
artistic grades. C1 interpolation shares velocity but not acceleration; it is
not a bounded-jerk smoothing scheme.

## Frozen runner and independent audit

`lab.piano_velocity_preparation_trial` restores exact saved parent poses/roles;
no new donor IK runs. It is specific to the six frozen seeds and layers 3..7 in
this window, not a general MIDI API. State/edge counts are conservatively
preflighted. Only numerically feasible proposals are appended, after which the
unchanged native matrix gates decide finite unary/transition costs. No pose is
admitted merely because its optimizer converged. Source intervals are half-open
for ownership; sample endpoints use exact anchor times. The geometry gate's
existing attack/release role envelope remains unchanged.

The runner records all q/v arrays, sampled cubic geometry, exact old-prefix cost
comparisons, protocol hashes and position-bounded necessary-condition counts.
It requires a fresh output directory and retains partial outputs on failure;
absence of a completed `RESULT.json` is not a successful result.

`lab.piano_velocity_preparation_audit` imports neither the new optimizer nor its
cubic-control helper. It reconstructs Hermite power coefficients and scalar
extrema, verifies endpoint interpolation/velocities and bit-exact locks, replays
33 native sample sites per segment, compares old candidate/role/cost prefixes,
and reuses the prior independent integrated-envelope/bisection implementation to
check every continuity count and connected disconnection. Native FK/gates are
shared; full skin and continuous geometry are not independently certified.
Output must be a fresh file. Numerical root finding uses float64, not interval
roundoff enclosures. Audit assertions and hashes are evidence for this finite
experiment only, never a performance acceptance command.

See `HAND_VELOCITY_PREPARATION_RESULTS_20261015.md` for measured rejection grades,
commands and limitations. The default planner, notes, timing, rig assets,
physical limits and production gates remain unchanged.
