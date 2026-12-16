# Rest-start endpoint braking grade (research only)

`blockout.rig.endpoint_braking.rest_endpoint_future` is an exact-rational
necessary-condition classifier, not a constructive motion solver. It never
returns feasible. No production limits, key permission, score or default motion
are changed.

## Predicate and derivation

The coordinate starts at q0 with zero velocity, reaches q1 at time T, and must
remain inside [lower,upper] for H additional seconds. The endpoint velocity is
free, but acceleration magnitude is at most A throughout. Speeds, coupling and
jerk are omitted: this enlarges the possible family and cannot invalidate a
strict exclusion. All finite binary64 inputs are interpreted as exact rationals.

Let D=abs(q1-q0) and s be terminal velocity directed toward q1. Integrating the
intersection of the two acceleration cones gives

    D <= A*T*T/4 + s*T/2 - s*s/(4*A)
      <= A*T*T/4 + s*T/2.

Thus s >= b=2*D/T-A*T/2. Set h=min(H,max(0,b/A)). Maximum braking still requires
at least b*h-A*h*h/2 additional displacement toward the limit. If remaining room
minus this displacement is strictly negative, return `certified_infeasible`.
Otherwise return `unresolved`. Equality is not an exclusion. Zero displacement,
zero future duration and a nonpositive b are handled without a false negative
margin. Invalid endpoints, rates and times raise ValueError.

## Saved endpoint finding

`lab.piano_endpoint_braking_trial` reads the immutable free-terminal proposal from
`artifacts/realism/piano_stroke_reach_20261016_iteration40_v3/PROPOSALS.json`.
It measures the unchanged note-15 duty horizon (98.684 ms) and separately
recomputes a stronger terminal-velocity lower bound with 80-digit Decimal:

    s >= A*T - sqrt(2*A*(A*T*T-2*D)).

This supplemental calculation checks every exact negative result independently;
it is not a directed-roundoff proof of the square root. The classifier's actual
exclusions use Fraction only.

For this particular saved endpoint, coordinates 3 and 6 are excluded:

- Coordinate 3 reaches its upper limit but necessarily has at least
  0.0973175144558 rad/s outward velocity. At 0.486587572279 ms into the future,
  even maximal braking exceeds the limit by at least 0.0000236767465496 rad.
- Coordinate 6 has only 0.00409575419078 rad remaining above its lower limit,
  while its necessary directional terminal velocity is at least
  2.99999999999996 rad/s. At 15 ms into the held duty, even maximal braking
  exceeds the limit by at least 0.0184042458092 rad.

These exclude every rest-start bounded-acceleration trajectory to THIS saved
endpoint that continues safely over the duty. They do NOT exclude all free-terminal
endpoints, nonzero initial velocities, different entry poses or changing wrist
rotations. A static native endpoint with no geometry diagnostics is not a
continuable performance.

## Evidence and scope

Measurement: `artifacts/realism/piano_endpoint_braking_20261016_iteration40_v1/RESULT.json`.
The file binds the helper, measurement script and original bundle, and checks
325 original live source digests before writing. No new synthetic test is used
as proof. The independent Decimal computation and the exact inequalities are
the direct new evidence; the existing native-joint-path regression is only
regression evidence. Force/contact dynamics, full approach/held/release geometry,
inter-hand/self motion, physical calibration and acoustic performance remain open.
