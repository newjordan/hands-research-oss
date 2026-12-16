# Held-onset anchors and fixed-affine contact timing

Research-only, opt-in. No production motion/controller/default-policy changes.

## Sources and entry points

- `lab/piano_anchored_contact_trial.py`: fixed old contact pose, movable event,
  free four-coordinate contact velocity/acceleration; numerical SLSQP proposal.
- `blockout/rig/anchored_contact.py::anchor_window`: exact-Fraction necessary
  acceleration/displacement bound for a frozen **affine** normal functional.
- `lab/piano_anchored_contact_audit.py`: source/coverage/exact arithmetic replay,
  native environment diagnostics, interval early-pad witnesses, timing exclusions.

Example (from `rig_realism`; output directories must not exist):

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -u -m lab.piano_anchored_contact_trial \
  --prior-bundle artifacts/realism/piano_normal_contact_20261016_iteration35_v1 \
  --out artifacts/realism/piano_anchored_contact_20261016_iteration36_v1
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -u -m lab.piano_anchored_contact_audit \
  --bundle artifacts/realism/piano_anchored_contact_20261016_iteration36_v1 \
  --out artifacts/realism/piano_anchored_contact_20261016_iteration36_audit_v1
```

The supplied audit is deliberately pinned to this experiment's 44 expected rows.
It is a trusted-local replay, not a general malicious-receipt validator.

## Motion construction / grade separation

For thumb/source15 and index/source16, both saved baseline and smoothed curves:

1. Retain the exact original left knot at 1.45 s.
2. Copy the four digit coordinates of the previous rounded contact pose.
3. Optimize only its four velocities and four accelerations. Keep this pose fixed
   while varying its proposed event time. Hessian estimates are centered finite
   differences of interval-directional midpoints; they are NOT enclosures.
4. End at the **original held-onset knot**, copying complete position/velocity/
   acceleration jets. End times: 1.578944 s / 1.6776280000000001 s.
5. Evaluate every untouched channel, and the whole post-overlay suffix, using the
   original base curve. Never refit original segments just to insert digit knots.

49-site-per-half joint constraints and approximate normal-jet equalities generate
proposals, not grades. Continuous exact-real position, speed and acceleration
are graded separately by existing Bernstein interval machinery, on the changed
four digit coordinates and fixed wrist. Other digits are not newly certified.
A numerical optimizer success is neither kinematic nor contact acceptance.
The shared contact pose still has the previous nonzero exact-real residual.
No exact root, exact tangency, C2 clipped depth, unique acquisition, native-roundoff,
physical note-on, complete skin safety, or perceptual grace is established here.

## `anchor_window` exact necessary contract

Inputs: equal nonempty vectors `gradient`, `contact_pose`, `anchor_pose`,
`anchor_velocity`, strictly positive `acceleration_limits`, positive scalar
`window`, and nonnegative scalar `normal_speed_cap` (default zero).
Finite floats are frozen as exact binary64 values; `Fraction` is preserved.
The gradient must be nonzero. Malformed inputs raise `ValueError`.

For constant J define z=Jq, D=|J(q_anchor-q_contact)|,
V=|Jv_anchor|, B=sum_i |J_i| A_i, epsilon=`normal_speed_cap`, T=`window`.
If the event has |Jv_event|<=epsilon, duration 0<h<=T, and coordinate acceleration
bounds hold throughout, necessary conditions are

```
D <= epsilon*T + B*T^2/2
D <= (epsilon+V)*T/2 + B*T^2/4.
```

Proof: |z''|<=B. Bound |z'(t)| by epsilon+Bt throughout for the first inequality.
For the second, integrate this bound on the first half and V+B(h-t) on the second.
Both right sides are nondecreasing in h>=0. This argument needs no velocity sign
assumption, polynomial ansatz, jerk bound, or zero full joint velocity.

Return `certified_infeasible` iff min(right sides)-D<0, otherwise `unresolved`.
This is a **conditional fixed-pose/fixed-affine-normal family** exclusion, not a
Cartesian Jacobian or physical impossibility certificate. J is a frozen rounded
numerical derivative; exact Cartesian tangency need not obey |Jv|<=epsilon.
Changing the contact pose, held-onset pose/jets, normal, wrist assumptions or
coordinate acceleration limits changes the problem. Zero slack never certifies
feasibility. Large windows/speed caps can only yield unresolved, not accepted.

The saved exclusions use epsilon=1e-10 m/s. T is computed as the exact difference
between saved anchor time and the existing rounded permission-start timestamp
`float(anchor-attack_lead)`, NOT assumed equal to the decimal 0.03.

## What the local audit does / does not prove

- Hashes 811 source entries including repeated historical bindings; checks 44
  serialized overlays and 275 contiguous dyadic kinematic leaves.
- Exact-Fraction convex hulls/derivatives recheck certified leaves; negative exact
  midpoint margins recheck violation witnesses. No new interval classification
  or optimizer invocation. Coverage/source mismatch counts are explicit.
- Replays 1,048 native geometry sites on eight digit-kinematic survivors. Collision
  decisions are the existing native gate with unchanged 0.5 mm tolerance.
- Separately encloses actual composed polynomial curves at eight early times:
  strict positive raw pad penetration, key ownership and black-key exclusion.
  These are proxy key penetrations, **not** interval section-collision proofs,
  audible early notes, or all-time safety results.
- Checks copied endpoint jets and uses original base outside each digit support.
  No old duty certificate is automatically transferred to changed approach pieces.
- Exact independent timing replay, wide-window/speed-cap unresolved controls,
  and four invalid-input controls. Formula review is advisory, not acceptance.

Saved results remain immutable. Failure of this fixed-pose family directs future
work toward a coupled pose/wrist/contact-coordinate design; it does not authorize
relaxing attack permission, contact depth, acceleration or environment tolerances.
