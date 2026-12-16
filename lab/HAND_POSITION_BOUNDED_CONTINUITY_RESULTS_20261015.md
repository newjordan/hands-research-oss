# Position-bounded hand continuity: measured results, 2026-10-15

## New finding

**A shared anchor velocity can satisfy speed and acceleration projections yet force an anatomical joint outside its position limits between anchors.** An opt-in finite-horizon position-viability classifier now excludes these cases, without selecting a smoothing curve or requiring zero anchor velocities.

On the frozen Burgmüller right-hand passage (source IDs 15, 16, 17, 18, 22), the added check rejects **234 of 2,831 expanded-graph local triples** previously retained by shared speed-capped velocity support (8.27%). It rejects **15 of 555 original-graph triples** (2.70%). These are overlapping local triple counts, not percentages of musical errors removed, accepted performances, or improvements in grace.

**Neither graph has a connected necessary-condition path. The first disconnection remains layer 3.** This iteration improves the diagnostic classifier, not the available passage motion. No source note, timing, candidate, held-finger ownership, physical limit, static cost, originally admitted transition cost, production gate, or grace weight was changed.

## Counts independently reproduced

| Graph | Centre | Shared-velocity survivors | Position-viability survivors | Additional rejections |
|---|---:|---:|---:|---:|
| Original | 1 | 71 | 64 | 7 |
| Original | 6 | 10 | 10 | 0 |
| Original | 9 | 2 | 2 | 0 |
| Original | 14 | 472 | 464 | 8 |
| **Original total** | | **555** | **540** | **15** |
| Expanded | 1 | 379 | 353 | 26 |
| Expanded | 6 | 88 | 88 | 0 |
| Expanded | 9 | 20 | 20 | 0 |
| Expanded | 14 | 2344 | 2136 | 208 |
| **Expanded total** | | **2831** | **2597** | **234** |

Other centres had no survivors of the earlier shared-velocity classifier. All counts use saved static masks, held ownership, scalar and Euclidean wrist speed checks, the earlier average-acceleration bound, and shared scalar endpoint-velocity support before applying the new position filter.

Only **native anatomical joint coordinates 3..22** receive the position filter. Coordinates 0..2 are wrist translations with a candidate-search box, not an asserted anatomical all-time workspace boundary. Treating that box as anatomy would be an unjustified hard constraint; it is deliberately excluded.

## Concrete new impossibility witness

Expanded graph: **layer 13 state 92 → layer 14 state 78 → layer 15 state 34**, middle time **2.053680 s**. Coordinate **6**, native rig label **`finger1-1 flex`**:

- Middle position: **1.3962634015954636 rad**, exactly its configured upper limit.
- Lower limit: **−0.3490658503988659 rad**.
- Neighboring intervals: **0.080000 s**, **0.117368 s**.
- Existing speed and acceleration limits: **12 rad/s**, **200 rad/s²**.
- Previously permissible shared anchor velocity: **[−8.0000000000, −3.8615478068] rad/s**.
- Two-sided position viability at an interior upper-bound anchor: **v = 0**.

A negative velocity at the upper bound means that immediately before this anchor the joint was above the upper bound. Even the least-magnitude previously supported velocity forces an incoming excursion of at least **0.03727887866 rad beyond the upper limit**, under maximal allowed braking in reverse time. The stopping time is about 19.31 ms, within the 80 ms incoming interval. This is a position-limit contradiction, not a reason to increase speed or acceleration limits.

The independent replay also records an interior-limit witness: original states **94→34→54**, centre 14, coordinate 18, middle position **0.09485916364 rad**. Supported velocity is **[9.1896406316, 10.2765703280] rad/s**, while incoming room to the lower joint limit permits at most **8.5352358197 rad/s**. The forced incoming limit excess is at least **0.02899811110 rad**. Thus the classifier is not merely a special-case rule for anchors exactly at a limit.

The tiny approximately ±3.25e−19 rad/s intervals in the independent exact-bound witness are its finite-bisection residue; the analytic position envelope yields [0, 0]. These are far below the conservative retained-uncertainty tolerance and do not affect the reported rejections.

## Derivation and grading boundary

For an outward velocity w≥0, acceleration bound A>0, and available horizon h>0, every motion must incur an outward excursion at least

`E(w,h,A) = w*t − A*t²/2,  t = min(h, w/A)`.

For available room d≥0, invert E≤d:

- `C(d,h,A) = sqrt(2*A*d)` if `d <= A*h²/2`;
- `C(d,h,A) = d/h + A*h/2` otherwise.

The second branch is essential: the motion need not stop within this finite interval. Let d−=q−lower, d+=upper−q. At the middle anchor the necessary position-velocity interval is

`[−min(C(d+,h_in,A), C(d−,h_out,A)),`
` +min(C(d−,h_in,A), C(d+,h_out,A))]`.

Intersect it with the earlier shared velocity interval. A positive normalized gap greater than `64*float64_epsilon` rejects the triple. Numerical uncertainty is retained, not admitted. This is floating-point evidence, not directed-rounding certification.

These remain **hard impossibility classifications before soft comfort/naturalness grades**. No weighted grace score can override the new rejection. Conversely, surviving all filters must not be called feasible, graceful, or error-free.

## Verification actually performed

1. Logical review traced incoming time reversal, finite-horizon braking, retained uncertainty, compressed candidate indices, unchanged saved static masks/ownership, pair-state reachability, empty candidate rows, explicit coordinate validation, and invalid numeric ranges. No production motion path calls the new option by default.

2. Pre-existing project test entry point:

   ```sh
   cd rig_realism
   OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
     ../mv_tools/.venv/bin/python -m unittest tests.test_hand_continuity -v
   ```

   **9 existing tests ran, all OK.** These cover default continuity, through-motion, clock asymmetry, ownership/static masks, wrist bounds, empty candidate layers and budget/error paths. They do not directly exercise the new opt-in position branch. No new test fixtures were used as proof; the frozen-passage and independent measurements below exercise that branch. Earlier 20/29-test totals were not rerun or newly claimed.

3. Frozen-source replay and native saved-cost reproduction:

   ```sh
   cd rig_realism
   OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
     ../mv_tools/.venv/bin/python -m lab.piano_anchor_continuity_audit \
     --baseline artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid \
     --expanded artifacts/realism/piano_contact_preparation_20261015 \
     --position-bounded-joints \
     --out artifacts/realism/piano_position_bounded_continuity_20261015
   ```

   Exit 0. Both saved unary cost sets and all originally admitted edge costs reproduced. Source, candidates, selected identities, clock and limits retained; static native geometry masks reused, not newly certified. The scale is required to reproduce the frozen skeleton; it is not a newly tuned parameter.

4. Independent calculation:

   ```sh
   cd rig_realism
   OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
     ../mv_tools/.venv/bin/python -m lab.piano_position_support_witness \
     --measured artifacts/realism/piano_position_bounded_continuity_20261015/RESULT.json \
     --out artifacts/realism/piano_position_bounded_continuity_20261015/INDEPENDENT.json
   ```

   Exit 0: **all per-centre old and new survivor counts match**, independently yielding 15/234 added rejections. The calculation does not import `hand_continuity` or its inverse formulas. It uses 64-step bisection of integrated velocity envelopes and direct braking excursions. Input hashes are checked before/after; the script rejects numerically borderline rejections and conservatively retains boundary intersections. It reuses the preceding independent velocity-envelope helper, not the production classifier.

No new continuous native geometry, full skin, interhand, arm, torque, jerk, or human naturalness validation was performed. `performance_accepted=False` throughout.

## Remaining blocker and next necessary action

Local interval intersections do **not** ensure that endpoint velocities can coexist along their connecting interval. For example, scalar anchors [0, 0.5, 0, 0.5] at unit spacing, position bounds [0, 0.5], V=A=1 pass the local shared-velocity and position checks. Interior anchors force zero velocities at both ends of the middle interval. Yet its displacement magnitude is 0.5 while a rest-to-rest bounded-acceleration interval can cover at most A*h²/4=0.25. This analytic counterexample is a limitation, not a new measured passage result.

The next meaningful advance is **endpoint-pair velocity reachability and forward/backward propagation**, together with **two-sided approach/contact/recovery candidate generation at the actual layer-3 disconnection**. Do not spend further iterations only tightening local rejection filters. New neighborhoods must retain held ownership and pass original native contact/collision gates. Only after a connected motion exists should smoothness and grace be optimized and visually graded. No loop completion or perfect-playing claim is supported.

## Files

- Implementation: `blockout/rig/hand_continuity.py`.
- Native frozen audit flag: `lab/piano_anchor_continuity_audit.py --position-bounded-joints`.
- Independent measurement: `lab/piano_position_support_witness.py`.
- API: `lab/HAND_POSITION_BOUNDED_CONTINUITY_API.md`.
- Artifacts: `artifacts/realism/piano_position_bounded_continuity_20261015/` (`RESULT.json`, `INDEPENDENT.json`, source snapshots and `CHECKPOINT.json`). Paths here are relative to `rig_realism/`.
