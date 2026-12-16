# Continuous native-QA unintended-depression subgrade

Research-only, opt-in: `blockout.rig.interval_depression.DepressionIntervals`.
Production behavior is unchanged. This is a separate nominal proxy grade, not a
performance-acceptance flag or a replacement for strict spatial ownership.

## Predicate and scope

Matches the unintended-depression branch of `NativeMatrix.geometry_reasons`:
for every digit and every key not permitted for that digit,

```
forbidden = rig_qa.pad_on_key(pad, key, keyboard)
            and pad.z < rig_qa.key_surface(key, pad.y, .5)
```

All 88 keys are considered for each of five digits, including idle digits. This
uses QA ownership (closed 10-um footprint extension, all black-key occluders with
open x and closed y), NOT `contact.on_key`'s different production spatial policy.
Half-travel equality is safe under this specific strict-below native predicate.
It does not detect every physical touch or every amount of unwanted depression.

Arithmetic follows `interval_contact`: frozen binary64 rig constants, samples,
quintic jets, duration subtraction, and permission-window boundaries treated as
exact reals; subsequent interval computation is outward at 30 decimal digits.
This is not an enclosure of every native binary64 roundoff path. Effective pads
use the inherited native ellipse/hemisphere normalized-softmin FK, not fingertip
surrogates. No full-skin, interhand, force/action, acoustic, or grace claim.

## Interface

- `permission_schedule(proto, patch, start, end)` validates finite duty windows
  and role identifiers; splits at every selected duty's `start-attack_lead` and
  `end+release_tail` inside the segment. Returns interior permissions and explicit
  boundary permissions. Interior sets are no larger than the true endpoint sets,
  so checking closed interiors is conservative at permission transitions.
- `bernstein(...)` is inherited. It builds outward quintic controls directly
  from saved native endpoint position/velocity/acceleration data and duration.
- `restrict_time(controls, start, end, lo, hi)` applies outward de Casteljau
  restriction to the original curve, without rounded jet refitting. Time is the
  exact-real affine map between saved times. Rational event fractions are
  interval enclosed.
- `classify(controls, finger, allowed=(), max_depth=18, max_cells=8191)` requires a
  complete finite native quintic and a known digit/key set. Returns a complete
  partition with `certified`, `witnessed_violation`, or `unresolved` cells. Budgets
  are bounded and validated. Exhaustion cannot certify a cell.
- `key_state` and `pad_state` implement conservative disjunctions over a pad box.
  Outside footprint, sufficient height, or definite white-key occlusion can each
  prove a forbidden key safe. A witness must prove footprint ownership, absence
  of all white occluders, and strictly insufficient height at the exact midpoint.

A violation leaf names a point witness; its interval width is NOT failure
duration. Permission schedules must be applied by the caller: the classifier
itself intentionally receives a constant permission set.

## Measured commands (from `rig_realism/`)

```
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
../mv_tools/.venv/bin/python -m lab.piano_interval_depression_trial \
  --roots artifacts/realism/piano_clearance_preparation_20261015_all_digits \
          artifacts/realism/piano_anchored_bump_20261015_iteration18_final \
  --out artifacts/realism/piano_interval_depression_20261015_iteration19_refined \
  --max-depth 32 --max-cells 16383

HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
../mv_tools/.venv/bin/python -m lab.piano_interval_depression_evidence \
  artifacts/realism/piano_interval_depression_20261015_iteration19_refined/RESULT.json \
  artifacts/realism/piano_interval_depression_20261015_iteration19_evidence
```

Output directories must be fresh; these commands intentionally refuse to replace
prior evidence. `RESULT.json` retains full partitions, source hashes, archived
bytes, native power-basis replay, depth-zero probes and permission-removal
controls. `AUDIT.json` is an independent local inventory/replay result, NOT a host
checkpoint. Replay calls `geometry_reasons` directly with an independently
constructed power basis. Hash checks do not prove classifier soundness.

Measured iteration19: all 40 digit/time-window grades certified across the two
unchanged patches; 842 processed cells / 441 leaves. 3,096 independent replay poses
(1,362,240 digit/key sites) had zero forbidden depressions. One depth18 seed case
was unresolved and certified at depth32. Thumb actuation orientation, robustness,
full phrase, audible correctness, and perceptual grace remain separate work.
