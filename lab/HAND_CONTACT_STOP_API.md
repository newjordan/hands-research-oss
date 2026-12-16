# Contact-stop repair exclusion (opt-in research)

Implementation: `blockout/rig/contact_stop.py`.
Trial: `lab/piano_contact_stop_trial.py`.
Separate exact receipt replay: `lab/piano_contact_stop_audit.py`.
No production planner, renderer, motion, or saved candidate is modified.

## Why a separate classifier?

The preceding clipping-boundary study found transverse zero-depth acquisitions.
Clamping a transverse raw depth to `[0,1]` produces a continuous but non-C1
key-depth proxy. Smoothing joint jerk did not remove that clipping kink. A scalar
time warp that stops at the exact contact root is a mathematically possible
C2 repair mechanism, but its acceleration cost cannot be ignored.

## Necessary stop-window theorem

Call `stop_window(start, end, left_velocity, right_velocity, acceleration,
event_bracket, coordinates=None)`. All inputs are frozen binary64 values, integer
values, or exact Fractions; arithmetic and the decision use `Fraction`.

Assume selected physical coordinate velocities are Lipschitz with constants
`A_j > 0`, the endpoint velocities and times are preserved, and every selected
coordinate has zero velocity at some common event time `r`. Then necessarily:

```
start + abs(left_velocity[j])/A_j <= r
r <= end - abs(right_velocity[j])/A_j
```

Intersect the intervals for **all** selected coordinates and the declared closed
repaired-event bracket. An empty intersection is `certified_infeasible` for this
declared family. A nonempty intersection, including equality or zero endpoint
velocities, is always `unresolved`. This is not a motion feasibility certificate.

The regularity requirement means absolutely continuous velocity with bounded
acceleration almost everywhere. C1 position with bounded acceleration merely
almost everywhere, without absolute continuity, is insufficient. The certificate
is rational arithmetic on frozen inputs, not native floating-point execution
certification. Each numerical output carries its exact rational string and an
outward display pair. Derived outputs too large for finite binary64 display raise
`ValueError`; inputs with invalid shapes, nonfinite values, Boolean scalars,
nonpositive limits, or unordered/out-of-support brackets fail closed.

### Essential scope restrictions

* An old root bracket constrains a repaired motion **only if** preserving that
  bracket is a repair requirement. Trial rows distinguish `fixed_event` from
  `event_anywhere_in_support` explicitly.
* Whole-hand scalar retiming with zero warp derivative stops all coordinates.
  Finger-only scalar retiming stops that finger's coordinates; wrist and other
  fingers need not stop. The trial grades both separately.
* Zero **normal pad velocity** does not require every joint velocity to vanish.
  This theorem cannot exclude a joint-space repair that cancels normal velocity
  while retaining tangential movement, or a compliant physical key model.
* Surviving windows have not passed position/displacement reachability, speed,
  contact, ownership, environment, duty, interhand, acoustic, uncertainty, or grace
  checks. Expanding a support changes more of the motion; no old grade transfers.

## Conditional exact-root C2 construction

`flat_contact_map(x)` returns `f, f', f'', f'''` for `x in [-1,1]`, where

```
f(x) = 3*x**3 - 3*x**5 + x**7
f'(x) = x**2 * (7*(x**2 - 15/14)**2 + 27/28)
```

For `h > 0` and the **exact** transverse root `r`, define
`phi(t)=r+h*f((t-r)/h)` inside `[r-h,r+h]` and `phi(t)=t` outside.
It is strictly increasing, has identity position/velocity/acceleration jets at
its patch endpoints, and satisfies `phi'(r)=phi''(r)=0`.

For an original sufficiently smooth raw depth `D` with `D(r)=0`, `D'(r)>0`, and a
positive smooth lever, `D(phi(t))` crosses cubically. Its clamped depth is C2 at
contact, generally not C3. The composed hand path is C2. Jerk generally jumps
both at contact in the clamped key proxy and at the patch joins. This does not
establish perceptual grace, a physical key/hammer action, or an acoustic onset.

The physical chain rule is

```
q_new''(t) = q_old''(phi(t))*phi'(t)**2 + q_old'(phi(t))*phi''(t)
```

The second term grows as `1/h`. The trial evaluates it at two diagnostic sites
using the **midpoint** of a saved root bracket. That rounded root is not the
exact root; the diagnostics do not certify C2 clipping repair or robustness over
the root bracket. No warped trajectory is exported, refitted to quintics, or
promoted. The original interval source proofs are hash-bound but not rerun.

## Reproduce iteration 34

From `rig_realism/`, using the existing virtualenv:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=.:tests \
  ../mv_tools/.venv/bin/python -m unittest -v \
  test_contact_stop test_interval_contact_duty_coverage

HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_contact_stop_trial \
  --boundary-bundle artifacts/realism/piano_key_boundary_20261016_iteration33_baseline_v2 \
  --boundary-bundle artifacts/realism/piano_key_boundary_20261016_iteration33_smoothed_v2 \
  --out artifacts/realism/CHOOSE_A_FRESH_OUTPUT_DIRECTORY

HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_contact_stop_audit \
  --bundle artifacts/realism/CHOOSE_A_FRESH_OUTPUT_DIRECTORY
```

The saved bundle is `artifacts/realism/piano_contact_stop_20261016_iteration34_v1/`.
Do not overwrite it. Audit output is exclusive-create. The replay checks exact
rational calculations, outward displays, endpoint bindings, full support/mode/
policy enumeration, duplicate/missing rows, aggregate counts and fail-closed
flags. It shares the native graph/protocol loader, is not an independently
formalized theorem proof, and does not audit the floating warp diagnostic by
interval arithmetic.
