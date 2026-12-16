# Dependency-preserving continuous thumb subgrades (research-only)

`blockout.rig.interval_centered_thumb.CenteredThumbIntervals` is an opt-in
replacement for the natural-box composite evaluator. It grades the **actual
nonlinear wrist model**, not a fitted wrist quintic. It does not synthesize,
modify, smooth or admit a performance, and production is unchanged.

## Supported input and arithmetic scope

The family remains a fixed root rotation, four thumb-angle quintics, one nominal
stroke-depth quintic, constant wrist XY bound at entry, and dimensionless depth
multiplied by the actual pad-Y key lever. Only pitch 69 / source duty 15 is
supported by the inherited composite input check. Binary64 serialized
coefficients, duration differences, rig constants, generated trigonometric sample
constants and rig bases are frozen and treated as **exact reals**. This is not a
certificate of native floating-point evaluation error or physical piano accuracy.

`controls(angular, depth, h)` constructs exact-rational physical-time derivative
Bernstein nets through derivative four, converts them outward to interval values,
and appends a subdividable physical-time net `[0,h]`. Taylor coefficients are
`f^(k)/k!`, not raw derivatives. `set_anchor(first_angular)` is required before
`classify(controls, ...)`. Cell and depth budgets are explicit; exhaustion stays
`unresolved`. No limit, collision allowance, or contact permission is changed.

## Dependency preservation

1. Shared forward kinematics supplies the pad and all twelve elliptical thumb
   sections. The pad's normalized softmin is computed relative to one distal
   sample with unit weight, with the common distal origin factored out.
2. With wrist compensation, a section's low Z is

   `keytop - depth*lever + (H_section-H_distal).z + section_delta.z - pad_offset.z - ellipse_support`.

   The common wrist/pad translations cancel **before** interval evaluation.
   `H_section-H_distal` is the negative sum of downstream frame offsets, avoiding
   repeated independent origin boxes. Width, ellipse-support and probe policies
   remain those of `KeybedIntervals`.
3. Order-four outward Taylor algebra propagates addition, multiplication,
   reciprocal, sine/cosine, exponential and positive square root. Natural
   intervals are intersected with second-order centered Taylor enclosures. For
   derivative `n`, the bound is

   `f^(n)(mid) + f^(n+1)(mid)*tau + f^(n+2)(cell)*tau^2/2`.

   Here `tau` covers the entire centered **physical-time** cell, not normalized
   curve fraction. This is applied to wrist speed/acceleration and to section XY
   and low Z. The existing interval heightfield then encloses all five mechanical
   stop probes, including all possible searchsorted branches.

A support interval containing a denominator zero or a nonpositive square-root
support can trigger subdivision; persistent failure stays unresolved. Invalid
orders/contexts and disjoint purported enclosures are fatal errors, never
subdivided away as routine uncertainty.

## Result contract

Each certified leaf contains lower margins for wrist speed, wrist acceleration
and `bed:bone{i}:u{u}` for 3 bones x 4 sections. These are native **residual
margins**, not raw geometric no-penetration margins:

`low + KEYBED_COMPLIANCE + environment_tolerance/sqrt(KEYBED_STOP_W) - floor`.

A positive margin therefore does NOT mean the section is above the uncompressed
floor. Witnessed violations are point witnesses; their containing cell is not
claimed to be entirely violating. All leaves exactly partition each supplied
span; the replay runner separately validates complete declared span coverage.

## Replay and provenance

```sh
cd rig_realism
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_centered_cover_replay \
  --bundle artifacts/realism/piano_dense_envelope_20261016_iteration42_v1 \
  --out artifacts/realism/CHOOSE_A_NEW_NAME.json --budget 511
```

The runner refuses overwrite, rejects undeclared piano/calibration overrides,
requires finite nonempty equally shaped span arrays and increasing knots, checks
inherited source blobs, hashes explicit runtime dependencies and current
historical-protocol input paths, checks source maps separately before/after the
replay, and stores the realized piano/rig/spec/keyboard configuration. Historical
protocol hash drift is **reported**, not silently called a match; its current
values are bound separately and this does not recreate an old protocol result.
The default import-time model is the intended fresh-CLI execution environment;
in-process monkeypatching is not a supported replay interface.

`lab.piano_composite_cover_audit` is a separate rational-power/second-jet point
replay: it checks all partitions and selected certified-leaf endpoints/midpoints.
It does not import the new centered evaluator or Taylor algebra. It is an
independent **spot audit**, not an independent all-time reproof.

## Explicit exclusions

Upper/moving key surfaces and their permission boundaries; other fingers;
self/interhand/full mesh collisions; full-span held pad/ownership policy;
exact source joins/C2 (the frozen saved coefficients have small nonzero defects);
jerk/grace scores, force/torque/compliance/contact dynamics, sound/score timing,
and whole-passage/performance admission. Existing independent thumb joint
certificates and finite geometry evidence are separate subgrades and cannot be
silently promoted into any of these missing grades.
