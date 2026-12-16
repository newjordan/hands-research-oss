# Two-sided handoff preparation API

`blockout.rig.hand_pair_preparation` provides an **opt-in** candidate-family
augmentation; production planner defaults and gates are unchanged.

```python
from blockout.rig.hand_pair_preparation import add_pair_preparations
proposals = add_pair_preparations(
    graph, horizon=.16, hover_heights=(.002, .006), source_pairs=((15, 16),))
result = graph.solve()  # every static and transition gate still runs
```

## Contract

- Exact adjacent note-off/on times, distinct pitches, and an unambiguous single
  source ending/starting at that instant are required. `source_pairs=None` means
  all eligible handoffs; an explicit set must contain unique eligible pairs.
- Only original native attack candidates are donors, identified by the native
  adapter's layer/state names. Previously added families do not recursively
  expand. Donors must pass the existing endpoint geometry check and own only
  the old source. Ordering-compatible free digits are enumerated, not selected
  by a cost proxy. This initial family supports the native right/left hand digit
  order, not crossings, same-finger substitutions, or chord handoffs.
- First solve: preserve the wrist and every digit except the new contact digit
  bit-for-bit. Solve that digit for the new key at unchanged target depth. A
  failed target remains an explicit failed attempt, not an admitted state.
- Preparation variants raise only the new digit to a checked key-clearance floor.
  Release variants raise only the old digit while holding the new digit exactly.
  The combined shape is proposed at the handoff, with old role retained as a
  release role and new role as the actual source assignment.
- Neighbor layers lie within the declared horizon, from the old attack through
  the new release; every physical duty at a layer must be one of the pair.
  Assignments use the adapter's half-open source intervals; endpoint physical
  roles use closed intervals. Neither source ownership nor source timing changes.
- Every IK call asserts exact immutability of wrist and nonmoving digits. Before
  graph mutation, conservative state, edge and solve budgets are checked. The
  complete request is rejected on overflow: no pruning or hidden budget growth.
  Layer and role updates occur only after candidate generation finishes. Empty
  eligible sets are explicit zero-sized augmentations. A graph may be augmented
  only once by this family.
- Appended candidates have native comfort and tendon-coupling *proxies*, not
  validated human naturalness grades. Existing candidates/features remain exact
  prefixes. Geometry failures are intentionally recorded by the regular native
  solver, not hidden by changing the original hard gates.

## Measurement/replay

`lab.piano_pair_preparation_trial` reconstructs the prior native/contact/rigid
families from frozen source records and hashes, requires exact candidate equality,
then appends the new family for source pair `(15,16)`. It compares every original
unary and transition matrix value exactly, including forbidden entries. It saves
new matrices plus the existing position-bounded continuity diagnosis. Output
requires a fresh directory. Its protocol hashes bind code, source, geometry,
limits, timing, budgets, and prior artifacts; inputs are rechecked after running.

`lab.piano_pair_preparation_audit` does **not** import the new generator or the
production continuity classifier. It reads saved poses, checks exact digit/wrist
locks and source assignments, recomputes endpoint geometry via the native FK
implementation, and independently reconstructs speed, secant acceleration,
integrated speed/acceleration endpoint intervals and position-braking supports.
It independently computes connected pair-state reachable counts and compares the
first disconnected layer and every local triple rejection count to the saved
continuity report. Interval endpoints are independently
inverted by bisection rather than the production closed form. This audit is not
an independent geometry engine or a continuous-trajectory validator.

```sh
cd rig_realism
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_pair_preparation_trial \
  --frozen artifacts/realism/piano_rigid_approach_20261015 \
  --out artifacts/realism/piano_pair_preparation_20261015_v2
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_pair_preparation_audit \
  artifacts/realism/piano_pair_preparation_20261015_v2
```

## What this does not establish

Endpoint feasibility and necessary dynamical supports are not a motion admission.
No coupled endpoint-velocity trajectory, all-time contact/geometry certificate,
full-skin/interhand/arm/force/torque validation, or validated human grace grade is
provided. The rest-to-rest production interpolant and its hard limits are not
modified. `performance_accepted=False` throughout. A failure describes a finite
candidate family and unchanged model/clock; it is not a proof that the music is
unplayable by a human.
