# Tangential entry to a stopped held pose

Opt-in research modules:
- `blockout/rig/interval_tangent_landing.py`
- `blockout/rig/thumb_sample_jets.py`
- `lab/piano_tangent_landing_trial.py`
- `lab/piano_tangent_landing_replay.py`

These do not alter production motion, instrument geometry, limits or contact
permission. Unlike the preceding rest-start test, incoming coordinate velocity
may be nonzero. Only incoming pad vertical speed is bounded by `normal_speed`.
The final endpoint has all coordinate velocities zero. Wrist orientation is fixed.

## Necessary-condition theorem

Write pad height as `w_z + f(q)` with thumb angles `q` and frozen native Chain
constants. Let `J0 = df/dq(q0)`, and define

`L(t) = -(w_z(t)-w_z(0)) - J0*(q(t)-q0)`.

Normal entry tangency implies `|L'(0)| <= epsilon`. Final coordinate rest implies
`L'(T)=0`. Coordinate acceleration limits and the wrist vector acceleration limit
imply `|L''| <= M = A_root + sum(A_i*abs(J0_i))`. Therefore

`L(T) <= M*T*T/4 + epsilon*T/2`.

This follows by integrating the upper envelope
`min(epsilon+M*t, M*(T-t))`; the expression used above is a conservative upper
bound, including when the endpoint-speed allowance is large. It does not assume
zero incoming wrist or joint velocities. Terminal joint rest implies the endpoint
angle tube `abs(qT-q0) <= A_i*T*T/2`, clipped to native joint bounds. Omitting speed,
collision, self-intersection and contact-acceleration constraints enlarges this
family and is legitimate for exclusion only.

Actual downward pad displacement equals `L(T)+R(qT)` with
`R=f(q0)+J0*(qT-q0)-f(qT)`. The soft native thumb pad is a positive weighted average
of 36 sampled points; hence its height is at least the minimum sample height.
Taylor-expand each sample along the angle segment, using interval second-order
jets for its directional curvature. Cancel the sample's first-order term against
`J0*delta` before evaluating interval widths. The maximum one-sided sample
remainder bounds `R` from above. No equality to the lowest sample is assumed.

Held depth >=.8 and native hitpad `y <= .024 m` imply downward displacement >=
6.719999 mm under the native .010 m travel and .15 m key length. The calculation
uses the native constants and an explicit 1 nm nominal arithmetic allowance;
it does not shorten travel. Each covering endpoint cell is excluded only if
`required - linear_capacity - remainder_upper > 0`. A budget/depth/precision
survivor is `unresolved`, never feasible. Invalid/nonfinite inputs are rejected.

## Canonical result

`artifacts/realism/piano_tangent_landing_20261016_iteration40_followup_v3/`

- Actual 30 ms, normal entry speed allowance `1e-10 m/s`: 93 evaluated cells,
  47 excluded covering leaves, zero unresolved.
- Linear capacity upper bound: about 4.137225 mm.
- Independent 75-digit replay minimum positive exclusion margin: 8.184982 um.
- .1 m/s normal-speed diagnostic control: unresolved (10 covering survivors).
- 40 ms counterfactual control: unresolved (140 covering survivors).
- Neither control is an accepted feasible trajectory or permission change.

Replay:
`artifacts/realism/piano_tangent_landing_20261016_iteration40_followup_replay_v3/`.
170 excluded leaves, 637 covering nodes and 1,336 source bindings checked; zero
source mismatches, exclusion-sign failures or coverage gaps. Separate Rodrigues
matrix first/second derivatives reconstruct all pad sample jets. The independent
bounds are *not necessarily nested*: actual test had 23 nonnested upper bounds,
maximum excess 56.276 um, yet all independently retained strict exclusion. This
is recorded, not mislabeled as identical arithmetic. A first replay attempt
incorrectly required interval nesting and failed; it is not the canonical audit.

The scope is fixed entry posture/rotation and final coordinate rest, not all
normal-tangent strokes, all held poses with motion, or all piano performance.
No full-skin, roundoff, uncertainty, action dynamics or acoustics theorem follows.

## Moving-held diagnostic

`thumb_compensation.thumb_pad_jets` supplies vectorized native pad position,
velocity and acceleration. `lab/piano_thumb_compensation_trial.py` proposes cubic
angular approach and quadratic angular dwell, with exact native wrist
compensation of a quintic normal stroke. Dwell acceleration copies approach
terminal acceleration for a C2 seam. This is proposal machinery, not acceptance.

Three canonical proposals all have explicit joint violations. Saved proposal
replay reconstructs their angular polynomials and finite-site violation witnesses,
then compares vectorized jets with independent interval Jet2 point jets at entry
and at mixed high-rate candidate states. Solver success alone is not acceptance.
See the follow-up report for numeric findings and immutable evidence paths.
