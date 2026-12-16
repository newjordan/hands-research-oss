# Free-entry, tangential-travel and enclosed-acceleration research API

## Opt-in only

The `lab.piano_{free,multispan,ramp,tangential,flexible,enclosed}_entry_trial`
modules generate **proposals**, not admitted performance. They do not change any
production limit, score, time window, contact permission, geometry, or renderer.
`lab.piano_free_entry_replay` grades their serialized curves independently.
No command is a full-passage acceptance command.

## State and ownership

The local source-15 thumb duty has a 30 ms approach and 98.684 ms held horizon.
The thumb's four angles are piecewise quintic Hermite proposals, with free entry
posture/velocity/acceleration and shared internal endpoint jets. Braking reaches
coordinate rest during the held duty and the terminal pose is repeated for the
remainder. Other digits and calibrated wrist rotation are frozen at the reference
pose. Incoming/outgoing passage splices are **not** solved.

The first three families fix the pad XY and reconstruct wrist XYZ exactly from
the nominal soft-pad model. The tangential/flexible/enclosed families instead fix
wrist XY (calibrated from the entry pad), allow pad XY travel inside the actual
white-key footprint and thumb hitpad, and reconstruct wrist Z. Their depth spline
is dimensionless: Z depression is depth times the **actual current pad-Y lever**.
It is not depth times a fixed key-center or entry-Y lever.

The Z derivative includes lever velocity and its second derivative includes the
`2 * depth_velocity * lever_velocity` product. The composite wrist is nonlinear
and **not a quintic**; do not send its endpoints to a quintic wrist certificate.
At the onset a single spline has shared jets; there is no nominal contact clamp
whose derivative could jump there. Exterior entry splice compatibility is unknown.

`FlexibleFamily.unpack` updates the family's knots, steps, sample times and
entry Y from its final three parameters before evaluation. One instance is for
one serial evaluation stream; it is not a thread-safe immutable object.

## Proposal constraints and classifications

* Unchanged joint limits, 12 rad/s and 200 rad/s², wrist 1 m/s and 15 m/s².
* At least .8 held depth, depth in [0,1], and nonnegative approach depth rate.
* Pre-permission entry thumb section gap <= .5 mm, pad-facing margin >= .001.
* Tangential families constrain actual pad XY against the source key footprint
  and hitpad. Whole native geometry diagnostics retain all production policies.
* Search uses max-min normalized slack. `solver_success=true` means numerical
  termination, **not feasibility**. Nonnegative sampled slack is still not proof.
* `EnclosedFamily` adds split Bernstein acceleration ordinates <=199.5 rad/s².
  This margin is stricter than production, not a relaxed threshold. Float search
  remains untrusted until independent exact-rational replay.

All output directories use `exist_ok=False`. Source snapshots are content-addressed
and retained with live/blob hash bindings. Inputs, coefficients, and failed site
coordinates are explicit JSON. A supplied per-proposal `input_file` binds variable
knots; otherwise the bundle's `INPUT.json` applies. Read the artifacts, not merely
process exit or the numerical optimizer flag.

## Replay semantics

`piano_free_entry_replay` does not import proposal Family.path or minimize. It
reads binary64 power coefficients and durations as exact rational numbers,
differentiates in exact physical time, converts margins to Bernstein form, and
splits using rational de Casteljau. Every joint-span/predicate yields
`certified`, `witnessed_violation`, or `unresolved`. A rational negative midpoint
is an exact counterexample; an all-nonnegative cover is a whole-span bound.

Nominal nonlinear wrist, soft pad, upper-key and mechanical-bed point witnesses
are reconstructed through separate outward-rounded, 75-digit interval machinery.
Entry is checked with no permission. Onset/held points use active source-15 thumb
permission and pose-inferred depth, and separately check the fixed mechanical bed.
These point checks can reject a curve; their absence **cannot certify** its full
wrist or environment trajectory.

Serialized Hermite power coefficients are not silently called exact C2: replay
reports join defects for position, velocity, and acceleration. Span certificates
include both endpoints but do not convert nonzero join defects into exact global
smoothness. Nominal geometry intervals do not cover skin uncertainty, hardware
roundoff, full-hand all-time collision, force/friction, sound or musical grace.

## Canonical iteration-41 finding

Thirteen proposals in six nested families were evaluated. The final enclosed
proposal passes all 96 thumb joint subgrades with 134 rational cover cells and
no unresolved subgrades. Its saved-coefficient maximum join acceleration defect
is about 2.092e-12, so exact global C2 is not claimed. Wrist diagnostics are sampled;
one independently enclosed point is 14.9899999917 m/s², **not** an all-time bound.
It is rejected independently: permitted held thumb `bone2:u1` crosses the fixed
mechanical-bed tolerance by .556153 mm at a held midpoint and .751292 mm at the
braking endpoint. No new motion has been promoted or claimed to play without errors.

Canonical evidence: `artifacts/realism/piano_free_entry_all_independent_20261016_iteration41_v1.json`.
Reproduce from `rig_realism/` with the existing `../mv_tools/.venv/bin/python`,
`HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=.`, and
`-m lab.piano_free_entry_replay --bundles <explicit six source bundles> --out <fresh JSON path>`.
