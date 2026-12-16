# Rigid-wrist piano approach proposals

## Purpose and scope

`blockout.rig.hand_approach.add_rigid_approaches(graph, *, horizon=.16,
hover_heights=(.002, .006))` is an **opt-in additive candidate generator** for
`NativeMatrix`. It is not a new admission rule, production smoothing curve,
learned naturalness classifier, or performance certificate. Existing native
static and transition gates must still evaluate its output.

The earlier contact-preparation family locks the wrist and lifts selected free
digits. This complementary family locks the donor's wrist x/y and **all joint
angles**, then raises wrist z enough for every physical donor contact digit to
clear its undeformed source key by the requested hover height. This moves
preparation displacement into the wrist rather than forcing a finger-only
solution. It can use past or future donors inside the horizon.

## Invariants and failure behavior

- Only statically native-valid, in-limit donor states with at least one physical
  contact role at the donor time are considered.
- Target layers with any selected-hand duty satisfying `start <= time <= end`
  are excluded. In particular, the source's exact note-off remains protected;
  the hand cannot be raised early at that boundary.
- Original layers' times and original states/features remain exact prefixes.
  Source identities, pitch, velocity, track, note timing, physical releases,
  limits, and all original static/transition gate code remain unchanged.
- Added states have no held assignments. Their donor contact roles are retained
  for the existing time-conditioned native geometry checks.
- Heights must be one to four unique finite values in `(0, .03]` metres;
  horizon must be finite in `(0, .5]` seconds. A repeated invocation is rejected.
- Requested candidate counts and total adjacent edge count are checked against
  the graph's existing budgets before graph mutation. Over-budget requests
  raise `BudgetExceeded`; no candidate pruning is used. Nonpositive lifts and
  out-of-limit translated proposals are skipped.
- Features are action-conditioned comfort and tendon-coupling proxies, following
  existing native conventions. They are not human ratings or calibrated grades.

The ordinary native geometry gate is not a complete-skin, arm, interhand,
all-time collision, force, torque, or learned grace check. Passing it at a
proposal endpoint does not imply a viable approach or recovery trajectory.

## Frozen-passage experiment

```sh
cd rig_realism
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_rigid_approach_trial \
  --baseline artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid \
  --expanded artifacts/realism/piano_contact_preparation_20261015 \
  --out artifacts/realism/piano_rigid_approach_20261015
```

The output directory must not exist. The trial validates frozen input hashes,
source records and scale, rebuilds the original candidates, adds rigid
approaches, then replays the earlier contact preparations. It remaps existing
candidates by exact name and full state equality, and checks **all** old unary
and transition matrix entries, including infinities, for exact equality.
Generation order deliberately keeps rigid donors restricted to original
contact shapes, rather than recursively mixing proposal families.

It runs the unchanged stop-to-stop native planner, existing endpoint-speed
reachability, and the opt-in speed-capped/position-bounded continuity classifier
on joint coordinates 3..22. Wrist candidate-box coordinates are not treated as
anatomical all-time position limits. The continuity output remains necessary
only, without joint endpoint-velocity coupling across intervals.

Outputs: `PROTOCOL.json`, `candidates.json`, `matrices.npz`, `approaches.json`,
`preparations.json`, `CONTINUITY.json`, and `RESULT.json`. Failures can leave a
partial output directory; only a completed `RESULT.json` plus successful
verification should be treated as a completed measurement. Use a new output
directory for a changed experiment; never overwrite earlier research artifacts.

## Independent endpoint/pair audit

```sh
cd rig_realism
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_rigid_approach_audit \
  --measured artifacts/realism/piano_rigid_approach_20261015 \
  --out artifacts/realism/piano_rigid_approach_20261015/INDEPENDENT.json
```

The audit does not import the new proposal generator or the continuity
classifier. It compares saved original candidates and costs, reruns existing
native geometry at every new endpoint, checks rigid coordinates, inclusive
held-duty exclusion, donor horizon and requested key-height floors, and directly
calculates all statically admitted first-attack pairs' scalar/Euclidean-wrist
speed lower bounds and analytical quintic duration bounds. This is independent
proposal/pair arithmetic, **not** independent geometry machinery, full global
continuity reproduction, or certification of a trajectory.

See `HAND_RIGID_APPROACH_RESULTS_20261015.md` for measured outcomes. No default
production path calls the new proposal family; no gate has been relaxed.
