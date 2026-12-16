# Paired-contact preparation: measured second-attack obstruction

## Result

Implemented an opt-in, contact-preserving **two-sided candidate family** in
`blockout/rig/hand_pair_preparation.py`. Unlike wrist lifting or copying unrelated
attack endpoints, it keeps the old contact digit and wrist bit-exact while
solving the next digit onto its key. The resulting common two-note shape is
copied across nearby anchors, with the next digit hovering before the handoff
and the old digit lifting after it. The held digit is never lifted.

The frozen five-note right-hand Burgmüller window, source notes, source identities,
clock, physical limits, native gates and old candidates remain unchanged.

**This family does not remove the disconnection.** It yields 38 endpoint-admitted
poses, but none of the six admitted new second-attack states has a speed-feasible
predecessor from the preceding layer. The connected position/velocity necessary
condition still first disconnects at layer 5. This narrows the next action:
reducing the hover-to-contact joint excursion matters more than merely copying a
shared contact pose to more anchors. No accepted performance or grace grade.

## Experiment and measured additions

Authoritative artifacts:
`artifacts/realism/piano_pair_preparation_20261015_v2/`.

- Frozen parent: `artifacts/realism/piano_rigid_approach_20261015/`.
- Selected adjacent handoff: source 15 (MIDI 69) to source 16 (MIDI 71).
- Handoff time: 1.677628 s; preceding layer: 1.656312 s; interval **21.316 ms**.
- Limits: joint speed **12 rad/s**, joint acceleration **200 rad/s²**;
  wrist speed **1 m/s**, wrist acceleration **15 m/s²**.
- Same `.7284` hand scale, 16 native IK iterations, 2 and 6 mm hover requests,
  0.16 s horizon, max 256 states/layer and 2,048 native solves. No limit increase.
- 27 ordered old-digit/next-digit requests from native original attack donors.
- Seven requests met the next-contact target; 20 failed that target check.
- **55 additional native solves**, 1,775 total versus 1,720 before augmentation.
- **43 proposed poses**: 12 preparation, 7 handoff, 24 release.

| Layer | Time (s) | Phase | Proposed | Endpoint-admitted |
|---|---:|---|---:|---:|
| 3 | 1.578944 | preparation | 6 | 6 |
| 4 | 1.656312 | preparation | 6 | 6 |
| 5 | 1.677628 | handoff | 7 | 6 |
| 6 | 1.754996 | release | 12 | 10 |
| 7 | 1.757628 | release | 12 | 10 |
| **Total** | | | **43** | **38** |

Five poses fail both the existing instrument-envelope and self-envelope checks.
Their rejection is retained, not repaired by soft grades. Independent FK checks
found every requested hover floor met; the minimum excess was **0.114103 mm**.
Every old candidate and old unary/transition matrix entry is exactly preserved.
The first failed runner and corrected replay produced identical saved candidates,
roles, pair proposals and continuity reports.

## New quantitative grades at the second attack

These are transparent necessary lower bounds, **not** aesthetic scores or
sufficient motion certificates. Only endpoint-admitted poses enter the table.
Speed ratio is the maximum of coordinate displacement divided by its speed/time
budget and Euclidean wrist displacement divided by its speed/time budget.

| Pair family, layer 4→5 | Speed-compatible pairs | Best speed ratio | Necessary duration |
|---|---:|---:|---:|
| All candidates | 1 | 0.9615923131 | 20.497302 ms |
| New preparation → new handoff | **0** | **1.5458203514** | **32.950707 ms** |
| Any preparation → new handoff | **0** | **1.1818373808** | **25.192046 ms** |

Best new/new pair: states 98→122, request 6, 2 mm preparation. Its limiting
coordinate is **12**, middle-finger MCP flexion in the stored root-plus-joint
vector. Its excursion is **0.3954084793 rad**, requiring **18.54984422 rad/s**
versus the fixed 12 rad/s limit. The 32.950707 ms bound already exceeds the
21.316 ms available, even before acceleration or geometry between anchors.

Even allowing every old preceding pose, best arrival at a new handoff is states
17→121. Coordinate 13 (middle PIP flexion) requires **14.18204857 rad/s** and at
least 25.192046 ms. Thus adding these paired arrivals cannot supply even a local
speed-compatible alternative at this boundary. This is not merely the
rest-to-rest interpolant rejecting an otherwise speed-feasible new pair.

The one surviving all-candidate speed pair is an **old** pair, 80→16. Its prior
acceleration/continuation obstructions remain; these are not new discoveries.
No new pair displaced that bottleneck. The unchanged production stop-to-stop
planner still first fails at layer 3. Its finite transition count increases
99→105 at layer 3→4, while layer 4→5 remains zero. The global endpoint-speed
scale lower bound remains 1.9919535601; do not use this diagnostic to alter tempo.

## Independent connected support calculation

`lab/piano_pair_preparation_audit.py` imports neither the new generator nor
`hand_continuity`. It performs no candidate IK. It independently inverts the
integrated speed/acceleration endpoint envelope by bisection, rather than using
the production analytic inverse; position support is independently inverted by
maximal-braking excursion bisection. It then propagates connected pair states.

Every local speed/average-acceleration/endpoint-velocity/position-support triple
count and the first disconnected layer reproduced. Independently calculated
connected pair counts after centres 1, 2, 3, 4 are **1,781, 152, 118, 0**.
The relaxed search still dies when attempting to reach layer 5. Static endpoint
masks, all 43 lock/floor invariants and every original matrix entry also
reproduced. The audit reuses the native geometry engine: it is not a second
independent skin engine or a continuous-motion proof.

## Verification and honest failure record

1. Logical review covered exact source/time boundaries, finger ordering,
   physical ending roles versus half-open active assignments, donor provenance,
   per-phase lock sets, conservative preflight budgets, empty request sets,
   repeated calls and delayed graph mutation.
2. Existing regression entry point:
   `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. ../mv_tools/.venv/bin/python -m unittest tests.test_hand_potential -v`
   from `rig_realism`: **20/20 existing tests passed**, exit 0. Retained output:
   `TESTS.txt`. No new unit tests were invented as acceptance evidence.
3. First trial process **982** exited 1: the runner called nonexistent
   `MatrixResult.summary()` after saving matrices/continuity. It was corrected
   to serialize dataclass fields as the existing runner does. That incomplete
   output directory is retained unchanged, not presented as successful replay.
4. Corrected frozen-source replay process **983** exited **0**, 301.275 s.
   Input hashes unchanged; all old candidate and cost checks satisfied.
5. Independent artifact audit process **984** exited **0**. See `INDEPENDENT.json`.
6. An optional reviewer seat timed out without a final answer; no model-review
   approval is claimed. No broader regression suite or rendering was run.

Reproduction commands and API contracts: `lab/HAND_PAIR_PREPARATION_API.md`.
Output directories must be fresh. The runner freezes inputs and creates outputs
exclusively rather than overwriting earlier iteration evidence.

## Scope and next action

Keep this family experimental; it is **not** a production motion admission.
Current fingertip/section geometry is sampled, not all-time full-skin validation.
Interhand/arm interactions, force/torque, jerk and human-rated grace remain
unvalidated. Comfort and tendon-coupling values remain uncalibrated proxies.
`performance_accepted=False` and `continuous_geometry_certified=False` throughout.

Next: optimize hover/contact pairs jointly for small bounded joint excursion
under the held-contact lock, or use a smaller verified clearance policy only if
it genuinely preserves all existing gates. Independently synthesize coupled
through-velocities and validate the resulting trajectory before changing any
motion admission. Do not repeat more copies of this same 2/6 mm family, raise
limits, move source times, delete notes or silently reassign held fingers.

Local artifact checkpoint: `CHECKPOINT.json`, **18/18 explicit assertions**
satisfied; SHA-256 `562d3ca2650da2b85512da2d1919dd24233324a0c8bab8e39dc72c19d649aba5`.
This is not canonical loop acceptance. No acceptance command is bound.
