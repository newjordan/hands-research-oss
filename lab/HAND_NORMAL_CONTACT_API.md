# Contact-normal jet overlay experiment (research only)

## What changed

`blockout/rig/normal_contact.py` proposes a contact digit's shared knot jet without
stopping every joint. `lab/piano_normal_contact_trial.py` builds two-quintic digit
overlays on saved motions. `lab/piano_normal_contact_audit.py` independently replays
the serialized Bernstein kinematic receipts with exact rational arithmetic, and
evaluates held-contact violations on the composed curves using outward intervals.

This is **not production actuation**, an exact nontransverse-root classifier, a
calibrated grace grade, or performance acceptance. It does not replace the source
motion or borrow certificates from it.

## Proposal

For the zero-depth surface `F = key_top - pad_z`, with a fixed wrist, use the
analytic frozen-model gradient `J = d(pad_z)/d(contact_digit_angles)` from
`KeyBoundaryIntervals.directional`. Preserve the remaining coordinates by
**evaluating their original curves**, not by refitting their rounded interior
jets. With `J J^T > 0`, propose:

```
v_new = v_old - J^T * (J v_old)/(J J^T)
a_new = a_old - J^T * (J a_old + H[v_new,v_new])/(J J^T)
```

The velocity is the least Euclidean joint-velocity change satisfying the linear
normal constraint, in exact arithmetic. It is not a least-change Cartesian
motion. The Hessian contraction is estimated by central differences of the
analytic directional derivative with the **same direction held fixed**, at three
step sizes. It is a diagnostic, not a Hessian enclosure. Outputs are binary64.
The proposal refuses nonfinite data/outputs and zero representable gradient norm;
near-singular but finite corrections are left to the hard kinematic grade.

A numerically localized old acquisition selects the nominal knot. The old root
receipt is provenance only, and is **not** a root certificate for the new path.
The frozen-point interval surface/rate residuals are retained even when tiny.
No equality tolerance is introduced.

Use only for zero-depth acquisition: full-depth saturation has the additional
lever term, so projecting `pad_z` alone would be wrong there. A zero-rate,
zero-acceleration contact also needs compatible **one-sided cubic crossing
coefficients**; even exact projected jets alone do not establish a crossing.

## Overlay representation

Each `OVERLAY.json` records:

- base candidate path and SHA-256;
- exactly one digit's coordinate indices;
- three local times and position/velocity/acceleration rows;
- evaluation of the original base outside support and on untouched channels;
- explicit `exact_contact_certified=false`, `performance_accepted=false`.

The outer jets are copied from original knots. A shared middle jet defines the
two local quintics. No rounded samples of other digits are fitted into them.
An executable consumer must compose the base and overlay explicitly; this trial
does not install one into the performer. The receipt scope is the existing
frozen-binary64-duration, exact-real Bernstein convention. An end-to-end proof of
native floating-point evaluation and global timing/splice semantics is not made.

## Grades and scope

1. **Digit kinematics:** both complete quintics, including fixed wrist constants,
   checked using `KinematicIntervals`, with original angle/speed/acceleration
   limits. Budget is depth 18 / 2047 evaluated cells per part. Any unknown leaf
   stays `unresolved`. This subgrade does not certify other digits or geometry.
2. **Native geometry diagnostics:** 33 grid sites plus the event and exact duty
   boundaries. Samples can expose a counterexample; clear samples are not an
   all-time geometric certificate.
3. **Independent kinematic audit:** exact `Fraction` construction, restriction,
   derivative hulls, negative midpoint witnesses, leaf coverage, partition totals,
   and output aggregation on the saved two-part paths. It does not call the
   projection or overlay constructor.
4. **Independent held-contact witnesses:** for every digit-kinematic survivor,
   evaluate the original base and overlay in outward interval arithmetic at
   source-duty sites. Do not substitute a rounded sampled pose. A strictly
   negative required-contact margin rejects the composed candidate.

`certified` is local to its named subgrade. `reported` is a research status. No
unresolved contact or native-roundoff obligation is promoted by a kinematic pass.

## Reproduce the saved iteration-35 experiment

From `rig_realism/` (output paths must not already exist):

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
../mv_tools/.venv/bin/python -m lab.piano_normal_contact_trial \
  --boundary-bundle artifacts/realism/piano_key_boundary_20261016_iteration33_baseline_v2 \
  --boundary-bundle artifacts/realism/piano_key_boundary_20261016_iteration33_smoothed_v2 \
  --out artifacts/realism/piano_normal_contact_20261016_iteration35_v1

HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
../mv_tools/.venv/bin/python -m lab.piano_normal_contact_audit \
  --bundle artifacts/realism/piano_normal_contact_20261016_iteration35_v1
```

Sources and immutable source blobs are retained in the bundle. The independent
audit was added after the trial snapshot; `AUDIT_BINDINGS.json` separately binds
its source and the serialized evidence it examined. Use a fresh destination for
a rerun: the code intentionally uses exclusive creation for result files.

Observed result: 64 base/overlay proposals, **50 distinct serialized digit
overlays**, 56 kinematic rejections and 8 digit-kinematic passes. All 8 survivors
have exact-real held-contact violations at source 15's duty onset. Thus all 64
saved proposals are rejected, **not** all possible normal-constrained paths.
See the iteration-35 report for numeric results and remaining blockers.
