# Shared-velocity preparation: measured rejection grades

## Decision

**Research result, not an accepted piano performance.** A new four-anchor C1
cubic proposal was measured on the six frozen seed families from the preceding
minimax experiment. It optimizes preparation and recovery together rather than
copying a hover pose until the attack. None of the six saved cubics satisfies the
unchanged joint dynamics, and none is clear at every native geometry sample.
The independent audit confirms that these are real failures of the saved
polynomials, not merely conservative speed-control-hull failures.

This narrows the next experiment: contact-preserving, acceleration-continuous
motion with more coordinated degrees of freedom, rather than more endpoint-speed
minimization under single-digit locks. It does **not** prove that the music,
physical rig, all single-digit trajectories, or even this nonlinear optimization
problem is globally infeasible.

## New method and fixed protocol

Implementation:

- `blockout/rig/hand_velocity_preparation.py`
- `lab/piano_velocity_preparation_trial.py`
- `lab/piano_velocity_preparation_audit.py`

Frozen parent: `artifacts/realism/piano_minimax_preparation_20261015/`.
New evidence: `artifacts/realism/piano_velocity_preparation_20261015/`.
The runner is an opt-in bounded experiment, not a default planner change.

Four anchors at the existing layers 3, 4, 5, 6 have times
1.578944, 1.6563119999999998, 1.6776280000000001, 1.7549960000000002 s.
They represent early preparation, late preparation, second attack, and held
recovery. Early and late poses are independently optimized. The two interior
velocities are shared between neighboring cubic segments; first and last
velocities are zero. The zero-velocity recovery pose is also proposed at existing
layer 7 (1.7576280000000002 s). No clock is moved.

Only the new digit varies. Wrist and other digit coordinates are bit-exact locks.
Anatomical position limits, key target bands, original 2 or 6 mm hover floors,
notes, source IDs, source times, finger ownership, and native hard gates are
unchanged. Source 15 (A4/pitch 69) hands off to source 16 (B4/pitch 71). The full
saved five-duty window and later candidates are retained.

Unchanged physical limits: 12 rad/s joint speed, 200 rad/s² joint acceleration,
1 m/s wrist speed, and 15 m/s² wrist acceleration. Wrist motion is zero in these
patches, so joint ratios below do not mix joint and wrist units.

For a segment of duration h and endpoint positions/velocities q0,v0,q1,v1, use
Bezier controls

```
B = [q0, q0+h*v0/3, q1-h*v1/3, q1]
D = 3*diff(B)/h
A = 2*diff(D)/h
```

Control position hulls must be within unchanged joint limits; an epigraph r
bounds every signed speed and acceleration control divided by its physical
limit. SLSQP minimizes r. **The epigraph is not constrained to be <=1.** Thus
`feasible=True` means numerical proposal-constraint feasibility, not physical
admission. Nonlinear key-target constraints are applied at anchors only. Native
contact/collision gates are deliberately separate, never replaced by the
optimizer's pad target constraints.

The runner conservatively preflights state/edge budgets, preserves all old
candidates, and replays all old unary and transition matrix prefixes exactly.
It appends proposals before the unchanged native endpoint and edge gates, not
as automatically admissible motion.

## Measurements

All six local optimizations converged (11–33 iterations). Their numerical
proposal constraints were feasible. Thirty poses were appended at layers
3/4/5/6/7; **11 passed unchanged native endpoint geometry**. Finite additions by
those layers were **4, 3, 2, 1, 1**. Total candidate states increased from 1,805
to 1,835; the replay has 192,712 adjacent candidate edges.

The audit reconstructs each Hermite cubic independently in the power basis. It
locates position extrema at derivative roots, speed extrema at acceleration
roots, and acceleration extrema at segment endpoints. These are analytic
float64 evaluations, not rigorous interval-roundoff certificates.

| Seed trial | Speed control-hull ratio | Actual cubic peak speed / 12 | Actual cubic peak acceleration / 200 | Failing native sample sites / 99 |
|---:|---:|---:|---:|---:|
| 0 | 0.8370761503 | 0.6536601841 | 1.2983292581 | 36 |
| 1 | 1.2428200278 | 1.0757971863 | 3.0121931908 | 32 |
| 2 | 1.1614231825 | 0.9860962785 | 1.8014008621 | 80 |
| 3 | 2.4252497085 | 1.7126248542 | 8.0235487436 | 75 |
| 4 | 1.4921211491 | 1.1898697858 | 2.4972613247 | 99 |
| 5 | 2.8028554418 | 1.9014277209 | 10.1493081732 | 43 |

Each patch has three segments sampled at 33 sites each, including duplicated
shared anchors. Therefore the aggregate **365 failures / 594 evaluations** is a
site-evaluation count, not a count of distinct times or statistical error rate.
A failed site is a concrete rejection; the unsampled intervals are not certified.
All six patches have at least one contact or collision rejection. Envelope
geometry is not full skin geometry.

### Finding 1: distinguish conservative suspicion from actual speed failure

Trial 2's speed-control hull ratio is 1.1614231825, but its actual polynomial
speed ratio is **0.9860962785**. Therefore a control-hull exceedance must be
labelled **not certified by this bound**, not automatically labelled actual
overspeed. The independent diagnostic labels distinguish these cases.

This cannot rescue the trial: its actual acceleration ratio is 1.8014008621 and
80 sampled sites fail geometry. For cubic segments acceleration is affine; the
largest absolute acceleration control is the actual segment maximum, unlike
the generally conservative quadratic speed hull.

### Finding 2: speed-safe preparation is still acceleration-unsafe

The best saved acceleration result is trial 0: actual peak speed
**7.8439222087 rad/s**, but actual peak acceleration **259.6658516182 rad/s²**.
That is 65.366% of the speed cap and 129.833% of the acceleration cap.
The independent power-basis computation reproduces the acceleration-control
ratio to numerical precision. This is a property of this saved candidate, not a
lower bound on every possible trajectory.

It also fails geometry: only layers 3 and 4 pass endpoint checks; the attack and
recovery have instrument-envelope collisions. C1 velocity continuity alone does
not imply a graceful motion. At the second internal join the largest recorded
coordinate acceleration jump is **405.0357879161 rad/s²**. An acceleration jump
precludes a globally bounded classical jerk; finite within-segment jerk numbers
must not hide the jump.

### Finding 3: endpoint-clear held recovery can fail inside the segment

Trial 3 is especially diagnostic. Its attack (layer 5) and recovery (layers 6/7)
pass native endpoint gates. Nevertheless, in its attack-to-recovery segment:

- **27 of the 31 interior sites** fail native geometry;
- **16 of the 31** have `source hold contact` rejection;
- at fraction **0.34375**, time **1.70422325 s**, source 16's pad is
  **1.5726453865 mm below the already-tolerated lowest hold surface**;
- at the midpoint it is **1.0038071840 mm below** that lowest allowed surface.

These depth excesses are measured relative to the existing full-depression
surface minus the unchanged 2 mm contact tolerance; they do not propose a new
tolerance. The existing held gate also checks footprint and hitpad location.
The audit records vertical deviations separately and does not attribute every
held failure exclusively to depth. The excess at the named site is sufficient
to demonstrate a vertical held-contact violation.

Thus preserving the source assignment and both endpoint contacts is not enough:
interpolated joint motion can leave the nonlinear contact manifold. Continuous
contact constraints, not only anchor targets, are needed for this proposal
family. Trial 3 also fails dynamics and has self-envelope failures at its hover
anchors; the isolated clear-endpoint segment is not a usable partial performance.

## Connected classifier outcome: no path improvement

All new proposals were scored by the unchanged native matrix and by the existing
position-bounded necessary-condition classifier. At centre 4 (layers 3→4→5):

- speed-compatible triples: **36**;
- average-acceleration-compatible: **4**;
- shared endpoint-velocity-compatible: **4**;
- position/velocity-compatible: **0**.

At centre 5: 18 speed-compatible triples, **0** average-acceleration-compatible.
The best average-acceleration ratio stays **1.1067556972**, unchanged from the
parent. The independent integrated-envelope/bisection implementation reproduced
every saved boundary count, all centre rejection counts, and the connected first
disconnection at **layer 5**. The production zero-derivative quintic matrix still
first fails at **layer 3**. No path, motion admission, or performance acceptance
was obtained.

The best centre-4 position witness remains the old lower-bound trap. These new
proposals did not remove it. Merely adding more candidates or observing solver
convergence is not the success criterion.

## Reproduction and actual verification

From `rig_realism`, using the existing Python environment:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:tests \
  ../mv_tools/.venv/bin/python -m unittest -q test_hand_potential

OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_velocity_preparation_trial \
  --frozen artifacts/realism/piano_minimax_preparation_20261015 \
  --out artifacts/realism/piano_velocity_preparation_REPLAY

OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_velocity_preparation_audit \
  --root artifacts/realism/piano_velocity_preparation_REPLAY \
  --out artifacts/realism/piano_velocity_preparation_REPLAY/INDEPENDENT_AUDIT.json
```

Output locations must be fresh. Actual run used the dated evidence directory
above. The pre-existing test entry point ran **20 tests, OK**. These tests cover
planner regressions, not the new optimizer's scientific correctness. No new
unit tests are claimed as proof. Research runner job 988 and independent audit
job 989 exited 0; their artifacts, not exit alone, provide the measurements.
The audit imports neither the new optimizer/control helper nor the production
continuity inverse. It independently reconstructs polynomials, samples native
geometry, checks exact nonmoving locks, roles/active assignments, old pose/cost
prefixes, and input hashes. Native FK and geometry gates are necessarily shared
with the system under study; this is not an independent skin implementation.

Initial runner job 987 failed before optimization because a reused frozen loader
expected the absent `native_solves` summary field. The dedicated frozen reader
now counts fresh donor IK solves as zero and does not depend on parent summary
counter names. There was no result from that failed attempt. A speculative
skeptic subagent timed out without an answer; no review approval is claimed.

`CHECKPOINT.json` inventories local evidence and hashes. It is **not** the host's
canonical checkpoint or a performance acceptance certificate. No acceptance
command is bound to this loop. The optional settlement manifest is a worker
reporting claim only; the host deposit command was not invoked.

## Next necessary experiment and non-claims

Use these rejection grades to guide a contact-preserving coordinated solve over
both neighbors: shared position/velocity/**acceleration**, explicit held-pad
constraints inside the intervals, and the unchanged dynamics/collision gates.
A bounded additional wrist or neighboring-digit degree of freedom may help but
must be measured with wrist dynamics separately, not bought by weakening locks
silently. Do not repeat this six-seed single-digit C1 family unchanged.

There is no calibrated perceptual grace classifier or learned perfect grade yet.
No full-skin, interhand, arm, audio/MIDI error-rate, rendered naturalness, or
all-time collision certificate was produced. Scores/labels are physical
rejection diagnostics, not probabilities, artistic grades, or a promise of
error-free playing. No defaults, production admission rules, model assets, notes,
timing, physical limits, or existing research evidence were altered.
