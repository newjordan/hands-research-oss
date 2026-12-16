# Joint minimax digit preparation — experimental API

## Purpose and scope

`blockout.rig.hand_minimax_preparation.minimax_digit_pair` proposes a paired hover
and contact for one digit, minimizing the largest speed-normalized endpoint
excursion. It does not score or certify grace, does not change the musical clock,
and does not admit a trajectory. It is an opt-in research module; the production
planner does not import it.

```python
qh, qc, diagnostics = minimax_digit_pair(
    native_graph, hover_q, contact_q,
    digit=2, pitch=71, duration=0.021316, hover_height=0.002,
    max_iterations=120,
)
```

Requires a native graph exposing `rig.sl`, `limits`, `keyboard`, `piano.hitpad`,
`spec.target_depth`, and `_geometry`. SciPy's constrained SLSQP implementation is
used lazily. Native q is wrist xyz followed by the rig's scalar joint coordinates.
Only the selected digit's coordinates vary; the wrist and all other digit values
must already match exactly between seeds, or `ValueError` is raised. Both input
poses must be finite, correctly sized and in unchanged position bounds. The
digit is a Python integer 0..4. Pitch must exist on the keyboard; duration must
be finite and positive; hover clearance is in (0, 0.03] m; iteration cap is an
integer in [1, 500]. Missing dependencies or native geometry failures propagate.

## Optimizer objective and constraints

Variables are the selected digit's two endpoint vectors and nonnegative scalar
`r`. For each moving coordinate j:

```
-r <= (qc[j] - qh[j]) / (limits.speed[j] * duration) <= r
```

Minimize r with unchanged anatomical coordinate bounds, interior key x and native
hitpad y targets, hover z in a 0.02 mm band above its original clearance floor,
and contact z within 0.01 mm of existing target-depth surface. These are proposal
constraints. Existing native geometry and source gates are not relaxed.

Diagnostics include optimizer success/message, final constraint margin, numerical
hover margin, initial and final utilization, iteration count, and coordinate
locks. `geometry_evaluations` counts only twice the constraint-function call count,
not every FK in the experiment. `feasible` requires solver success, scaled margin
>= -1e-7 and hover margin >= -1e-10 m. Numerical tolerance is explicitly recorded;
no positive physical-clearance change is claimed. Failure returns candidate
coordinates plus `feasible=False`, rather than mutating the graph or pretending
an optimum exists. Results are local, not globally optimal. Returned q arrays
are copies, and the library does not mutate graph state.

**Callers must run unchanged native endpoint gates and source/ownership checks.**
Even two admitted endpoints with utilization <=1 may be velocity/position
inconsistent. The measured example in the companion result report has exactly
this failure. Acceleration, continuous geometry, full skin, wrist/arm/interhand
motion and naturalness remain unproven.

## Frozen experiment and audit

`lab.piano_minimax_preparation_trial` restores the exact saved candidates and
roles from the corrected paired v2 experiment, appends only six bounded seed
families at layers 3/4/5 and reruns the original native matrix plus opt-in
position-bounded continuity classifier. Restoring coordinates is not new donor
IK replay. Prefix costs, input hashes, source identities/times, limits and gates
are checked unchanged. The runner is deliberately specific to this measured
window; it is not an arbitrary-passage production API. It records optimizer work
separately from native donor-solve accounting. Graph state/edge budgets are
preflighted conservatively. Outputs require a new directory; partial output on
failure is retained, never presented as an accepted run.

`lab.piano_minimax_preparation_audit` imports neither the optimizer nor production
continuity inverse. It uses native forward geometry and the previously installed
independent integrated-envelope bisection audit. It compares old prefixes/roles/
costs, locks, bounds, source assignments, hover margins, all boundary/centre
counts, speed grades and the explicit lower-limit contradiction. The saved
`INDEPENDENT.json` is evidence about this finite experiment, not a performance
certificate. Reproduction commands and measured results are in
`lab/HAND_MINIMAX_PREPARATION_RESULTS_20261015.md`.
