# C2 coordinated-contact preparation — measured research results

Date: 2026-10-15. Loop iteration 10. This is an opt-in numerical experiment on a
single right-hand handoff, **not a successful piano performance**, a production
planner change, or a trained/perceptually validated grace classifier.

## New finding

A coordinated wrist + two-finger quintic patch removes the previous local
speed/acceleration obstruction and the sampled held-contact losses **without
changing source timing, ownership, anatomical bounds, or physical limits**.
But its motion fails instrument collision and transports idle fingers into
unowned notes. Therefore coordination must include world-space clearance for
idle fingers; simply locking their joint angles is insufficient.

Independent replay of the saved final patch measured:

| Quantity | Measured result |
|---|---:|
| Window / anchors | 1.578944, 1.656312, 1.677628, 1.754996 seconds |
| Immutable sources / notes | 15: pitch 69; 16: pitch 71 |
| Moving coordinates | 3 wrist translations + 4 old-digit + 4 new-digit joints |
| Locked coordinates | remaining 12 finger coordinates, bit-exact |
| Peak scalar joint-speed utilization | 0.508307232005 |
| Peak scalar joint-acceleration utilization | 0.535029731442 |
| Peak Euclidean wrist-speed utilization | 0.206750322107 |
| Peak Euclidean wrist-acceleration utilization | 0.535029731573 |
| All-time polynomial position margin | 0 radians at a locked limit; no excursion beyond it |
| Held-contact failures, 1025 sites × 3 segments | **0 / 3075** |
| Minimum sampled held-contact z margin | **0.000091691954937 m** (0.091692 mm) |
| Native instrument-collision failures | **3075 / 3075** |
| Unintended-depression gate failures | 0, 511, 1025 by segment |
| Position / velocity / acceleration join residuals | ≤ 5.56e-17 / 1.34e-15 / 1.14e-13 |
| Join jerk jumps | 8526.722899 and 30119.894808 rad/s³ (largest coordinate) |
| Peak scalar joint jerk | 30119.894808 rad/s³; no acceptance cap exists |

Utilizations are measured against unchanged limits: joint 12 rad/s and 200
rad/s²; wrist vector 1 m/s and 15 m/s². Polynomial extrema use float64 power-basis
root calculations, not rigorous interval arithmetic. Finite geometry sampling
cannot prove all-time contact/collision safety. Duplicate anchor sites count in
3075; samples are evaluations, not statistically independent trials.

## Method and scope

New opt-in implementation: `blockout/rig/hand_c2_preparation.py`.
`quintic_controls` converts shared anchor q/v/a to degree-5 Bernstein controls
and physical-time derivatives. End velocity and acceleration are zero; the two
internal velocity and acceleration vectors are shared between neighbors.
This makes q, qdot and qddot continuous by construction. Jerk can jump; C2 does
not establish a perceptual grace grade or a declared jerk limit.

`contact_c2_patch` optimizes an **uncapped** utilization epigraph with SLSQP.
It never adds poses to the production graph and never claims admission. Nine
contact collocations per segment, a 0.1 mm vertical contact inset, the unchanged
2 mm pre-attack hover, the original attack depth, and the left held-contact
limit at handoff are included. Convex Bernstein bounds cover all-time positions,
scalar speed/acceleration, and Euclidean wrist derivative vectors. Full native
capsule/key-envelope collision constraints are not inside this optimizer;
unchanged native gates are measured by a separate audit.

The saved coordinated v3 patch reached 180 iterations (~125.56 seconds), with
minimum scaled constraint residual -2.70056e-8. `optimizer_success=false` and
`proposal_constraints_feasible=false` remain saved and are **not overridden**.
The conservative proposal flag also remains false because it requires solver
success. The independent polynomial analysis establishes measured dynamics of
this saved iterate despite the nonconvergence; it does not establish a global
optimum or a solved contact/collision problem.

## Ablation and a failed first proposal

Two bounded scopes were measured with the same frozen seed and clock:

| Scope/version | Solver | Peak scalar speed | Peak scalar accel | Held-contact outcome |
|---|---|---:|---:|---|
| Single digit v2: 5 contact fractions, no inset | converged | 0.6451733682 | **1.2425327156** | 99 failures / 771 sites |
| Coordinated v2: same 5 fractions | line-search stopped | 0.4929640833 | 0.5188928153 | 74 failures / 771 sites |
| Single digit v3: 9 fractions, inset, closed handoff | iteration limit | 0.5545142715 | **1.6311054885** | 211 failures / 771 sites |
| Coordinated v3: same strengthened constraints | iteration limit | 0.5083072320 | 0.5350297314 | **0 failures / 3075 sites** |

These are saved iterates from local nonconvex optimization, **not a proof that
all single-digit paths are impossible**. No paired statistical claim is made.
The v3 changes combine denser collocation, an inset, the closed held endpoint,
and Euclidean wrist bounds: the experiment does not isolate which one alone
removed the off-grid loss. In v2, max scalar wrist acceleration was 0.5189 while
Euclidean wrist acceleration was 0.7339991310; omitting the vector grade would
understate physical utilization, even though that patch did not exceed the
vector limit. The v3 experiment enforces and independently audits both.

The v2 coordinated minimum contact z margin was -0.643980 mm in the short attack
segment; v3 minimum is +0.107650 mm there. In recovery it changed from -0.017236
mm to +0.091692 mm. All three v3 segments still fail instrument collision at
every sampled site. Their maximum native envelope residuals are 0.04750268,
0.05538498, and 0.07010129; these are weighted residuals, **not metre penetrations**.

## Decisive world-space idle-finger witness

`lab/piano_c2_idle_transport_witness.py` independently evaluates forward
kinematics at all four anchors. The thumb and digits 3/4 are not assigned the
two duties. Their joint coordinates remain exactly unchanged. For each idle
pad, its world displacement equals wrist translation to numerical error below
2.78e-17 m, as expected with a fixed root rotation and fixed finger angles.

Across anchors the wrist moves about 4.031 mm vertically and 1.207 mm in y.
At the attack anchor:

* Digit 3 is over **pitch 72** and lies **1.790546 mm below its half-depth surface**.
* Digit 4 is over **pitch 74** and lies **1.985691 mm below its half-depth surface**.

Neither pitch is owned by either active source. In recovery all 1025 samples
show both digits below their unowned half-depth surfaces. The native rejection
list emits only one aggregate `unintended key depression` reason at each time;
the new diagnostic also preserves individual digit/pitch identities so this
cannot be mistaken for a timing or held-contact failure. These observations
explain one mechanism of rejection, **not every capsule-envelope collision**.

## Verification and provenance

Existing project regression entry point was run after the first implementation:

```sh
cd rig_realism
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:tests \
  ../mv_tools/.venv/bin/python -m unittest -q test_hand_potential
```

Result: 20 tests, OK. These existing tests cover prior planning behavior, not a
new trajectory certificate. No new tests were invented as performance evidence.

Actual candidate generation and independent audit:

```sh
cd rig_realism
export HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.
../mv_tools/.venv/bin/python -m lab.piano_c2_preparation_trial \
  --out artifacts/realism/piano_c2_preparation_20261015_coordinated_v3 \
  --max-iterations 180
../mv_tools/.venv/bin/python -m lab.piano_c2_preparation_audit \
  artifacts/realism/piano_c2_preparation_20261015_coordinated_v3 \
  --samples 1025 --audit-name FINAL_AUDIT.json
../mv_tools/.venv/bin/python -m lab.piano_c2_idle_transport_witness \
  artifacts/realism/piano_c2_preparation_20261015_coordinated_v3
```

Generation refuses an existing output directory. Replay does not import the
proposal module or invoke IK/SLSQP. It reconstructs each quintic by solving an
endpoint linear system, independently recovers Bernstein controls, computes
power-basis extrema (including stationary points of squared wrist norms), and
runs native geometry on a much finer grid than optimizer collocation. It checks
exact timing, source roles, locked coordinates, and input SHA-256 hashes.

Completed experiments and evidence:

* `artifacts/realism/piano_c2_preparation_20261015_coordinated_v3/`: protocol,
  q/v/a patch, result, dense audit, final replay, idle transport witness, checkpoint.
* `.../piano_c2_preparation_20261015_ablation_v3/`: strengthened single-digit ablation.
* `.../piano_c2_preparation_20261015_coordinated_v2/` and `...ablation_v2/`:
  earlier measured comparison, retained unchanged.
* `.../piano_c2_preparation_source_v2/`: original v2 sources for hash-matched replay
  after the strengthened source revision. V2 replay names the explicit snapshot;
  it does not silently ignore a hash mismatch.

Failure accounting: initial processes 990/991 failed before optimization because
the older minimax frozen loader expected a `native_solves` field absent from the
velocity result schema. Switched the new runner to the existing velocity loader;
fresh 992/993 completed. Audit harness attempts 998/999/1000 failed due to a
missing CLI option, incomplete variable renaming, and absolute-versus-relative
snapshot lookup respectively; corrected 1002 completed and reproduced hashes,
vector extrema and ablation. These failed attempts are not physical infeasibility
measurements and are not counted as verified candidates. Final production source
and earlier iteration reports/artifacts were not modified.

## Grades and next action

Keep independent, non-compensating grades: solver convergence; contact sampling;
polynomial joint dynamics; polynomial wrist-vector dynamics; native instrument
clearance; self-clearance; ownership/unintended notes; derivative regularity;
and unvalidated skin/interhand/arm/perceptual evidence. A good dynamics grade
must never cancel a collision or unowned-note rejection.

Next necessary optimization: release the idle-finger angle locks only inside
an explicit coordinated-clearance proposal, lift/retract idle pads while keeping
both held-finger contact duties, and collocate native capsule/key envelope
constraints alongside contact. Preserve source timing, old candidates/costs,
ownership, and limits. Only after passing native geometry should whole-window
connectivity, full skin/interhand/arm checks, and calibrated grace/jerk studies
be considered. No error-free/graceful-playing acceptance is claimed here.
