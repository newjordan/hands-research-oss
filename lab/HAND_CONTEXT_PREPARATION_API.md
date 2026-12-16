# Context-coupled native hand proposals (experimental)

`blockout.rig.hand_context_preparation.context_patch` is opt-in and does not
mutate the production piano controller, source MIDI, or frozen candidate graph.
It generalizes the former four-anchor proposal to 2–20 explicitly timed knots.
All native coordinates are free; q/v/a are shared at interior knots, while the
outer v/a are zero. Outer poses are **not** constrained to old graph neighbors.
Consequently a clean local motion is never automatically admitted as a splice.

## Contract

Supply a graph carrying unchanged native limits, finite matching q/v/a seeds,
strictly increasing times, unique source/digit roles, and one explicit target or
`None` at each knot. Target tuples `(source_id, digit, hover_height)` specify
hover (positive height) or the graph's existing attack-depth target (zero).
Source ownership, timing, contact bands, anatomical boxes and collision gates
are not relaxed. Endpoints held through a release retain the departing contact
limit; native active duties remain half-open in independent replay.

A bounded static prefit is followed by SLSQP over q, interior v/a, and a minimax
speed/acceleration utilization epigraph. Analytic linear polynomial maps chain
local finite-difference native FK Jacobians. Position and component derivative
Bernstein hulls and wrist vector control norms are constraints. Native geometry
and source contact are **finite collocations**, never all-time certificates.

`c3=True` enforces linear equalities between left/right physical jerk at internal
knots. `jerk_weight>=0` adds normalized integrated squared jerk to the objective:

`duration**5 * integral(sum((q''' / anatomical_coordinate_range)**2), dt)`.

The integral uses the exact quadratic Bernstein Gram matrix in float64. Its
weight, normalization and C3 option are experimental choices, **not validated
human grace limits**. C3 does not imply low jerk or boundary jerk continuity
with an unspecified external motion. `epigraph_cap`, if used, constrains only
the proposal objective and cannot enlarge unchanged physical gates.

## Reproduction and independent grades

From `rig_realism`, using the existing environment:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
 ../mv_tools/.venv/bin/python -m lab.piano_context_preparation_trial \
 --out artifacts/realism/FRESH_NAME --max-iterations 140 \
 --collocation-samples 7 --static-iterations 80
```

A fresh output directory is required. Protocol hashes source, frozen graph and
parent result files before running. The independent auditor is
`lab.piano_context_preparation_audit ROOT --samples 513`. It does not import the
proposal module or optimizer. It reconstructs each quintic by endpoint linear
systems, solves float64 polynomial extrema, independently integrates power-basis
squared jerk, and replays the native gates, including exact permission/attack/
release times and one-sided sample neighborhoods. It checks every frozen duty
intersecting the proposed domain is represented, plus departing-contact limits.
Neighbor displacement necessities are recomputed over **all** frozen neighbor
poses without pretending they suffice for admission. A first-domain boundary has
no frozen predecessor and remains globally unverified.

`lab.piano_proxy_timing_grade ROOT --samples 257` is a separate diagnostic. It
finds bracketed native proxy pad-depth crossings at .5/.8/.9 travel, reporting
time relative to unchanged source onsets. Native permission to depress a key
before onset is not evidence of correct onset. These thresholds are not hammer,
audio or acceptance limits. Material-skin key travel, force and hammer timing
still need independent measurement.

## Explicit limitations

The stronger 1mm idle hover applies only to digits with no role anywhere in the
window. Digits with future/departed roles are still subject to native key
permission rules, but do not automatically receive that idle floor. All-time
nonlinear collision/contact, full triangulated skin, interhand/arm geometry,
force, hammer, audio and perceptual grace remain separate and unverified.
Solver convergence, local numerical dynamics, sampled geometry and context
insertion are separate grades; none can compensate for a failed or missing gate.

## Measured iteration-12 status

See `HAND_CONTEXT_SMOOTHING_RESULTS_20261015.md`. The three-attack candidate is
rejected, not a successful application example. A >17-minute run was stopped
without a final candidate; the bounded 12-iteration replay saved a failed path.
The runner now atomically saves `PARTIAL.json` via an optional per-iteration
callback. Final PATCH, not the callback iterate, is authoritative for replay.
Nonzero outer derivative seeds are rejected; global initialization is unverified.

Fixed-pose minimum-jerk ablation, derivative continuation, independent endpoint
Hermite onset replay, and a position-aware continuation guard are provided in
`piano_minimum_jerk_ablation.py`, `piano_jerk_continuation_trial.py`,
`piano_proxy_timing_grade.py`, and `piano_proxy_timing_replay.py`.
The v2 continuation's geometry-clear claim did NOT include joint-position
inequalities: its independent position overshoot rejects it. The corrected v3
returns zero progress at resolution1/4096. Keep all limit grades non-compensating.
Existing run protocol hashes refer to the exact historical code; source snapshots
are retained. A later source fix does not justify replacing old result files.
