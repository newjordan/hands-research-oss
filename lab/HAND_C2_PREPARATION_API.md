# Experimental C2 contact-preparation API

Opt-in only: `blockout.rig.hand_c2_preparation`. Not imported by the production
planner and never authorizes trajectories or modifies existing candidate costs.

## Pure polynomial helpers

```python
b, d, dd, ddd = quintic_controls(q, v, a, times)
point = bernstein(b[segment], fraction)
```

`q`, `v`, `a` are matching finite `(anchors, coordinates)` arrays, with at least
two anchors and one coordinate; `times` is finite, strictly increasing, shape
`(anchors,)`. Derivatives are in physical seconds, not normalized time. Controls
have shapes `(segments, 6/5/4/3, coordinates)`. Invalid shapes, nonfinite input,
nonincreasing time, or nonrepresentable arithmetic raise `ValueError`.
`bernstein` requires a nonempty finite control matrix and a fraction in [0,1].

Degree-5 Hermite controls are:

```
b0 = q0
b1 = q0 + h*v0/5
b2 = q0 + 2*h*v0/5 + h*h*a0/20
b3 = q1 - 2*h*v1/5 + h*h*a1/20
b4 = q1 - h*v1/5
b5 = q1
```

Sharing q/v/a at joins gives C2; jerk can have a finite jump. No jerk limit or
perceptual naturalness model is supplied by this experiment.

## Native proposal

```python
q, v, a, diagnostics = contact_c2_patch(
    native_graph, frozen_q, frozen_v,
    roles=((old_source, old_digit), (new_source, new_digit)),
    old_source=old_source, new_source=new_source,
    times=frozen_times, hover_height=.002,
    coordinated=True, max_iterations=180,
    collocation_samples=9, contact_inset=.0001,
)
```

Requires the existing right/left `NativeMatrix` convention: wrist metres first,
then 20 finger-angle coordinates. Native finite positive scalar/vector physical
limits and valid duty/source/digit mappings are prerequisites, not inferred
from arbitrary objects. Exactly four anchors; old/new digits must differ.
Unchanged coordinates must be bit-exact across anchors and seeds within the
original position box. Budget is 1..500 iterations and 5..65 collocation fractions
per segment; hover height (0,.03] m and contact inset [0,.0005] m.

Coordinated mode frees wrist translation and old/new fingers (11 coordinates).
Ablation frees only the new finger (4 coordinates). Other angles are exactly
locked; **locked angles do not fix world-space idle pads if the wrist moves**.
Only internal velocity and acceleration are optimized; endpoint derivatives
are zero. Internal derivatives are bounded by the existing speed/acceleration
limits. Position, speed and acceleration control constraints are normalized
separately; wrist-vector control norms are also bounded. The epigraph is not
capped at one, allowing diagnostic rejected proposals rather than pretending
every optimizer result is physical.

Contact uses native pad forward kinematics at declared finite collocations.
The held-duty left limit at handoff is included because the path is continuous.
The inset narrows, never loosens, the physical held-contact vertical band.
Hover at two pre-attack anchors and original attack depth are separately checked.
Native collision, unintended-note, full-skin, interhand and arm gates are not
optimization constraints. Their omission does not relax admission: no output
is admitted here. `optimizer_success`, `proposal_constraints_feasible`,
`conservative_dynamics_within_limits` and measured rejection grades must be
kept separate. `trajectory_admitted` is always false.

## Reproducible tools

`lab.piano_c2_preparation_trial` creates a **fresh** output directory, input hash
inventory, protocol, q/v/a patch and result. The default source is the frozen
velocity-preparation experiment, reconstructed with its matching schema loader.
An existing output directory raises rather than overwriting earlier evidence.

`lab.piano_c2_preparation_audit` imports neither the optimizer nor the proposal
module. It solves endpoint equations, computes polynomial extrema and wrist-norm
stationary points, recovers Bernstein bounds, and samples unchanged native gates.
`--source-snapshot` may explicitly select archived proposal/runner source for old
experiments; hash mismatch is an error, not silently ignored. `--audit-name`
selects a separate replay artifact. Use fresh names to preserve old receipts.

`lab.piano_c2_idle_transport_witness` checks the exact frozen joint locks and
world-space translation identity and reports per-idle-pad key/depression
measurements. It is explanatory evidence, not an additional motion certificate.

No new classifier is trained or calibrated; the added grades are analytic
physical diagnostics. See `HAND_C2_PREPARATION_RESULTS_20261015.md` for measured
successes, failed gates, and numerical limitations.
