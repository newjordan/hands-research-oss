# C² held-role path classifier and thumb smoothing experiment

Research-only, opt-in. Iteration 22. This does not modify the production motion generator, accept a whole phrase, certify full skin or establish perceptual grace.

## Library

```python
from blockout.rig.interval_path import certify_path
result = certify_path(g, times, roles, coordinates, velocities, accelerations,
                      max_depth=24, max_cells=8191)
```

- Every knot owns one complete native-coordinate position, velocity and acceleration. Adjacent quintics use exactly the same shared jets, so nominal C² continuity is by construction, not a numerical join tolerance. Nonzero internal joint velocity/acceleration is supported.
- At least two finite strictly ordered times, finite arrays of shape `(len(times), len(g.limits.lower))`, valid native source/digit pairs and positive bounded subdivision budgets are required.
- Fixed wrist position (byte-identical at every knot), zero wrist jets and fixed native root attitude only. Unsupported moving wrists are rejected.
- The declared source identities must exactly equal the duty set intersecting the **closed** path window. Every declared duty must be held throughout it. Duplicate source/digit/pitch owners, changing-role windows and omitted roles are refused.
- Each piece receives the same nominal-proxy gates as `interval_bundle`: held QA pad contact, strict ownership, thumb facing when assigned, upper keys, mechanical bed, forbidden half-depression, every native self-pair and position/speed/acceleration/root norms.
- A witnessed violation dominates; otherwise any unresolved obligation makes the path unresolved. Cell budget is **per subgrade per piece**, not global. An empty obligation inventory is impossible in this API.
- Binary64 rig/policy/trajectory constants are treated as exact reals, with interval outward arithmetic at 30 decimal digits. Each binary64 `times[i+1]-times[i]` is the frozen local duration. This is not an enclosure of all native floating-point errors or uncertainty in the hand/piano.
- No exterior entry/exit splice, force, action, acoustics, second hand, full rendered skin, physical performance or perceptual-grace admission.

## Reproduce the measured experiment

From `rig_realism/`, use fresh output directories:

```bash
E=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python
export HAND_SCALE=.7284
export PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages
$E -m lab.piano_thumb_path_trial --out artifacts/realism/thumb_path_REPRO_v1
# The larger proposal is unresolved, NOT a passing motion.
$E -m lab.piano_thumb_path_trial --refine artifacts/realism/thumb_path_REPRO_v1 \
  --span .25 --out artifacts/realism/thumb_path_REPRO_final
$E -m lab.piano_thumb_path_evidence \
  --candidate artifacts/realism/thumb_path_REPRO_final \
  --out artifacts/realism/thumb_path_REPRO_audit
```

The default seed is the prior frozen `piano_thumb_bundle_20261015_iteration21_final` candidate. The bank is `piano_potential_matrix_20261015_burgmuller_grid`. Canonical iteration-22 directories replace `thumb_path_REPRO` with `piano_thumb_path_20261015_iteration22`.

The solver only proposes endpoints; solver status and finite screening never admit them. It varies only thumb joints at the prior fixed wrist and holds the other fingers unchanged. The source-15/MIDI-69/thumb assignment and original outer clock `[1.578944, 1.6563119999999998]` remain unchanged. A representable internal time at `1.6176279999999998` splits the path; this adds a knot, not a note/time edit. The shared middle velocity is nonzero. The refined candidate contracts the saved proposal about its center and is independently interval-graded; no certificate is reused.

The evidence runner independently solves quintic coefficients in the power basis, differentiates them, integrates squared joint jerk and Horner-replays the native geometry and actual strictly posture-gated production key emitter. It reclassifies the exact moving candidate before auditing its saved partitions (JSON-normalized equality). It also certifies a same-positions/same-times zero-middle-velocity comparator, checks a deliberate interior rate violation, budget exhaustion and unsupported-input refusals. Dense replay is diagnostic, not a continuous proof. Archival uses content hashes for destinations, including for absolute input paths; it never writes snapshots back onto source paths.

## How to interpret the result

The final two-piece candidate certifies 194/194 obligations, but its thumb travel is only about 0.08925 mm. Better sampled/native held reserve is not an uncertain-model robustness guarantee. The interval lower bounds can be much smaller because of enclosure overestimation. The stop comparator isolates the cost of forcing a middle stop on this same local gesture; it is not a baseline accepted musical phrase. Lower squared joint jerk is a mathematical smoothing measure, not evidence that a listener or pianist would judge the gesture graceful.
