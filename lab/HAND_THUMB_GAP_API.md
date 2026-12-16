# Intrinsic thumb gap and static counterexample API

Research only. No production default, geometry, contact tolerance, collision
limit, permission boundary, motion, note/fingering, key travel or timing is changed.

## Why this grade exists

The earlier accepted-local-contact thumb pose has a **1.403839 mm** difference
between its averaged pad height and its lowest distal ellipse section. At nominal
pad height zero this exceeds the unchanged **0.5 mm** pre-permission collision
limit. This does **not** establish that every legal thumb posture has that gap.
A numerical global optimizer missed a small near-distal-axis-down basin; a local
proposal inside it provides a counterexample, independently replayed below.

## `blockout.rig.interval_thumb_gap.ThumbGapIntervals`

Subclass of `ContactIntervals`, inheriting its frozen-binary64/exact-real convention
and interval precision setting. Construct with `(rig, rotation, keyboard, dps=...)`.

- `vertical(angles)` returns the three world-z components of the distal frame,
  propagated through all native thumb joints using interval matrix arithmetic.
  Calibrated matrices are not exactly orthogonal: **no unit-vector substitution**.
- `gap(vertical)` encloses `pad_z - min(distal_section_lows)` independently of
  wrist translation. It retains the 36 anatomical-hemisphere samples, frozen
  binary64 sin/cos constants, four `.2/.5/.8/1` distal sections, taper, elliptical
  support, and normalized `.0015 m` soft weighting of `Chain.effector/samples`.
  A common reference sample is removed algebraically before averaging.
- `classify(lower, upper, threshold, max_cells=20000, max_depth=40)` returns
  `certified` **only for the claim that gap is strictly ABOVE threshold over the
  supplied four-joint domain**. Otherwise returns `unresolved`, including exhausted
  budgets and point domains that do not prove the inequality. Routes encode
  split-axis and L/R, not time. A gap grade is not a collision/feasibility grade;
  actual key surface, other bones, position and facing require separate checks.

In particular a `certified` gap obstruction is an unfavorable subgrade, not a
performance certificate. `performance_accepted` is always false.

## Saved static experiment

```
cd rig_realism
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
 ../mv_tools/.venv/bin/python -m lab.piano_thumb_gap_trial \
 --out artifacts/realism/<new-immutable-name>
```

Selects the prior baseline thumb overlay explicitly, copies its nominal pad x/y,
optimizes only the new thumb pose with inward-facing proposal slack, then solves
wrist translation for nominal zero pad height. Outputs a **static** coordinate
vector, not Hermite controls or timing. A ±~1 pm wrist-height bracket establishes
opposite interval pad-height signs. Translation equivariance makes this a unique
height root, **not** a unique contact time or contact trajectory.

Checks: all native static position limits; thumb facing; all 12 thumb section
margins over the wrist-height bracket with all permissions None; no-permission
native whole-instrument/self diagnostics at the central vector; a small angle
box distinguishing old gap obstruction from new below-threshold posture; exact
interval necessary speed bounds to the unchanged held endpoint.

Canonical saved run: `artifacts/realism/piano_thumb_gap_20261016_iteration39_v3/`.

- Distal gap `[0.48438074529006525, 0.48438074529006536] mm`.
- Thumb no-permission section-margin lower bound `0.01561925387672597 mm`.
- Full static native diagnostic returns no reasons, but is NOT an all-box/full-
  skin proof. Native minimum self clearance is `-0.051791910106 mm` under the
  unchanged `-0.5 mm` native limit; no physical nonintersection claimed.
- Wrist moves `(-23.1412, +54.5935, +39.7818) mm` from the original contact pose.
- Pinned held endpoint 30 ms later cannot be reached at unchanged speeds: wrist
  y/z and thumb channels 3/4 violate necessary displacement/speed inequalities.
  At least `68.5239014 ms` is necessary from speed alone, not sufficient.

The static pose is **not a repair** and no source-hold/grace claim is made.
Neither fixed-wrist infeasibility nor global posture feasibility was proven.

## Replay and evidence limits

```
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
 ../mv_tools/.venv/bin/python -m lab.piano_thumb_gap_replay \
 --bundle artifacts/realism/piano_thumb_gap_20261016_iteration39_v3 \
 --out artifacts/realism/<new-immutable-audit-name>
```

Replay: fresh 75-digit interval FK/absolute local heights independently reconstruct
two point gaps (does not call the new gap library or optimizer); exact `Fraction`
replay checks four endpoint exclusions and the speed-only minimum duration.
`UpperKeyIntervals` and `ThumbIntervals` are re-executed at higher precision:
those are library replays, **not independent implementations of surface/facing**.
Source live/blob digests, section coverage, endpoint signs and reversed-bracket
control are checked. Central native rounding discrepancies are recorded rather
than hidden by tolerance widening. Robust angle-box gap is a trial-side bound,
not an independently rederived all-angle proof. No claim of global minimization,
continuous trajectory safety, physical contact, or perfect playing follows.
