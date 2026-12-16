# Free contact-pose and pad-jet research API

Research only. This does not install a motion, alter musical permissions, change
joint/contact tolerances, certify real hardware, or accept a performance.

## Why a distinct experiment

Iteration 36 varied event time and jets at the **old fixed surface pose**. Its
necessary affine-normal obstruction was restricted to that frozen pose/normal.
It was not a theorem about every possible contact pose. This experiment adds the
four digit angles at contact as decision variables, while copying the external
pose/velocity/acceleration anchors and evaluating all unchanged coordinates from
the original base trajectory. The 25/30 ms windows remain inside the existing
attack permission; wrist and fingering are unchanged.

`lab/piano_contact_pose_trial.py` constructs two quintic digit segments with
12 unknowns: middle pose, velocity and acceleration. Cases cover two saved
motions, thumb/index, two windows and two proposal modes:

* order 0: height-only contact proposal (a diagnostic control, **not grace**);
* order 2: height plus zero normal speed and acceleration, using numerical
  finite differences solely inside the optimizer.

Sampled position/speed/acceleration constraints and a quadrature jerk objective
choose proposals. SLSQP success is not a certificate. Failed optimizer outputs
are retained and graded, not silently discarded or called feasible. A 1% inward
speed/acceleration proposal buffer follows observed between-grid extrema. A small
interior position buffer vanishes at outer anchors. Neither changes the hard
limits used by the independent interval grade. Position violations near an old
limit are still rejected, including nanoradian ones.

## New second directional pad jet evaluator

`blockout.rig.interval_pad_acceleration.PadAccelerationIntervals.pad_jet(q,v,a,f)`
returns three `Jet2` objects for native pad x/y/z. Each has interval value `.x`,
first physical derivative `.v` and second derivative `.a`. Inputs must have full
native dimension and finite interval endpoints; f must be native digit 0..4.

Jet products implement `(xy)''=x''y+2x'y'+xy''`. Sine, cosine, reciprocal,
exponential and square root propagate second derivatives analytically. The
existing native FK, anatomical thumb half-section and nonthumb elliptical
support are retained. Common distal translation is factored out of the
normalized soft minimum; relative logits include a reference weight exactly 1.
This is algebraic dependency reduction, not a geometry approximation.

Support or denominator poles raise, and must remain unresolved. Independent
interval boxes may be very loose. In particular the explored full backward
reachable tubes were unusably wide; **no global reachability obstruction** was
obtained. The second derivatives are a new research implementation, not an
independently certified Hessian. Saved point/first derivatives overlap the
established evaluator in 96 checks. That is not an all-box equivalence proof.
Root certificates below use the pre-existing first-order implementation.

## Grades: conjunctive, never a compensating weighted score

1. Both continuous digit-kinematic segments must be certified against the
   original joint-position/speed/acceleration limits.
2. Contact construction must actually be established, not inferred from
   solver status or an approximately zero knot height.
3. Strict signs at engaged bracket endpoints plus an engaged strictly signed
   surface rate certify one local zero-depth crossing inside that bracket.
4. A transverse crossing of zero raw depth makes nominal clamped depth
   continuous but not C1 there. This is **a negative grace result**, not a
   mechanical or acoustic failure theorem.
5. Whole-window root counts, footprint acquisition, all-time full instrument
   geometry, duty, release and two-hand safety remain separate grades.
6. Any failed or unresolved required grade prevents performance acceptance.

## Independent replay surfaces

`lab/piano_contact_pose_audit.py` reconstructs each segment with exact Fraction
Bernstein controls under the frozen-binary64-duration convention. It checks
complete leaf coverage, certified position/derivative hulls, negative midpoint
witnesses, copied external anchors, saved interval jets, and original-curve plus
overlay pad evaluations. Its 2,600 sites are diagnostics, not all-time contact
proof. It does not independently reimplement the native full-envelope engine.
A nonzero speed at a failed construction's knot is **not** a claim about a root.

`lab/piano_contact_pose_crossing.py` restricts both original and overlay controls
with exact Fractions onto a bracket entirely inside each segment. It uses the
established `KeyBoundaryIntervals` first derivative grader. Root position is not
rounded onto a knot; one saved height residual has F strictly negative even
though its magnitude is only about 7e-15 m. Reversed-rate controls must fail.

`lab/piano_contact_pose_replay.py` separately reconstructs the restrictions,
checks the four endpoint signs, both rate leaves and reversed controls at higher
precision, without invoking the optimizer or classifier again. It verifies all
888 live/content-addressed source and receipt bindings in the closure bundle.
This is nominal exact-real replay, not native hardware-roundoff certification.

## Reproduction (from rig_realism)

Use `HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=.` and
`../mv_tools/.venv/bin/python -m` followed by:

```
lab.piano_contact_pose_trial --prior artifacts/realism/piano_anchored_contact_20261016_iteration36_v1 --out NEW_TRIAL
lab.piano_contact_pose_audit --bundle NEW_TRIAL --out NEW_AUDIT
lab.piano_contact_pose_crossing --bundle NEW_TRIAL --out NEW_CROSSING
lab.piano_contact_pose_replay --bundle NEW_TRIAL --crossing NEW_CROSSING --out NEW_REPLAY
```

Each output directory must be new. The crossing closure currently explicitly
binds the canonical iteration-36 sources and iteration-37 `audit_v3`; for a
new experiment, update that provenance input deliberately, not by overwriting a
historical bundle. Canonical saved trial is
`artifacts/realism/piano_contact_pose_20261016_iteration37_v6`; canonical audit,
crossing, replay suffixes are `audit_v3`, `crossing_v2`, `replay_v1`.
