# Bounded hand-potential matrix — implementation and measured results

## Outcome

Implemented an opt-in finite hand-state/transition planner, its native-rig adapter,
a reproducible matrix runner, and contract tests. The engine finds the minimum-cost
path in its finite layered graph, not a greedy succession of individually good
poses. Failed physical gates have infinite cost; soft feature weights cannot
outvote them. No trained JEPA model or extra classifier is needed to run it.

**This implements the bounded matrix formulation. It does not establish that the
current native candidate family can play arbitrary passages.** A real held-note
window produced a path. A five-note rapid passage produced a useful, explicit
no-path result despite having admissible poses at every time layer.

## Files

- `blockout/rig/hand_potential.py`: immutable source duties, finite candidate
  layers, unary/edge matrices, analytical rest-to-rest quintic derivative limits,
  resource caps, callback gates, exact layered dynamic programming, explicit
  no-path reporting and deterministic tie-breaking.
- `blockout/rig/piano_potential.py`: bounded ordered fingerings and wrist grid,
  action-conditioned preparation/hover targets, native skeleton IK, pad/key,
  instrument-envelope and self-section proxy gates.
- `lab/piano_potential_matrix.py`: MIDI or control-exercise runner, input/source
  snapshots, persisted candidate/matrix diagnostics and conditional path export.
- `tests/test_hand_potential.py`: contract cases for the finite solver.
- `lab/HAND_POTENTIAL_MATRIX_API.md`: contract, budgets, gate scope and usage.

Production planner defaults, anatomy/model data, audio, renders and publishing
were not changed. Existing dirty workspace changes were not reverted.

## Verification

The project's existing `test_piano_plan` unittest entry point was run alongside
`test_hand_potential`:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:tests \
  ../mv_tools/.venv/bin/python -m unittest -q test_piano_plan test_hand_potential
```

**32 tests passed**, exit 0. Existing skeleton/calibration loaders emitted
`ResourceWarning` messages for unclosed reads; those were not test failures and
were not changed as part of this task. This unit run preceded the final native
candidate-target adjustments; the core matrix implementation did not change
after it. The final native adapter and runner were exercised by both completed
experiments below, with source/model hashes verified unchanged during each run.
No broader overlapping build/lint/test stack was run.

An initial `python -m pytest` attempt could not run because the project virtualenv
has no pytest. An initial MIDI window contained no selected-hand notes and was
rejected by the CLI. These are setup diagnostics, not successful verification.
An intermediate ad-hoc geometry inspection omitted the required `side` argument;
it was corrected. A process-status probe raced an already-completed process and
returned no PID; the actual full-grid result is the completed process receipt and
its `RESULT.json`, not that status probe.

## Completed native experiments

Common conditions: original Burgmüller Op.100 No.2 MIDI, right hand,
`HAND_SCALE=.7284`, 16 IK iterations per candidate, nine geometry sites per
admissible transition, original note records/times unchanged. No old artifact
folder was overwritten.

### A. Real held-note witness: path found

Directory:
`artifacts/realism/piano_potential_matrix_20261015_burgmuller_hold/`

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_potential_matrix \
  --midi examples/piano/burgmuller_op100_no2.mid --side R \
  --start 1.6 --duration .04 --compact --iterations 16 \
  --out artifacts/realism/piano_potential_matrix_20261015_burgmuller_hold
```

- 1 source note; 2 layers; 10 native candidates; 25 candidate edge pairs.
- 1 admitted state per layer, 1 admitted edge.
- Selected path `[1, 1]`; total proxy cost `8.396719478775506`.
- Status `path_found`; additional exported frame-site proxy checks passed.
- Input hashes and original note records unchanged.
- Measured solver/runner elapsed time: 1.964 seconds.
- `native_path.json` is a short native-coordinate hold witness, not a moving
  whole-body or full-skin performance certificate.

### B. Rapid five-note passage: no path within candidates

Directory:
`artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/`

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_potential_matrix \
  --midi examples/piano/burgmuller_op100_no2.mid --side R \
  --start 1.45 --duration .75 --iterations 16 \
  --out artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid
```

- 5 source notes; 17 layers; **1,068 native candidates** and **73,728 candidate
  edge pairs**, exhaustively considered within the declared graph.
- Every layer has 11–20 admitted static poses.
- First unreachable layer: index 3, the first attack at 1.578944 s.
- No admitted edge enters that layer. Subsequent transitions also have gaps.
- Status `no_path_within_candidates`; no fake path or performance export.
- Rejection diagnostics include exact quintic speed/acceleration/wrist limits,
  held-finger reassignment, source contact and sampled geometry failures.
  Categories overlap; counts are not disjoint failed-edge totals.
- Measured elapsed time: 266.771 seconds.
- Input hashes and original source note records unchanged.

This result localizes the current bottleneck: **valid static poses exist, but
this bounded preparation/transition family cannot connect them on the original
clock.** It does not prove the song is anatomically unplayable. Reweighting
naturalness cannot turn an infinite-cost transition into a valid one.

### Retained earlier diagnostics

`..._burgmuller/` and `..._burgmuller_hover/` retain the initial compact runs.
Both had 89 candidates / 512 edge pairs and no path. Inspection showed weak idle
finger targets allowed inadvertent neighboring-key depression. The final
candidate generator gives idle fingers explicit, stronger hover targets and
consistent action-conditioned soft features. Acceptance thresholds were not
weakened to admit the later hold witness.

## Physical and learned-model scope

- Source gates and identities are immutable. An out-of-domain crop is explicitly
  a window witness, not evidence for original attack/release boundaries outside
  that window.
- Quintic joint/wrist derivative bounds are analytical for the specified motion
  primitive. Every anchor has zero velocity and acceleration: C2 joins are
  available, but mandatory stops can exclude natural through-motions.
- Native wrist orientation is fixed in this initial adapter. Ordered chord
  fingerings do not enumerate thumb-under, arbitrary substitutions or every
  viable arm/wrist strategy.
- Geometry uses finite pad/section samples and existing envelope proxies. It is
  **not** continuous collision detection, a full rendered-skin test, interhand
  admission, arm/torso feasibility or source/key actuation validation.
- Comfort, tendon coupling and readiness are engineering features, not human
  comfort measurements or learned naturalness. Full natural/graceful playing
  remains unaccepted.
- `performance_accepted`, `continuous_geometry_certified`, `full_skin_checked`,
  `interhand_checked`, `arm_checked`, and `naturalness_validated` remain false.

## Next work indicated by the measurements

Add bounded preparation/contact-manifold transition primitives or candidate
endpoint velocity/acceleration states while retaining the immutable musical
clock, holds and physical gates. This expands the finite graph where the measured
first attack has no edge; it is a candidate-coverage change, not another soft
classifier. Then require actual full-skin/interhand/arm/key-action gates and
moving visual review before opting a selected path into the production rig.
A JEPA/H-JEPA proposal/ranking model can later populate or score this same
bounded graph without acquiring authority to bypass its hard gates.
