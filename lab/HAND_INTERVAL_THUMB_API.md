# Continuous anatomical thumb-facing subgrade

Research-only, opt-in: `blockout.rig.interval_thumb.ThumbIntervals`.
No production hooks, optimizer, saved candidate, clock, role, tolerance, or default
is changed. A facing certificate is NOT physical actuation or performance acceptance.

## Saved predicate

Matches the real-valued extension of `Chain.pad_down_margin` and the conditional
thumb gate in `piano._solved_key_depth` when `PLAYING_POSTURE` is enabled:

```
n = distal_rotation[:, 2] * distal_anatomical_palm_sign
margin = -.05 - n.z / norm(n) + 1e-9
accept_facing iff margin >= 0
```

The solver's separate `maximum_up=-.15` objective is NOT this acceptance rule.
Normalization is retained: frozen binary64 axes/frames are not assumed exactly
orthonormal. A failed facing grade can mean insufficiently downward-facing, not
necessarily literally upward-facing. Failure is not equivalent to collision.

Coordinates are world wrist xyz followed by native finger joints, with a fixed
root rotation. Translation/other digits do not affect this subgrade. Native
rotating-wrist trajectories are outside its supported representation.

Arithmetic follows `interval_contact`: binary64 constants, endpoint jets and
subtracted duration frozen as exact reals; subsequent interval operations are
outward at 30 decimal digits by default. This does NOT enclose every native
binary64 rounding path. Measured singleton/native differences reach
2.220446049250313e-16; they are observations, NOT an error budget.

## Interface

- Construct with `(rig, rotation, keyboard, dps=30)`, as for `ContactIntervals`.
- Inherited `bernstein(q0,v0,a0,q1,v1,a1,h)` builds outward quintic controls.
- `normal(coordinate_box)` traverses the native thumb rotation chain.
- `margin(coordinate_box)` returns the interval facing slack, or `None` when
  a sufficiently positive normalization denominator cannot be established.
- `classify(controls, max_depth=18, max_cells=8191)` requires complete finite
  six-control rows for every native coordinate and validated finite budgets.
  The return contains a complete sorted [0,1] partition and aggregate status.

Outcomes are `certified`, `witnessed_violation`, `unresolved`. Certification
requires the whole-cell lower slack to be nonnegative. A violation proves
negative slack at the exact midpoint, NOT throughout its leaf. Consequently
`partition_fraction` is classification bookkeeping, not failure duration.
Budgets/uncertain normalization cannot yield a certificate. Duty activation and
coverage, source/role identity and root rotation identity are caller obligations.

## Measured candidate-bank experiment (iteration20)

Existing Burgmuller grid bank, right hand, scale .7284. This is a saved finite
candidate bank, NOT an accepted/selected piano performance. Five real held sources
are represented (IDs 15,16,17,18,22). Fourteen adjacent zero-end-derivative quintic
primitives were selected by endpoint-margin strata from 1,584 eligible primitives;
10 have moving thumb joints. This is a deliberately bounded diagnostic sample,
not a random or representative benchmark. No coordinates/times/fingering optimized.

- 192 active thumb-assigned states: 136 facing-certified, 56 facing failures.
- 16 of those 56 failures have no native `source hold contact` rejection; all
  still fail at least one OTHER geometry check. No demonstrated accepted-path hole.
- 14 primitive grades: coarse budget 7 certified / 7 unresolved; refined budget
  10 certified / 4 witnessed violations. No unresolved counted as a pass.
- Independent 513-site-per-edge power-basis replay: 7,186 poses; 6,605 facing-safe
  sites / 581 failing sites; four violating-edge witnesses reproduced.
- Actual `_solved_key_depth`, with posture gate toggled under restored mocks:
  44 saved poses emit positive depth without that gate but zero depth with it.
  130 facing-valid poses emit positive depth; 18 emit no depth even ungated.
  This isolates the grade, not the validity of these otherwise-rejected poses.

### Reproduce from `rig_realism/` (fresh output directories required)

```
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
../mv_tools/.venv/bin/python -m lab.piano_interval_thumb_trial \
  --out artifacts/realism/piano_interval_thumb_20261015_iteration20_v1

HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
../mv_tools/.venv/bin/python -m lab.piano_interval_thumb_evidence \
  artifacts/realism/piano_interval_thumb_20261015_iteration20_v1/RESULT.json \
  artifacts/realism/piano_interval_thumb_20261015_iteration20_audit_v1
```

Both commands refuse to replace prior outputs. Existing directories contain the
measured run; use new names for a rerun. `RESULT.json` saves partitions, witnesses,
controls' identities and 25 archived source/input references; `AUDIT.json` records
independent inventory/native replay and emitter evidence. The audit's 1,263 local
assertions are not interval-soundness proof, host checkpoint or acceptance.

Pre-existing posture regression run separately: `test_piano_plan.PianoPlanTests.
test_planned_attitude_removes_outward_roll_on_both_hands` (1 test, OK). It checks
existing posture behavior, NOT this new classifier's soundness. ResourceWarnings
for existing unclosed JSON handles remain. Two earlier mistyped test selectors
failed during lookup and executed no tests; they are not passes.

## Remaining work

Combine facing with every other hard grade on an actually feasible thumb-bearing
path. Then quantify pose/calibration uncertainty and native arithmetic error,
retaining unresolved outcomes. Full skin, both-hand interaction, force/hammer
response, acoustic correctness, connected full-score motion and perceptual grace
are still separate unsatisfied requirements. Earlier endpoint-preserving smoother
has not been replaced or promoted by this experiment.
