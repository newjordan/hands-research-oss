# Sampled-section entry and permission-policy grade

Research-only API, iteration 38. **No accepted motion, no production default or
threshold change.** Implementation: `blockout/rig/interval_envelope_entry.py`.

## Why separate this from pad acquisition?

`Chain.effector` is the playing-pad proxy, not the minimum of all collision
sections. `piano._key_env` grades 12 elliptical sections per digit, each using
five soft-heightfield probes. Its pressing allowance also depends on the
permitted own key, section footprint, and neighboring-black-key exclusions.
Therefore pad height/normal velocity is not a sufficient full-envelope entry
grade. This API exposes the existing quantities without changing their meaning.

## Contract

`EnvelopeEntryIntervals` extends `UpperKeyIntervals` with:

- `states(box, finger, allowed=..., tolerance=...)`: validate a complete finite
  native coordinate box, digit 0–4, five distinct known pitches/None, and a finite
  nonnegative tolerance. Return each native sampled section's `low`, `top`,
  `signed_penetration = top - low`, `give`, and ordinary upper-key `margin`.
  `signed_penetration` is BEFORE compression allowance and positive-part clamp.
  It is NOT the final residual or a full-skin penetration certificate.
- `sign_bracket(left, right)`: return `crossing_exists_if_continuous` only for a
  strictly negative left enclosure and strictly positive right enclosure;
  wrong oriented signs are rejected, intervals containing zero unresolved.
  Caller must establish continuity of the actual event on the whole bracket.
  No uniqueness, monotonicity, first-contact or admissibility claim follows.
- `constant_policy_grade(controls, finger, tolerance, allowed=..., start=...,
  end=..., joins=..., max_depth=..., max_cells=...)`: reject empty/reversed or
  nonfinite windows and any interior supplied curve/policy join, then delegate
  to the existing bounded upper-key classifier. Caller supplies the actual exact
  restricted controls; this API cannot infer correspondence of controls to time
  metadata. Exhausted subdivision remains unresolved.

**Policy must be constant on each cell.** Split at every curve join and note
permission edge. The old-policy closure at an edge is only an enclosure of the
left-side behavior: its value at the exact closed boundary is counterfactual.
It must not be labeled an actual boundary violation. Mechanical bed, ownership,
self/interhand and held duty are separate obligations.

## Actual bounded experiment

`lab/piano_envelope_entry_trial.py` takes only the two iteration37 canonical
height-only/30ms thumb overlays whose digit kinematics were certified. No new
motion is constructed. All unedited coordinates evaluate the saved base curve,
not a refit on the thumb's coarser time grid. Exact `Fraction` Hermite-to-Bernstein
controls are restricted on each original piece. Saved durations are checked
against exact differences of the binary64 knot times; these windows satisfy it.
A point at a shared knot uses the right segment. A zero-width pose enclosure is
allowed for evaluation, but is not a positive-duration certificate.

Local uncompressed-section and existing 0.5mm-gate brackets use strict interval
endpoint signs and fixed black-searchsorted branches for every sampled section
probe. Here all keys are at rest, so white-depth mixing vanishes. These facts
establish event continuity locally. They do NOT establish first contact or
uniqueness. Reversed signs are negative controls. Additional actual-policy
pre-window witnesses and separate 1-microsecond policy cells demonstrate the
pad/section mismatch and policy-conditioned change. The exact boundary pose
is evaluated twice to isolate permission allowance at zero inferred depth.

`lab/piano_envelope_entry_replay.py` independently reconstructs restrictions
using exact power coefficients, power-to-Bernstein conversion and blossom
evaluation. It does NOT import the trial's restriction function or the new
entry helper. It shares the existing nominal interval FK/heightfield library,
so is not an independent physical-model implementation. Replay verifies saved
outer enclosures, branch guards, exact-zero depth at the identical pose,
pre-window negative margins, local event signs, and slab upper/bed margins.

## Reproducibility / immutability

Run from `rig_realism`, with `HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=.`
and `../mv_tools/.venv/bin/python -m lab.piano_envelope_entry_trial --bundle
artifacts/realism/piano_contact_pose_20261016_iteration37_v6 --out <fresh-dir>`.
Use the same environment for `-m lab.piano_envelope_entry_replay --bundle
<measurement-dir> --out <fresh-replay-dir>`. Completed results are not overwritten.

The one smallest existing duty-coverage regression was run once and passed;
it guards against partial-held-duty acceptance, **not proof of this helper**.
The actual new evidence is saved measurement plus independent restriction replay.
Initial source collection included 812 explicit bindings but missed non-Python
model/calibration files. A separate immutable provenance supplement binds those
files, effective nominal model state, the existing test source and replay source;
no old receipt is edited to conceal the initial omission. That snapshot was
made after measurement under the same environment; retrospective state identity
is not independently proven. All reported geometry is conditional on the
frozen nominal model, not a native-hardware-roundoff or full-skin theorem.

## Repair objective implied by the new evidence

Co-optimize contact pose and held pose/jets while constraining the maximum active
section-envelope penetration through the pre-permission approach. A possible
gentle contact target uses normal velocity of the active section, not only pad-z
velocity; active-section switches require their own classification. Continue to
require pad ownership/contact, whole-duty timing, full joint/wrist limits,
mechanical bed, self/interhand and all changed-curve regrades. Never admit the
saved paths by enabling give earlier or widening the collision tolerance.
