# Piano hand grading: endpoint-speed obstruction measured

## New finding

The first failed attack in the fixed Burgmüller five-note native graph is **not
repairable by smoothing alone while retaining its current candidate poses and
limits**. Every statically admitted endpoint pair at that boundary violates a
necessary average-speed bound, independent of interpolation family.

This narrows the next experiment from generic smoother/score tuning to **earlier
preparation and better contact-compatible pose coverage**. No speed limit,
source note, timing, fingering ownership rule or geometry threshold was relaxed.
No production controller, previous render or earlier result artifact was edited.

## Implemented change

- `blockout/rig/hand_potential.py`: `MatrixResult.reachability`, containing local
  endpoint-displacement speed ratios, first speed-disconnected layer, and a global
  minimax connected-path lower bound. It runs after input/static-gate validation
  and excludes held-finger reassignment. It does not alter path admission.
- `lab/piano_speed_reachability.py`: reproducible replay of frozen native poses
  and static costs, original-source and input-hash checks, JSON result.
- `tests/test_hand_potential.py`: four added diagnostic cases in the pre-existing
  test module (the previous 16 cases retained). Tests distinguish interpolant
  failures from impossible endpoints, global from disconnected local minima,
  static/ownership gating, Euclidean wrist limits and empty layers.
- API scope: `lab/HAND_SPEED_REACHABILITY_API.md`.

A proposed endpoint-velocity extension was deliberately not implemented after
inspection showed the stronger speed obstruction. Avoiding this ineffective
experiment is part of the finding, not evidence that through-motion primitives
are generally unnecessary. They may help after candidate coverage is repaired.

## Verifiable commands and outcomes

Run from `rig_realism/`:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m unittest tests.test_hand_potential -v
```

**Observed:** process exited zero; `Ran 20 tests in 0.011s`, `OK`. This verifies
finite-graph/diagnostic contracts, not full piano performance. There is no bound
loop-acceptance command; this is not a claim of task completion.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_speed_reachability \
  --frozen artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid \
  --out artifacts/realism/piano_speed_reachability_20261015
```

**Observed:** process exited zero. Output:
`artifacts/realism/piano_speed_reachability_20261015/RESULT.json`.
Replay checks reproduced all original unary costs and all originally admitted
edge motion costs exactly; original MIDI records, canonical source digest and
clocks matched. All recorded model/source files were unchanged except the
intentionally modified planner module. Complete hashes are in the JSON.
Native geometry was **not** independently rerun: its original static admission
mask was reused. A necessary-speed lower bound does not need new collision tests.

## Fixed passage and measurements

Original graph: right hand; source window `[1.45, 2.2]` seconds; 5 original notes;
17 layers; 1,068 native candidates; 73,728 adjacent pairs. Every layer has 11–20
originally admitted static poses. The original full solver has no path and first
fails at layer 3. Source digest:

`dfa02d05443bfcf9772b7ee30f92a019097ace874eafd7ecfdc043750d7cf952`

For each admissible, held-ownership-compatible pair, the diagnostic computes
`rho = max(abs(delta_q) / configured_speed) / original_dt`, also retaining the
Euclidean wrist bound. Any differentiable curve obeying those speed limits must
have `rho <= 1`. No endpoint derivative assumption is used. Floating-point
bounds here are far from the decision threshold, not formal interval certificates.

### First failed attack

- Boundary **2 → 3**, `1.5576280000000002 → 1.578944` seconds.
- Available time **21.316 ms**.
- **165** statically admitted, ownership-compatible pairs; **0** speed-possible.
- Best local pair: candidate **0 → 36**; minimum ratio **2.0157843621941236**.
- Limiting coordinate: **`finger1-2 flex`** (thumb-chain flexion).
- Displacement **0.5156215135743513 rad**; necessary average speed
  **24.189412346329483 rad/s**, against **12 rad/s**.
- Its speed-only required time is **42.96845946452927 ms**, already longer than
  the available interval, even before acceleration or geometry constraints.
- Source assignment changes from no active duties to source 15 on digit index 3
  (ring finger). The worst local coordinate is an idle thumb, not necessarily
  the striking digit. Thus candidate-wide idle posture changes deserve attention
  alongside attacking-pad descent. This is a diagnosis of this best-pair witness,
  not a claim that every candidate pair is limited by the same thumb joint.

### Six locally speed-impossible boundaries

| Boundary | Best pair speed ratio | Compatible pairs | Speed-possible pairs |
|---|---:|---:|---:|
| 2 → 3 | 2.015784 | 165 | 0 |
| 4 → 5 | 1.160571 | 272 | 0 |
| 7 → 8 | 1.427687 | 238 | 0 |
| 10 → 11 | 1.935280 | 342 | 0 |
| 12 → 13 | 1.313010 | 360 | 0 |
| 15 → 16 | 1.484128 | 192 | 0 |

The final short boundary lies at the crop end and must not be mislabeled as a
source attack. Original source obligations inside the crop are unchanged.

### Global grade is stricter than independently best pairs

The global minimax connected-path bound is **2.2358079268702395**, larger than
the worst independently best boundary (2.015784). Choosing each locally nearest
pair cannot necessarily form one connected sequence. This is why the diagnostic
uses dynamic programming rather than averaging or minimizing isolated grades.

The global lower-bound witness indices are:

`[9, 9, 9, 21, 16, 52, 28, 28, 94, 37, 37, 86, 28, 52, 16, 16, 0]`

Its limiting edge is again 2 → 3; candidate 9 → 21 requires **0.5719017812299834
rad** in coordinate 8 (`finger2-1 flex`) in 21.316 ms. That connected sequence
would need at least 2.235808× a uniform scaling of the configured coordinate and
wrist speed limits. **This is not a recommendation to raise limits.** Even such
scaling would not establish acceleration, contact, collision or performance
admission. The indices are a lower-bound witness, not a motion export.

## Meaning for classifiers, grades and grace

Keep three concepts separate:

1. **Hard invalid:** source-duty, ownership, contact, collision or motion-limit
   failure. No comfort/readiness weight may buy a pass.
2. **Candidate coverage / preparation obstruction:** all available endpoint pairs
   fail a necessary bound. Add earlier, compatible poses; a smoother connecting
   the same endpoints cannot fix it.
3. **Smoothing opportunity:** endpoint-speed connectivity exists but a specific
   motion primitive fails. Only here is a through-motion/derivative-state
   extension a well-localized first experiment. A necessary-condition pass is
   not proof a feasible smooth curve exists.

Comfort and tendon/readiness scores remain untrained engineering proxies. No
perfect classifier, human graceful-playing grade, full-skin certificate or
error-free performance is claimed.

## Next necessary experiment

Retain the same five notes, times, limits and gates. Add a bounded backward-
conditioned preparation proposal: before each attack, carry compatible idle
postures from a statically valid contact pose and lift only the attacking/free
parts as needed, with immutable held contacts retained. Start far enough before
the attack to admit original speed and acceleration limits. Admit proposed
pre-poses through the original geometry gates, then recompute both actual edges
and the new endpoint bound. Do not let a relaxed lower-bound path enter export.

First target is the 2 → 3 idle-thumb/index displacement; include later short
boundaries in the same fixed comparison to avoid merely moving the dead end.
If speed-only connectivity improves but contact-envelope transitions still
fail, develop hold-manifold primitives next. Finally require rendered full-skin,
interhand, arms/key-action gates and visual motion review before calling playing
natural or error-free. None of those validations has been supplied by this audit.

## Artifact hashes

SHA-256 at measurement time:

- planner: `0894c8e434441e939282e81ba55005f8bd61efa050377cb58c436b963c63b038`
- audit runner: `a6e9c02382ca0ad58ce014c51c3410134c513561d637162e1e040b1ccc988334`
- matrix tests: `b452157db3a538e07279a0c7e61c37ef224a89756c35a705fb8df1089a3d9a03`
- result JSON: `d0fdee39ac63784cf08e78ed232cfd6e2d81aef4c19fbaeaa26865216470d0e2`

All prior reports, frozen input matrices, candidate poses and source music are
retained unchanged. This report records substantive bounded progress, not loop
completion.
