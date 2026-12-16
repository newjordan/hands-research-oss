# Conditional contact-entry to held-endpoint reach grade

Research-only `blockout.rig.interval_stroke_reach.StrokeReachIntervals` adds a necessary-condition classifier before expensive motion fitting. It does not install a motion, accept a performance, or alter any native thresholds.

## Question and explicit assumptions

For a specified full native reference coordinate vector, frozen wrist rotation, key, duration and unchanged native rate limits: can **any** wrist translation and thumb-angle endpoint, reachable from zero initial coordinate velocity, satisfy the native held-contact pad predicate? `end_rest=True` additionally assumes zero final coordinate velocity. Other finger coordinates do not influence thumb pad FK and are not dynamically constrained by this subgrade. This is a conditional endpoint exclusion, not a trajectory or whole-hand theorem.

The iteration-39 reference is a collision-clear **static posture**. Zero entry velocity is a hypothesis of this new family, NOT a property measured from its old approach. The new held endpoint is not pinned to the old held pose. Wrist rotation is still frozen. Neither a static entry nor an allowed endpoint establishes the required continuous approach, collision, held-duty or release behavior.

## Interface

```python
ci = StrokeReachIntervals(rig, frozen_rotation, keyboard, dps=55)
grade = ci.classify(
    reference, duration, pitch, hitpad, minimum_depth, contact_tolerance, limits,
    end_rest=True, max_cells=8191, max_depth=36,
)
```

Inputs require finite, in-limit reference coordinates, finite positive rates/duration, ordered finite bounds/hitpad, known key, native coordinate dimension, valid minimum depth in [0,1], and bounded integer budgets. Invalid inputs raise `ValueError`. Disjoint internal enclosure intersections raise rather than produce a grade. Existing output bundles are never overwritten by the trial/replay tools.

## Necessary endpoint tubes

For one coordinate with speed V, acceleration A, duration T and zero initial velocity:

* rest/rest radius: A*T²/4 when T <= 2V/A, else V*T - V²/A;
* rest/free radius: A*T²/2 when T <= V/A, else V*T - V²/(2A).

These integrate the speed/acceleration envelope, not a quintic approximation. Roots use the smaller per-coordinate/root rate. Correlations between wrist coordinates and between joints are **omitted**, enlarging the endpoint box. Excluding this larger box is sound as a necessary-condition result. A surviving box is not proof that correlated or smooth motion exists. Acceleration/jerk continuity is not imposed; exclusion therefore also applies to smoother members of the stated rest family.

The represented permission/onset times differ by slightly more than the binary64 literal .03. The trial uses a rounded-up duration enclosing their exact rational difference; it excludes a conservatively larger tube, not a smaller rounded time window.

## Pad bounds and branch cover

The native thumb contact pad is a positive exponential weighted mean of 36 sampled points. Two complementary enclosures are used:

1. a convex hull of all sample-point ranges, intersecting direct FK and centered analytic mean-value sample bounds;
2. when the hull cannot exclude, an intersection of natural soft-pad and centered mean-value soft-pad bounds.

Wrist translation and common distal origin are factored before normalized exponential arithmetic. Derivatives follow the actual frozen Rodrigues matrix formula, without assuming exact unit axes or replacing it with a spherical simplification. Relative logits retain an exact unit reference weight and a positive denominator. The function remains the same nominal soft pad.

Each angular cell retains the full wrist translation tube. Only thumb angular coordinates are bisected, at exact represented dyadic cuts. A leaf is `excluded` only if a complete native necessary margin is strictly negative everywhere in the cell, or black-key occlusion is established throughout. In iteration 40 all exclusions use `hold_upper`.

The overall status is `certified_infeasible` only when **every covering leaf is excluded**. A depth/cell/precision limit produces `unresolved`. No branch returns feasible/certified performance. Exact interval endpoints, split records, reference, explicit rest assumptions and coverage counts are emitted.

## Independent replay and provenance

`lab.piano_stroke_reach_trial` writes immutable JSON measurements and diagnostic optimizer proposals. The optimizer is not the exclusion oracle. `lab.piano_stroke_reach_replay` recomputes rate radii with `Fraction`, checks enclosure of the initial tubes, reconstructs branch coverage from dyadic cuts, and re-evaluates every excluded leaf at 75 digits using separate scalar/list `Jet2` FK/AD machinery. It does not invoke `StrokeReachIntervals` or its derivative implementation. Both paths intentionally share nominal geometry/constants and native contact-margin definitions; this is not an independent physical model.

Live and content-addressed blob hashes are checked. Model sources include skeleton, skin binding and other hand-model files, not only Python. Current snapshot bindings do not independently prove historical host-state identity.

## Reproduction

From `rig_realism`, with a fresh output path:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. ../mv_tools/.venv/bin/python \
  -m lab.piano_stroke_reach_trial --out artifacts/realism/UNUSED_MEASUREMENT_PATH
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. ../mv_tools/.venv/bin/python \
  -m lab.piano_stroke_reach_replay --bundle artifacts/realism/UNUSED_MEASUREMENT_PATH \
  --out artifacts/realism/UNUSED_REPLAY_PATH
```

Canonical iteration-40 measurement: `artifacts/realism/piano_stroke_reach_20261016_iteration40_v3/`. Failed/stopped v1/v2 remain partial, not accepted measurements. No hardware-roundoff, physical-action/acoustic, all-time collision, full-skin, or calibrated-grace claim follows from this grade.
