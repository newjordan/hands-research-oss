# Experimental API: all-digit C2 native-clearance preparation

This is an **opt-in offline proposal**, not the production piano controller,
not a learned classifier and not an admission certificate.

## Entry points

- `blockout.rig.hand_clearance_preparation.site_margins(...)`: fixed-size
  non-compensating native margins at one pose/time.
- `clearance_c2_patch(graph, seed_q, seed_v, seed_a, *, roles, old_source,
  new_source, times, hover_height, max_iterations=180,
  collocation_samples=9, static_iterations=0) -> q, v, a, result`.
- `lab/piano_clearance_preparation_trial.py`: frozen-source runner, fresh
  output directory, provenance hashes, saved `PROTOCOL/PATCH/RESULT.json`.
- `lab/piano_c2_preparation_audit.py`: pre-existing independent replay from
  endpoint power-basis systems, stationary roots and native geometry. It does
  not import the new proposal module or optimizer.

## What changed

All 23 native coordinates (wrist translation + 20 finger angles) may move.
Shared four-anchor q/v/a still define three C2 quintic segments. Outer v/a are
zero. No wrist rotation is introduced. Bernstein hull constraints retain the
original anatomical, scalar derivative and Euclidean wrist derivative limits.
The utilization epigraph remains uncapped: numerical convergence is not a
physical pass if utilization exceeds one.

For each collocation, the proposal reconstructs the **same** allowed pitches,
actual pad ownership, depth and `_key_env(..., pressing_keys=...)` native
residuals as `NativeMatrix.geometry_reasons`. It constrains every section/bed
residual independently, with a stricter 0.05 mm inset below the existing 0.5 mm
native tolerance. It also constrains every self-clearance, unowned half-depth
pad margin and both held duties. Idle fingers additionally stay 1 mm above the
undeformed surface; this stricter proposal floor never relaxes admission.
Held contact has a 0.1 mm vertical inset; attack/hover targets retain the source
clock, pitches, ownership and 2 mm hover height. Contact at the old source's
closed release boundary remains required in the proposal.

A bounded static endpoint prefit is optional. It does not assert endpoint or
motion admission. The dynamic optimization differentiates geometry locally in
23 dimensions, then chains through exact affine quintic parameter maps. This
avoids recomputing all collocation geometry for each of 185 global variables.
Local forward differences encounter piecewise-smooth key ownership/footprint
branches, so optimizer nonconvergence is explicitly possible.

## Invariants and interpretation

No old candidate, source, timing, role, cost, graph, environment gate, model,
hand scale or physical limit is changed. Each run uses a fresh evidence directory
and checks recorded input hashes. Array inputs are copied before static prefit.
A finite static budget, iteration budget and collocation budget are mandatory.
Nonfinite inputs and out-of-box seed poses are rejected.

`proposal_constraints_feasible` requires solver success and a small numerical
constraint residual. `conservative_dynamics_within_limits` adds all derivative
hull checks. Neither admits the trajectory. Denser independent native replay is
mandatory; even zero sampled failures would not prove all-time nonlinear
geometry, full-skin contact, interhand/arm safety or human naturalness.
Jerk is measured, **no jerk threshold is invented**. C2 guarantees continuous
acceleration inside this local patch, not jerk continuity or whole-score joins.

## Reproduce

From `rig_realism`, with the supplied environment:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python lab/piano_clearance_preparation_trial.py \
  --out artifacts/realism/NEW_FRESH_DIRECTORY \
  --max-iterations 180 --collocation-samples 9 --static-iterations 100
```

Then use the independent C2 auditor with an explicit finite sample count. The
results report records the actual output path and measured verdicts; process
exit status alone is not a motion pass.
