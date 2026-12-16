# Contact-conditioned preparation proposals (experimental)

## Scope and invocation

`NativeMatrix.add_contact_preparations(horizon=.16, hover_heights=(.002, .006))`
in `blockout/rig/piano_potential.py` augments the opt-in finite matrix. It is not
called by production piano control. It does not change `hand_potential.py`, MIDI,
physical limits, geometry thresholds, source ownership rules or interpolation.

The matrix runner accepts `--contact-preparation SECONDS` (default **0**, disabled)
and `--preparation-heights METRES ...` (default `.002 .006`). These options are
recorded in `PROTOCOL.json`. `preparations.json` records each appended proposal's
donor layer/index, lifted digits and requested clearance. Normal candidate,
matrix and result artifacts remain available. No path is exported on no-path.

Example, from `rig_realism/` (output directory must not exist):

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_potential_matrix \
  --midi examples/piano/burgmuller_op100_no2.mid --side R \
  --start 1.45 --duration .75 --iterations 16 \
  --contact-preparation .16 --preparation-heights .002 .006 \
  --out artifacts/realism/my_new_contact_preparation_run
```

## Proposal contract

1. Donors are original poses passing the existing native static geometry gate
   and anatomical bounds. At least one source contact must be physically present;
   a source ending exactly at the donor clock remains a physical contact role.
2. Propose a donor at other original layers within the finite horizon. Every
   source physically present at the target layer must have a donor contact role.
   Original source IDs, times and clocks are not edited.
3. Retain the donor wrist and every digit except contact digits that are no
   longer physically required at the target layer. Active source assignments
   inherit the same donor digits. Idle and held digits are locked, not merely
   softly penalized. This is bidirectional contact reuse: earlier preparations,
   later recoveries and compatible hold copies, not a chronological IK rollout.
4. Lift only the no-longer-required contact digits with fixed-root finger IK.
   Target their donor x/y, above the undeformed donor key by the requested height,
   plus 2 mm of optimization slack. Actual pad height must reach the requested
   floor; the slack is not a weaker acceptance threshold. The operation verifies
   exact wrist/locked-digit equality after IK. A failed lift is omitted with its
   solve counted; no invalid pose acquires a finite cost this way.
5. Append proposals; never replace original poses or scores. The usual solver
   independently reapplies source occupancy, joint bounds, native geometry,
   held ownership, analytical motion limits and sampled transition geometry.
   Proposal generation is **not** edge admission.

Horizon must be finite in `(0, .5]` seconds; one to four unique finite heights
in `(0, .03]` metres. The CLI uses horizon zero only as the disabled switch.
Before optimizing any proposals, their conservative counts (including candidates
that might subsequently fail their lift floor) must fit the existing state,
edge and total IK-solve budgets. Oversized requests raise `BudgetExceeded`; no
beam pruning or silent limit growth. The normal default max-solves remains 2,048.
Original candidates are the only donors; added poses do not recursively expand.
A graph already containing these preparations rejects repeated augmentation.
No eligible donor/request is a valid empty augmentation.

## Scores are not human grace grades

Proposal comfort uses the native normalized-rest proxy with reduced gains on
active/lifted digits. Proposal naturalness uses native tendon-coupling error.
Unlike original candidates, proposals do **not** include a next-note readiness
residual in their naturalness scalar; the soft features are therefore not fully
calibrated across proposal families. The current no-path experiment cannot
establish ranking quality. Shared readiness scoring/calibration is required
before treating a mixed-family chosen path as an improvement in grace.

Hard rejections cannot be offset by these scores. No learned hand classifier,
human validation, source/key-action certificate, full-skin, arm or interhand gate
has been added. All performance/naturalness admission flags remain false.

## Reproducible comparison and duration grade

`lab.piano_contact_preparation_audit` compares the original and expanded saved
runs and consumes the previous saved endpoint-speed audit. It verifies:

- identical original source records, selected IDs, clocks, physical spec/budgets;
- exact original candidate prefixes, unary values and transition values;
- unchanged model/source files apart from disclosed planner/runner changes;
- current expanded-run implementation hashes and `HAND_SCALE`;
- saved proposal locked wrist/digits and continuing donor ownership;
- independently recomputed pad clearance at lifted digits above undeformed keys;
- hashes of inputs before and after the audit.

It records per-layer coverage, speed-only bounds and per-boundary counts. For
**every** statically admitted, ownership-compatible pair it also computes

```
T_quintic = max(
    max_k(1.875 * abs(delta[k]) / speed[k]),
    sqrt(max_k((10/sqrt(3)) * abs(delta[k]) / acceleration[k])),
    1.875 * norm(delta[:3]) / wrist_speed,
    sqrt((10/sqrt(3)) * norm(delta[:3]) / wrist_acceleration))
```

`minimum_quintic_duration_ratio` is `min_pair(T_quintic / original_dt)`.
`quintic_dynamic_possible_pairs` counts pairs with ratio <=1. This is an exact
analytical dynamic grade for the **current rest-to-rest quintic**, not an
interpolant-independent acceleration impossibility and not a geometry pass.
Its local minimizers need not form a connected path. It must never be confused
with the separate global endpoint-speed lower bound or a performance export.

The comparison output uses exclusive creation. Earlier audit outputs are retained.
See `HAND_CONTACT_PREPARATION_RESULTS_20261015.md` for actual commands, results,
known diagnostic corrections and remaining blockers.
