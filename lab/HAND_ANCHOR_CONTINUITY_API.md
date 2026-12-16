# Anchor continuity diagnostic API

## Purpose

`blockout.rig.hand_continuity.classify_continuity` diagnoses **necessary** motion
conditions on an existing finite candidate graph. It does not plan, admit or
export a performance and must not replace `solve_matrix` or native geometry.

```python
from blockout.rig.hand_continuity import classify_continuity
report = classify_continuity(layers, duties, limits, saved_unary,
                             budget=Budget(), max_triples=10_000_000)
```

Arguments use existing `hand_potential.Layer`, `State`, `Duty`, `Limits` and
`Budget` contracts. `saved_unary` has one 1D float row per layer and one entry per
state. Positive infinity preserves a saved static rejection; finite costs retain
admission but are not optimized here. NaN, negative infinity, malformed shapes,
invalid poses/clocks/source coverage and invalid limits raise `ValueError`.
Existing structural/anatomical hard gates are revalidated; any finite mask entry
that fails them aborts. Geometry is **not** rerun.

`max_triples` must be a positive non-bool integer. Preflight conservatively sums
products of finite candidate counts for every adjacent three layers. Requests
over that budget raise `BudgetExceeded` before triple evaluation, without
pruning. Existing layer, state, edge, dimension and sample budgets still apply
through `solve_matrix`. The diagnostic reuses that validated machinery, including
its analytical rest-to-rest calculations, but ignores its transition matrix for
through-motion classification; only its structural state-validation result is
used.

## Returned dictionary

- `boundaries`: left/right layers, duration, number of speed-possible pairs, sole
  pair indices if unique, and numbers of edges with locally acceleration-feasible
  predecessor/successor support. Missing outer-boundary support is `None`, not a
  fabricated certificate.
- `centres`: number of compatible speed triples and acceleration survivors,
  minimum necessary acceleration ratio and deterministic best-triple witness.
  Witness indices refer to original uncompressed input rows. Includes incoming
  and outgoing secants, half-span, limiting coordinate or Euclidean wrist metric.
- `classification` per centre is `speed_disconnected`,
  `acceleration_disconnected`, or `necessary_conditions_pass`.
- `first_disconnected_layer`: earliest empty prefix in pair-state necessary-
  condition reachability; `None` if a necessary-condition path exists.
- `necessary_condition_path`: original state indices for one deterministic
  connected witness; empty if none exists. **Not executable motion.**
- resource and scope fields, including `performance_accepted=False`,
  `sufficient_for_motion=False`, `transition_geometry_checked=False` and
  `continuous_geometry_certified=False`.

No zero endpoint derivatives are assumed. Continuing held-note digit ownership
uses the existing adjacent-boundary rule `start <= left && end > right`.
A duty ending exactly at the right boundary is not silently reassigned while
held; existing source/endpoint and prior-interval checks remain in force.

## Mathematics

Each interval's average velocity must obey per-coordinate speed limits and,
when configured, the Euclidean wrist speed limit. At a shared anchor:

```
abs(s_out-s_in) <= acceleration * (h_in+h_out)/2
norm((s_out-s_in)[:3]) <= root_acceleration * (h_in+h_out)/2
```

The proof integrates a Lipschitz-continuous velocity about the common anchor.
It holds for nonuniform clocks and nonzero anchor velocities. Passing is only a
necessary condition; it omits tighter speed-capped anchor intervals, joint-bound
overshoot, jerk, contact-manifold feasibility and all continuous geometry.
Even connected passing triples need not correspond to one feasible continuous
velocity trajectory.

## Frozen-passage audit

`lab.piano_anchor_continuity_audit` accepts `--baseline`, `--expanded`, `--out`.
It requires the recorded `HAND_SCALE`, checks actual original MIDI records,
compares current expanded input hashes, and restricts baseline code differences
to the three previously changed planner modules. It replays original costs using
saved static masks and compares **only originally admitted transition entries**:
new geometry-free entries are never called newly admitted production edges.
Original candidate prefixes and all input hashes must remain unchanged. An
already-existing output directory is rejected.

`lab.piano_anchor_velocity_witness` independently checks the fixed second-attack
witness, without importing `hand_continuity`. It accepts `--frozen` and `--out`,
creates output exclusively, and fails if the exact expected witness changes.
Its scalar interval helper solves a relaxed speed/acceleration problem with the
opposite endpoint velocity free; this is not a production trajectory API.

Results and reproduction commands:
`lab/HAND_ANCHOR_CONTINUITY_RESULTS_20261015.md`.
