# Hand anchor-continuity classifiers — measured results, 2026-10-15

## New result

The contact-preparation graph's newly speed-feasible attack at **layer 4→5 is not
repairable by changing only the smoothing curve on its current neighboring
poses**. This is stronger than the previous rest-to-rest quintic failure:

1. There is exactly one statically admitted, ownership-compatible speed-possible
   pair, **layer 4 state 80 → layer 5 state 16**.
2. It has exactly one speed-possible predecessor, **layer 3 state 81**.
3. Those three poses require at least **233.85974945 rad/s²** in native coordinate
   12, `finger3-1 flex`, against the unchanged **200 rad/s²** limit. This lower
   bound holds for every continuously differentiable interpolant with bounded
   acceleration, including curves with nonzero anchor velocities.
4. State 16 at layer 5 has **no speed-possible successor** at layer 6. The best
   held-compatible statically admitted successor still needs a speed ratio of
   **1.193044087**. The 133 speed-possible pairs elsewhere on boundary 5→6 do
   not continue the sole 4→5 pair.

Thus a speed-possible isolated edge was a useful coverage improvement, not a
playable local phrase. New neighboring poses—not just a new easing function—are
necessary at this attack and recovery in the frozen candidate graph. This is
not an impossibility claim about human playing or every possible fingering.

## Classifier and preservation contract

Added `blockout/rig/hand_continuity.py`, exposing `classify_continuity`.
It distinguishes:

- `speed_disconnected`: no compatible triple has both interval average speeds
  within limits;
- `acceleration_disconnected`: adjacent speed-compatible edges exist, but all
  fail a necessary shared-anchor acceleration condition;
- `necessary_conditions_pass`: at least one local triple survives. **This is
  not transition admission, a smooth-curve certificate, or a grace grade.**

A pair-state dynamic program prevents unrelated locally passing triples from
being presented as a connected passage. The returned `necessary_condition_path`
is a necessary-condition witness only; production transition costs and all
existing admission gates remain untouched.

The classifier reuses finite saved unary masks, revalidates the existing source,
anatomical and structural constraints, preserves continuing held-note ownership,
checks component and Euclidean wrist limits, and rejects resource excess without
silently pruning. Saved positive infinities never become admissible due to a
soft score. It assumes neither zero velocity nor zero acceleration at anchors.

No notes, timings, finger-ownership rules, physical limits or old costs were
changed. No learned model was trained or claimed.

## Interpolant-independent mathematical test

For three fixed poses q0,q1,q2 at times t0<t1<t2, let

```
h0 = t1-t0; h1 = t2-t1
s0 = (q1-q0)/h0; s1 = (q2-q1)/h1
rho[k] = abs(s1[k]-s0[k]) / (A[k]*(h0+h1)/2)
```

If velocity is continuous and acceleration is bounded by A, each average
velocity differs from velocity at the middle anchor by at most A*h/2. Therefore
`rho[k] <= 1` is necessary. The identical integral argument with the Euclidean
norm provides the wrist condition. The bound is sharp for constant acceleration
and nonuniform anchor clocks, but is not sufficient for joint-limit-respecting,
contact-preserving multi-coordinate motion. A ratio above one is a rejection;
a ratio at or below one is not a performance pass.

### Concrete shared-velocity obstruction

The only speed-possible triple is:

| Layer | Time (s) | State | Name |
|---|---:|---:|---|
| 3 | 1.578944 | 81 | `contact-prep:3:5:16:0.002` |
| 4 | 1.656312 | 80 | `contact-prep:4:5:16:0.002` |
| 5 | 1.677628 | 16 | `1.6776280000000001:16` |

In `finger3-1 flex`:

- Incoming interval: **77.368 ms**; average velocity **0 rad/s**.
- Outgoing interval: **21.316 ms**; average velocity **11.5391077575 rad/s**.
- Acceleration-bound incoming anchor-velocity interval:
  **[-7.7368, 7.7368] rad/s**.
- Acceleration-bound outgoing interval:
  **[9.4075077575, 13.6707077575] rad/s**.
- These intervals do not overlap: the acceleration lower bound is
  **233.85974945 rad/s²**, ratio **1.169298747**.
- Coordinate 14, `finger3-3 flex`, independently needs
  **232.12232644 rad/s²**, also over its 200 rad/s² limit.

The incoming average of zero does **not** assume the hand rests throughout that
interval. It allows arbitrary legal velocity excursions returning to that pose;
the bounded-acceleration integral argument still rules out this transition.

### Stronger independent scalar interval witness

`lab/piano_anchor_velocity_witness.py` independently scans the frozen candidates
and masks; it does not import the new continuity module. It checks the sole pair,
all predecessor/successor candidates and its shared scalar velocity interval.

Accounting also for the **12 rad/s speed cap**, the exact possible scalar anchor
intervals are:

- incoming: **[-7.7368, 7.7368] rad/s**;
- outgoing: **[10.0176398873, 12] rad/s**;
- separation: **2.2808398873 rad/s**.

These are exact only for one scalar velocity with the opposite endpoint velocity
free, ignoring position bounds, other coordinates and geometry. Their disjointness
is still enough to reject the full motion. They cannot be used to admit motion.
For a specified final velocity w, the largest interval average is the integral of
`min(V, w + A*(h-t))` divided by h; inversion and reflection produce the bounds.
Time reversal gives the same intervals for an initial velocity.

## Whole-graph measurements

Same right-hand five-note Burgmüller source window **[1.45, 2.2] s**, same 17
layers, 1,068 baseline candidates and 1,528 expanded candidates. Original source
IDs: **15,16,17,18,22**. Source digest:

`dfa02d05443bfcf9772b7ee30f92a019097ace874eafd7ecfdc043750d7cf952`

Only centres with at least one speed-compatible triple are listed below. Every
other centre is already speed-disconnected locally.

| Centre layer | Baseline speed triples | Baseline acceleration survivors | Expanded speed triples | Expanded acceleration survivors | Best expanded acceleration ratio |
|---|---:|---:|---:|---:|---:|
| 1 | 109 | 99 | 711 | 549 | 0 |
| 4 | 0 | 0 | 1 | 0 | 1.169298747 |
| 6 | 30 | 12 | 217 | 108 | 0.468181484 |
| 9 | 18 | 4 | 156 | 22 | 0.721570811 |
| 14 | 504 | 496 | 2,824 | 2,600 | 0.327269141 |
| Total | 661 | 611 | 3,909 | 3,279 | — |

The expanded acceleration classifier rejects **630 of 3,909** speed-compatible
triples. Of particular importance, centre 4 loses its **only** triple. Counts
include compatible duplicate candidate geometries; they are not independent
solutions or estimates of a probability of successful playing.

Conservative preflight triple counts were 64,367 baseline and 875,052 expanded,
within the explicit 10,000,000 default budget. Both global necessary-condition
paths remain absent, first disconnected at layer 3. The new measurements are
local acceleration and recovery obstructions, not a claim to have repaired the
already-known earlier speed obstruction.

## Verification actually performed

1. A new constant-through-velocity test was run before implementation and failed
   with the explicit assertion that the continuity diagnostic was missing.
2. After implementation, the existing project unittest entry point ran:

```
cd rig_realism
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m unittest \
  tests.test_hand_continuity tests.test_hand_potential -v
```

**29 tests ran, all passed**: 9 new continuity cases and all 20 pre-existing
planner tests. Cases include nonuniform clocks, unrestricted anchor velocities,
held ownership, saved rejection masks, Euclidean wrist acceleration, locally
passing but globally disconnected triples, empty layers and budget/invalid-input
rejection.

3. The native frozen-input audit completed with exit 0. It checked actual MIDI
   records/digest, model/implementation hashes, candidate prefix preservation,
   every saved static cost, and every originally admitted transition cost.
   No input hash changed during replay. It did not rerun native IK or geometry.
4. The independent scalar witness completed with exit 0 and asserted the exact
   sole pair, sole predecessor, absent successor and disjoint anchor-velocity
   intervals. Its direct arrays and arithmetic reproduce the acceleration bound
   without the new classifier.

The harness marked the displayed unittest receipt `inconclusive`, despite its
captured `Ran 29 tests ... OK`. That is not an external task acceptance verdict.
A separately requested optional reviewer seat timed out without a delivered
opinion; no independent reviewer endorsement is claimed. There is no bound
end-to-end acceptance command, and this iteration does not declare the long-term
goal complete.

## Reproduction (new output names required)

```
cd rig_realism
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_anchor_continuity_audit \
  --baseline artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid \
  --expanded artifacts/realism/piano_contact_preparation_20261015 \
  --out artifacts/realism/piano_anchor_continuity_REPLAY

OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_anchor_velocity_witness \
  --frozen artifacts/realism/piano_contact_preparation_20261015 \
  --out artifacts/realism/piano_anchor_continuity_REPLAY/INDEPENDENT_WITNESS.json
```

Measured artifacts are in
`artifacts/realism/piano_anchor_continuity_20261015/`:

- `RESULT.json`: full baseline/expanded graph grades, hashes and joint witnesses;
- `INDEPENDENT_WITNESS.json`: initial direct arithmetic witness, retained;
- `INDEPENDENT_WITNESS_v2.json`: reproducible standalone witness runner output.

Earlier contact-preparation and reachability results were not overwritten.

## Next work and safety boundaries

Candidate search must include **approach, contact and recovery together**, with
velocity-aware support rather than copying a contact pose to isolated times.
For the second attack, generate new layer 3–6 neighborhoods, require held-note
ownership, re-evaluate native contact/collision gates, and demand both predecessor
and successor support. Retain original timing and all physical limits. Expand the
same measured procedure to the first speed-obstructed attack before attempting a
full phrase.

The diagnostic does not export motion or change the production planner. Native
static geometry is reused from saved admission; transition geometry is not
certified for any new through-motion primitive. Full skin, interhand/arm motion,
continuous collisions, physical key actuation, source-note playback and human
naturalness remain unvalidated. Jerk and calibrated grace scores remain future
work. Do not raise limits, erase holds or hide failures behind soft scores.
