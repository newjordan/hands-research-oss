# Joint-minimax preparation: better speed grades expose a joint-limit trap

## Measured result

Added an opt-in local optimizer that **jointly varies the next finger's hover
and contact coordinates**, rather than independently solving two Cartesian pad
targets. It minimizes the largest speed-normalized joint excursion. The wrist,
held finger and all other digits are bit-exact locks. Notes, timing, anatomical
limits, existing candidates, ownership rules and native hard gates are unchanged.

This materially improves the second-attack endpoint-speed grade, but **does not
produce an accepted motion**. The best fully endpoint-admitted new pair needs
6.1425013 rad/s instead of the 12 rad/s limit: utilization **0.5118751**. Its
necessary shared-velocity test passes; its anatomical position/velocity test
fails. The optimizer places one middle-finger coordinate exactly at its lower
bound, where an interior-time differentiable in-bounds trajectory must have zero
velocity. The attack demands at least **4.0109013 rad/s** at that anchor.

This separates two previously conflated problems:

1. The old independently targeted IK family unnecessarily consumed endpoint-speed
   budget; speed-compatible shared shapes do exist in the same bounded geometry.
2. Minimizing endpoint excursion alone can find a **joint-limit trap**, not smooth
   through-motion. Velocity viability must constrain proposal generation, not just
   reject poses afterward.

Authoritative artifacts: `artifacts/realism/piano_minimax_preparation_20261015/`.
The frozen parent is `piano_pair_preparation_20261015_v2`, not the incomplete
first paired run.

## Implementation

- `blockout/rig/hand_minimax_preparation.py`: finite-iteration SLSQP epigraph
  minimization over only the new digit's two endpoint coordinate vectors.
- `lab/piano_minimax_preparation_trial.py`: exact saved-pose/role restoration,
  six existing seed families, additive candidates, unchanged native solve,
  necessary continuity classification and frozen-matrix equality checks.
- `lab/piano_minimax_preparation_audit.py`: no optimizer import or IK solve;
  independent endpoint FK, immutable-prefix/role/cost checks, integrated-envelope
  bisection replay and explicit anatomical-limit obstruction calculation.

For each moving coordinate j, the objective bounds
`abs(q_contact[j] - q_hover[j]) / (speed_limit[j] * duration)` by an epigraph
variable and minimizes that variable. This is a local numerical optimizer, **not
a global optimality proof**. The new digit stays in its unchanged joint bounds.
Both pads stay inside the same key/hitpad target; hover retains the originally
requested 2 or 6 mm clearance above the undeformed key. Contact targets the
existing 0.9 depth, with a 0.01 mm numerical band; hover has a 0.02 mm band above
its floor. These are proposal constraints, not replacement admission gates.
Optimizer convergence and numerical feasibility are recorded separately from
native endpoint admission. Hover audit tolerance is 1e-10 m, not a physical
clearance relaxation.

The library does not mutate the graph. The experiment appends hover copies to
layers 3 and 4 and contact to layer 5. All original candidates remain a prefix;
all old unary and transition matrix entries are reproduced exactly, including
infinities. No production planner defaults or source/model files changed.

## Controlled experiment

Original right-hand Burgmüller five-note window, hand scale `.7284`, same 17 time
layers and physical limits: joint speed 12 rad/s and acceleration 200 rad/s²;
wrist speed 1 m/s and acceleration 15 m/s². Selected handoff is source 15, MIDI
69, to source 16, MIDI 71. Layers 4→5 retain **21.316 ms** of original time.

The six starts are the earlier paired family's three successful hover/contact
seed requests, each at two original clearance heights. No broader seed or
parameter sweep was performed.

| Seed request | Digits, zero-based | Hover | Initial pair speed utilization | Optimized utilization | Both endpoints admitted? |
|---|---|---:|---:|---:|---|
| 0 | 1→2 | 2 mm | 1.8811794 | **0.5118751** | yes |
| 0 | 1→2 | 6 mm | 3.0806673 | 0.8402251 | no: contact instrument envelope |
| 6 | 1→2 | 2 mm | 1.5458204 | 0.9240761 | no: hover self envelope |
| 6 | 1→2 | 6 mm | 2.6432255 | 1.2982124 | no: hover self envelope |
| 21 | 2→3 | 2 mm | 2.8631352 | 0.9808097 | no: self envelope |
| 21 | 2→3 | 6 mm | 3.6827932 | 1.5973383 | no: contact self envelope |

All six optimizations converged within 120 iterations (individual termination
counts are saved); all six passed the optimizer's own feasibility checks.
**18 appended poses, 9 admitted by unchanged native endpoint gates**: three
admitted in each of layers 3, 4 and 5. Passing an optimizer constraint is plainly
not enough to pass the hand/instrument geometry classifier.

Measured runner elapsed time was **11.894 s**. Its `geometry_evaluations=1866`
counts constraint-function FK evaluations, not all geometry work: it excludes
one final hover diagnostic FK per trial and the separate matrix/admission work.
There is no claim of a total-FK or wall-clock performance benchmark.

### Speed grades with the endpoint gates applied

Across **all** finite states, layer 4→5 speed-compatible pairs increased **1→2**.
The old total was not zero: it already included a contact-preparation→original
pair. Within the newly added family, the compatible count is **0→1**; likewise,
one previously unavailable compatible pair enters a newly added attack state.
The best all-family utilization improves **0.9615923→0.5118751**.

The earlier paired family's own best new/new utilization was 1.5458204. It is a
different baseline from the all-family minimum and should not be conflated with
it. The new best pair's speed-only minimum duration is **10.91113 ms**. This is
not an acceleration-aware minimum duration or a claim that the 21.316 ms attack
can actually be executed.

### New obstruction: endpoint speed and shared velocity pass, position fails

For centre layer 4, there are five endpoint-speed-compatible triples. Two pass
both average-acceleration and speed-capped shared-velocity necessary conditions.
**Neither passes anatomical position/velocity viability.**

Best recorded triple is state indices `[103, 102, 127]` at layers `[3, 4, 5]`:

- Coordinate 11, the first coordinate of moving middle digit 2, is
  **-0.18456950172667838 rad**, exactly its lower bound at layer 4.
- The hover is copied unchanged at layers 3 and 4: incoming secant is zero.
- Incoming scalar endpoint velocity interval: approximately
  `[-7.7368, 7.7368] rad/s`.
- Outgoing contact displacement requires at least
  **4.010901258924835 rad/s** at layer 4 with the unchanged acceleration limit.
- Incoming/outgoing velocity projections therefore overlap, but joint-position
  viability at an interior lower-bound point allows **only zero velocity**.
- Integrating backward from the required positive velocity, even at maximum
  braking, forces at least **0.04021832227211206 rad** below the joint limit.
  The corresponding 20.0545 ms braking interval fits inside the 77.368 ms incoming
  segment, so this is a real local contradiction, not an extrapolation beyond
  the measured interval.

The independent audit reproduced this obstruction without the optimizer or the
production continuity inverse. It also reproduced all 16 boundary counts and
all 15 centres' necessary-condition rejection counts using the pre-existing
integrated-envelope bisection implementation. Connected reachable-pair counts
through centres 1–4 are **1781, 152, 120, 0**. Connected necessary continuity still
first disconnects at **layer 5**. The unchanged production rest-to-rest quintic
planner still first disconnects at **layer 3**.

## Verification and reproduction

Logical review before the unit run covered: non-moving bit-exact locks, unchanged
bounds, numerical feasibility distinct from hard admission, optimizer failure
retention, additive candidate prefixes, resource preflight, empty seed handling,
fresh-output refusal and hash stability. The research runner intentionally
restores saved coordinates rather than rerunning donor IK; this is stated in its
protocol. It verifies all prior numeric costs on the actual unchanged native
solver. No claim that restoration is fresh donor-IK replay.

Smallest relevant pre-existing entry point, after implementation:

```sh
cd rig_realism
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:tests \
  ../mv_tools/.venv/bin/python -m unittest -q test_hand_potential
```

**20 existing tests passed**, exit 0. These test existing matrix contracts, not
local optimizer global optimality or physical performance. No broader build or
new synthetic unit-test suite was stacked onto that result.

Completed experiment, process 985, exit 0:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_minimax_preparation_trial \
  --frozen artifacts/realism/piano_pair_preparation_20261015_v2 \
  --out artifacts/realism/piano_minimax_preparation_20261015
```

Independent read-only measurement audit, process 986, exit 0:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_minimax_preparation_audit \
  --root artifacts/realism/piano_minimax_preparation_20261015 \
  --out artifacts/realism/piano_minimax_preparation_20261015/INDEPENDENT.json
```

Both commands require fresh output names on repetition; do not overwrite these
artifacts. The audit checks saved results and reads native geometry; it does not
construct or certify a continuous physical trajectory.

A preliminary ad-hoc print inspection incorrectly requested a `phase` field from
new provenance records and raised `KeyError` after printing the centre-4 witness.
The corrected inspection uses the actual `layer` fields. This was not an
experiment or verifier failure and no missing measurement is inferred from it.
Earlier failed paired process 982 and its artifacts were retained unchanged;
the corrected paired v2 parent is explicitly selected here.

## Scope and next necessary action

`performance_accepted`, `continuous_geometry_certified`, `full_skin_checked`,
`interhand_checked`, `arm_checked`, and `naturalness_validated` remain false.
No output performance, audio or visual grace certificate is emitted. Contact
roles and source timing remain as in the parent adapter; this does not establish
independent physical key-action timing validation.

The next proposal must include **velocity-aware position viability and both
neighbors**, not only endpoint-speed minimax. For the measured trapped coordinate,
4.0109 rad/s requires at least 0.0402183 rad of incoming lower-limit room; merely
adding aesthetic weight or duplicating this bound-saturating pose cannot help.
Require a nonzero room/velocity-consistent candidate and a connected predecessor,
then synthesize a trajectory under unchanged contact, acceleration and geometry
gates. The centre-5 successor also has zero average-acceleration-compatible
triples in this experiment, so arrival-only repairs are not sufficient.

No canonical loop acceptance command is bound. The accompanying `CHECKPOINT.json`
is a local measurement receipt, not canonical acceptance or a host deposit.
