# Rigid-wrist piano preparation: measured results, 2026-10-15

## New finding

**A fixed-wrist preparation policy was an avoidable source of the first-attack
speed disconnection.** Translating a validated contact hand shape upward, while
preserving every joint angle, supplies **154 endpoint-speed-compatible pairs**
at the first attack where the previously expanded graph had **zero**.

This is a new candidate family rather than another rejection classifier. On the
frozen Burgmüller right-hand passage, it moves the first **connected endpoint-
speed** disconnection from layer **3 to 6**, and the first **connected
speed/acceleration/shared-velocity/position necessary-condition** disconnection
from layer **3 to 5**. The latter still lacks coupled interval endpoint
velocities and continuous transition geometry; it is not a feasible trajectory.

**The unchanged production stop-to-stop planner still disconnects at layer 3.
There is no accepted performance.** The global endpoint-speed scale lower bound
also remains **1.991953560090788**, controlled by later connectivity. No speed,
acceleration, contact, ownership, timing, or source-note constraint was relaxed.

## What was added

New opt-in source: `blockout/rig/hand_approach.py`.

`add_rigid_approaches` uses original statically valid native contact donors
within 160 ms. At layers with **no held or just-ending selected-hand note**, it
raises the donor wrist so all its contact digits clear their undeformed keys by
2 or 6 mm. Wrist x/y and all joint angles remain exactly equal to the donor.
The existing native geometry and planner gates evaluate every added state.

| Target layer | Time (s) | Added proposals | Native-static admitted |
|---|---:|---:|---:|
| 0 | 1.450000 | 30 | 30 |
| 1 | 1.458944 | 30 | 30 |
| 2 | 1.557628 | 96 | 96 |
| 16 | 2.200000 | 60 | 60 |
| **Total** | | **216** | **216** |

There are 1,744 total candidate states and 170,926 adjacent candidate pairs in
the combined graph. Existing contact preparations are retained. No held layer
is augmented by the rigid family. Existing candidates, feature values, unary
costs/masks and transition costs/masks, **including rejected/infinite entries**,
were reproduced exactly by name-index remapping.

All 216 proposals passed the independent rigid-coordinate/held-duty checks and
the existing native endpoint geometry rerun. The minimum key-height margin
relative to the requested floor was **−8.67e−18 m**, floating-point roundoff,
within the audit's 1e−12 m tolerance. This is not full-skin or all-time geometry
certification.

## First-attack comparison

Boundary: layer **2→3**, **1.557628→1.578944 s**, duration
**0.02131599999999967 s**. Eligible pairs use saved static admission and existing
held-finger ownership. Pair counts are local graph counts, not musical success
rates.

| Measurement | Previous contact-preparation graph | With rigid approaches |
|---|---:|---:|
| Statically admitted/ownership-compatible pairs | 2,597 | 7,301 |
| Endpoint-speed-compatible pairs | 0 | **154** |
| Best endpoint-speed utilization lower bound | 1.2698184698 | **0.3913509604** |
| Pairs passing analytical stop-to-stop dynamic bounds | 0 | 0 |
| Best stop-to-stop duration / available duration | 4.5426918269 | **2.6583025201** |

The best new pair is:

- Incoming pose: `rigid-approach:2:3:15:0.002`, layer 2 state 12.
- Attack pose: `1.5789439999999999:15`, layer 3 state 15.
- Difference: **only wrist z**, down **0.008342037072183117 m**.
- All wrist x/y and all 20 joint-coordinate differences: **exactly zero**.
- Mean wrist speed needed: **0.3913509604 m/s**, below the unchanged 1 m/s cap.
- Stop-to-stop quintic peak wrist acceleration: **105.9985843 m/s²**, above the
  unchanged 15 m/s² cap.
- Analytical quintic minimum duration: **56.6644 ms**, versus **21.316 ms**
  available. This is a diagnostic bound, not permission to alter note timing.

Thus the old local **speed** impossibility was a limitation of the candidate
family, not proof that every preparation at this clock is impossible. It does
not follow that through-motion succeeds: shared endpoints, continuous contact,
key trajectories and recovery still need to be constructed and checked.

## Local continuity evidence and remaining blocker

At centre layer 3, the new combined graph has **794 speed-compatible triples**,
**584 shared-speed-capped-velocity survivors**, and **536 position-viability
survivors**. Previously this centre had no speed-compatible triple. The connected
necessary-condition DP now reaches through the first attack before failing at
layer 5. It still finds no whole-passage path. The next obstruction remains the
previously documented centre-4 acceleration conflict at the second attack; this
iteration does not claim that older obstruction as a new discovery.

The unchanged uniform-speed lower bound of about 1.992 also prevents presenting
this local repair as a whole-passage speed solution. Increasing physical limits,
shifting onsets, dropping notes, or relabeling a soft comfort score would not be
an acceptable substitute for new valid motion.

## Verification actually performed

1. **Logical review before the project test:** inclusive source note-off
   protection, original-state preservation, unchanged donor coordinates,
   rejection of repeat invocation, numeric parameter bounds, pre-mutation
   resource checks, empty/no-donor behavior, and unchanged downstream hard gates.
   The family is opt-in; production defaults are untouched.

2. **Pre-existing project test entry point:**

   ```sh
   cd rig_realism
   OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
     ../mv_tools/.venv/bin/python -m unittest tests.test_hand_potential -v
   ```

   **20 tests ran, all OK** (0.011 s). These validate existing matrix planner
   hard gates, ownership, budgets and reachability behavior. They do not directly
   exercise the new generator. No new test fixtures are used as proof of the
   proposal family. The actual frozen-passage measurement below exercises it.

3. **Native frozen-source experiment:**

   ```sh
   cd rig_realism
   OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
     ../mv_tools/.venv/bin/python -m lab.piano_rigid_approach_trial \
     --baseline artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid \
     --expanded artifacts/realism/piano_contact_preparation_20261015 \
     --out artifacts/realism/piano_rigid_approach_20261015
   ```

   Background process **980**, exit **0**, measured runtime **308.29 s**.
   Original and expanded candidates reproduced; all earlier unary/edge values
   exactly preserved; source/model/implementation input hashes unchanged.
   New geometry and unchanged stop-to-stop planner gates ran. The original
   HAND_SCALE is required for frozen replay and was not tuned in this trial.

4. **Independent saved-pose and pair arithmetic audit:**

   ```sh
   cd rig_realism
   OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
     ../mv_tools/.venv/bin/python -m lab.piano_rigid_approach_audit \
     --measured artifacts/realism/piano_rigid_approach_20261015 \
     --out artifacts/realism/piano_rigid_approach_20261015/INDEPENDENT.json
   ```

   Background process **981**, exit **0**. All 216 proposal invariants, old
   candidate/cost values, requested hover floors and native endpoint static
   masks reproduced. Direct displacement arithmetic independently produced the
   first-attack counts and dynamic bounds above. The auditor imports neither
   `hand_approach` nor `hand_continuity`; it does reuse the existing native
   geometry implementation. It does **not** independently reproduce the global
   continuity DP, certify geometry between sites, or construct through-motion.

An optional reviewer subagent timed out and supplied no findings; no independent
model-review approval is claimed. No wider overlapping regression suite was run.

## Artifacts, scope and next necessary action

Artifacts: `artifacts/realism/piano_rigid_approach_20261015/`:

- `PROTOCOL.json`: frozen inputs, hashes, source records, clock and candidate order.
- `approaches.json`: all 216 donor/target/lift/clearance requests.
- `candidates.json`, `matrices.npz`: measured candidates and native cost matrices.
- `preparations.json`: retained earlier-family proposal provenance.
- `RESULT.json`: unchanged planner result and speed reachability.
- `CONTINUITY.json`: necessary-only speed-capped/joint-position continuity.
- `INDEPENDENT.json`: independent proposal and first-attack measurements.

API and limitations: `lab/HAND_RIGID_APPROACH_API.md`.

Next: use contact-shaped proposals on **both sides** of attacks, preserving
ongoing contact rather than raising held wrists, and solve coupled incoming/
outgoing endpoint velocities. An explicit through-motion curve must satisfy
contact throughout holds, native geometry between anchors, acceleration and
joint limits. Full skin, interhand, arm, force/torque, jerk and human-rated
naturalness remain unvalidated. Soft comfort/tendon proxies are not calibrated
piano grades. `performance_accepted=False` throughout; no claim of perfect,
error-free, or graceful performance is supported yet.
