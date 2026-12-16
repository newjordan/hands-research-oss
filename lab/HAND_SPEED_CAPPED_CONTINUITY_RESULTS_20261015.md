# Speed-capped anchor-velocity support: measured results, 2026-10-15

## New finding

The previous interpolant-independent average-acceleration classifier retains
triples that cannot share any velocity at the middle anchor under the **existing
speed and acceleration limits**. This is not another diagnosis of the previously
reported failed attack. New obstructions occur at centres 1, 6, 9 and 14, including
triples whose average-acceleration lower bound is below the physical limit.

An opt-in classifier now intersects the exact scalar incoming and outgoing
endpoint-velocity projections after the existing speed, ownership and
average-acceleration checks. It rejects **448 additional expanded-candidate
triples (13.66% of the 3,279 retained by the previous bound)**. It rejects **56
additional original-candidate triples (9.17% of 611)**. These are counts of local
triples, not distinct motions, false-positive performance acceptances, or a
percentage improvement in playing quality.

**The first connected-graph disconnection remains layer 3 in both saved graphs.**
No full-passage motion has become feasible or been admitted. No source note,
clock, physical limit, candidate, static cost, originally admitted edge cost,
held-finger rule or production gate was changed.

## Measured counts

| Candidate graph | Centre | Time (s) | Old average-bound survivors | Shared-velocity survivors | Additional rejections |
|---|---:|---:|---:|---:|---:|
| Original | 1 | 1.458944 | 99 | 71 | 28 |
| Original | 6 | 1.754996 | 12 | 10 | 2 |
| Original | 9 | 1.853680 | 4 | 2 | 2 |
| Original | 14 | 2.053680 | 496 | 472 | 24 |
| **Original total** | | | **611** | **555** | **56** |
| Expanded | 1 | 1.458944 | 549 | 379 | 170 |
| Expanded | 6 | 1.754996 | 108 | 88 | 20 |
| Expanded | 9 | 1.853680 | 22 | 20 | 2 |
| Expanded | 14 | 2.053680 | 2600 | 2344 | 256 |
| **Expanded total** | | | **3279** | **2831** | **448** |

Other centres have no average-bound survivors and therefore no additional
rejections from this check. The previously known attack at centre 4 already
fails the older acceleration bound; it contributes **zero** to the new counts.

## Concrete new witness: centre 14

Frozen states: **layer 13 state 90 → layer 14 state 34 → layer 15 state 54**.
These original candidates are present in both graphs and survive the saved
static masks and held-ownership/speed pair checks.

Limiting native coordinate: **18, `finger4-3 flex`**. Values retain the rig's
native naming; this is not a newly inferred anatomical label.

- Interval durations: **0.080000 s** and **0.117368 s**.
- Average velocities: **−5.2276260445** and **+11.8317659034 rad/s**.
- Physical speed limit: **12 rad/s**; acceleration limit: **200 rad/s²**.
- Previous full-coordinate/wrist average-acceleration ratio: **0.8643443693**.
- Incoming permissible middle-anchor velocity: **[−12, +2.7212759833] rad/s**.
- Outgoing permissible middle-anchor velocity: **[+9.1896406316, +12] rad/s**.
- Gap between those intervals: **6.4683646483 rad/s**.

The intervals are disjoint, so no continuously varying, bounded-acceleration
velocity can join these three positions on this clock while respecting the
speed limit. Nonzero anchor velocities and a different smoothing curve do not
remove this contradiction. The old average-jump check passes because it does
not account for saturation near the speed cap during the outgoing interval.

Additional independently recorded witnesses include the original centre-1
triple 5→5→10 (`finger4-2 flex`): average-bound ratio **0.9873642101**, but a
shared-velocity interval gap of **3.7431949209 rad/s**. Very short neighboring
anchor intervals constrain through-velocity even when the longer interval's
average displacement looks acceptable.

## Method and proof boundary

For scalar average velocity m over duration h, with |v|≤V and |v'|≤A, the greatest
possible average for endpoint velocity w is

`F(w) = integral_0^h min(V, w + A*t) dt / h`.

Inverting this monotone envelope gives the smallest possible endpoint velocity:

- `L(m) = max(-V, m - A*h/2)` when `m <= V - A*h/2`;
- `L(m) = max(-V, V - sqrt(2*A*h*(V-m)))` otherwise.

The exact scalar endpoint projection is `[L(m), -L(-m)]`. Reflecting time gives
the same projection for either endpoint. At a shared anchor, the incoming and
outgoing projections must intersect in **every** coordinate. Disjointness in
one coordinate is enough to reject a triple. The classifier retains the prior
Euclidean wrist checks in addition to these scalar projections.

This is exact only for an individual scalar projection with the opposite
endpoint velocity free. Passing all such intersections is **not sufficient**
for a consistent velocity trajectory along an interval, a complete passage,
a Euclidean wrist trajectory, continuous contact, collision safety or grace.
A pair-state dynamic program still enforces connected pose choices; it does not
propagate continuous velocity sets across the whole passage.

## Verification actually performed

1. Existing project entry point:

   ```sh
   cd rig_realism
   OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
     ../mv_tools/.venv/bin/python -m unittest tests.test_hand_continuity -v
   ```

   **9 existing tests ran, all OK.** These cover unchanged default behavior,
   constant through-motion, reversal, nonuniform clocks, ownership/static masks,
   disconnected local paths, Euclidean wrist bounds, empty layers, budgets and
   malformed inputs. They do not directly exercise the new opt-in branch; the
   frozen-passage comparison below supplies its measured validation. The broader
   20/29-test counts from previous iterations were **not rerun or newly claimed**.

2. Frozen-source replay using the new flag:

   ```sh
   cd rig_realism
   OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
     ../mv_tools/.venv/bin/python -m lab.piano_anchor_continuity_audit \
     --baseline artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid \
     --expanded artifacts/realism/piano_contact_preparation_20261015 \
     --speed-capped \
     --out artifacts/realism/piano_speed_capped_continuity_20261015
   ```

   Completed with exit 0. Actual MIDI source records/hash and frozen input
   hashes matched; static costs and every originally admitted transition cost
   reproduced. Original candidate prefixes and clock/limits were unchanged.
   Native geometry was **not** rerun; saved static masks were reused.

3. Independent all-count check:

   ```sh
   cd rig_realism
   OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
     ../mv_tools/.venv/bin/python -m lab.piano_velocity_support_witness \
     --measured artifacts/realism/piano_speed_capped_continuity_20261015/RESULT.json \
     --out artifacts/realism/piano_speed_capped_continuity_20261015/INDEPENDENT.json
   ```

   Completed with exit 0 and reproduced **all** centre survivor/rejection counts
   in both graphs. This program does **not** import `hand_continuity` or use its
   inverse expression. It integrates the piecewise velocity envelope and inverts
   it with 64 bisections. It independently reconstructs speed/ownership masks,
   and fails on numerically borderline cases rather than claiming agreement.
   No borderline case was encountered. This is algorithmic cross-checking, not
   an external laboratory replication or a motion-safety certificate.

4. Compared saved older continuity output with the new replay: every centre's
   speed-possible count, previous average-acceleration survivor count and minimum
   average-acceleration ratio were exactly unchanged. First disconnection was
   unchanged. Compact derived results and measurement hashes are in SUMMARY.json.

## Files and preservation

Implementation:
- `blockout/rig/hand_continuity.py`: opt-in `speed_capped=True`, scalar projection,
  separate rejection counts, necessary-only flags; default schema unchanged.
- `lab/piano_anchor_continuity_audit.py`: `--speed-capped` and coordinate labels.
- `lab/piano_velocity_support_witness.py`: independent integrated-envelope audit.

New artifacts (relative to `rig_realism/`):
- `artifacts/realism/piano_speed_capped_continuity_20261015/RESULT.json`
- `artifacts/realism/piano_speed_capped_continuity_20261015/INDEPENDENT.json`
- `artifacts/realism/piano_speed_capped_continuity_20261015/SUMMARY.json`
- `lab/HAND_SPEED_CAPPED_CONTINUITY_API.md`

The full RESULT.json is >64 KiB and remains a local artifact, not a deposition
source. INDEPENDENT.json and SUMMARY.json are compact explicit evidence sources.
Earlier reports/artifacts were read, not overwritten. Both audit CLIs refuse to
overwrite their output. Source hashes are recorded in the measured output.

A summary-generation attempt initially used side name `right`, unsupported by
this rig, and raised KeyError before writing any output. It was corrected to
read the side from the frozen protocol. Neither measured classifier output nor
the independent count check was affected.

## Consequence for grades and next action

Do not reward a low average-acceleration ratio as a passing physical grade.
Apply the diagnostic hierarchy **source/ownership → static anatomy/contact →
speed → average acceleration → shared speed-capped velocity → actual continuous
motion/contact checks → grace evaluation**. Only the first added diagnostic is
implemented here; this does not replace production acceptance gates.

The next candidate-generation experiment should seek neighboring poses with
**overlapping through-velocity support as well as static clearance and ownership**,
particularly near short anchor intervals. Prefer a two-sided neighborhood over
optimizing an isolated arrival pose. Full interval endpoint-velocity coupling
and propagated velocity sets remain necessary research before claiming that
this relaxation proves dynamic feasibility. Grace, jerk quality, arm/interhand
safety, key-action correctness and full-skin continuous collision/contact checks
remain unvalidated. **performance_accepted remains false.**
