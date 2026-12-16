# Bounded hand-potential matrices

An **opt-in finite planner**, not a replacement production controller. Implementation:

- `blockout/rig/hand_potential.py`: representation, hard gates, explicit matrices,
  exact layered dynamic programming.
- `blockout/rig/piano_potential.py`: bounded native skeleton candidate generator
  and existing pad / section-envelope validators.
- `lab/piano_potential_matrix.py`: exercises or real MIDI → reproducible artifacts.

## Mathematical contract

At time layer `i`, there are at most `K` coordinated hand states `s[i,j]`.
A state contains native pose coordinates, **original source-note IDs → digits**,
and two nonnegative soft features. Define

```
U[i,j] = w_comfort * comfort_proxy + w_natural * action_readiness_proxy
T[i,j,k] = w_time * dynamic_utilization       if transition passes hard gates
           infinity                         otherwise
D[i+1,k] = U[i+1,k] + min_j(D[i,j] + T[i,j,k])
```

Invalid states likewise have infinite unary cost. The output includes every
unary vector and adjacent transition matrix, so rejected and unreachable options
are visible. No classifier can purchase permission to violate a hard constraint.
Ties are deterministic (candidate enumeration order). This is exact over the
**supplied finite graph**, not over all continuous anatomically possible motions.

State gates preserve source coverage, simultaneous finger occupancy, native
joint bounds, and original held-note ownership. Exact simultaneous unisons can
share a physical key while retaining every source ID. Overlapping reattacks of
one held key are rejected rather than quietly shortening a voice. Every source
attack/release strictly inside the graph domain must be an explicit layer.

Each edge is the rest-to-rest C2 quintic
`q(u) = q0 + (10u³ - 15u⁴ + 6u⁵) * (q1-q0)`.
Exact per-coordinate peak speed is `1.875*abs(delta)/dt`; peak acceleration is
`(10/sqrt(3))*abs(delta)/dt²`. Optional Euclidean wrist limits are also enforced.
These are engineering limits, **not human comfort calibration**. Joint boxes
are preserved continuously by this monotone interpolation. Geometry is checked
at declared sites only; smoothness does not imply held contact or clearance.
Rest-to-rest anchors deliberately restrict the family; fluent through-motion,
contact-manifold primitives, moving wrist orientation and source entry/exit
velocities are not yet represented.

## Boundedness and errors

`Budget` defaults: 256 layers, 256 states/layer, 1,000,000 total adjacent pairs,
33 geometry sites/edge, 128 pose coordinates. Matrix materialization is O(LK²)
space and shortest-path work; geometry adds O(LK²S) callback calls at most.
The native generator separately limits IK solves (2,048 by default), seeds,
and iterations. Requests are checked **before** native optimization/matrix
allocation; exceeding a budget raises `BudgetExceeded`, never pruning unseen
candidates and calling the remainder impossible. The CLI defaults to 64 layers.

`no_path_within_candidates` means precisely that, not "the song is impossible."
Its `dead_layer`, finite state/edge counts and rejection histogram distinguish
static coverage failure from disconnected motion. An empty layer is a no-path
result; an empty graph, malformed clocks, NaN/Infinity, bad source IDs and invalid
limits are input errors. Gate callbacks return a tuple/list of reason strings;
an empty sequence passes. Unknown/nonfinite/unstructured gate results fail
closed. Exceptions propagate rather than becoming approvals.

## Native candidate family

Hand side / MIDI ownership is explicit, using the existing split policy in the
CLI. Per layer, enumerate order-preserving finger assignments, three lateral
wrist seeds × two height seeds × unprepared/prepared variants (compact mode uses
one wrist seed/height/unprepared variant). The fixed orientation comes from the
native playing frame; coordinates are wrist xyz metres plus joint radians.

Held/source-ending contacts target 90% key travel. Idle fingers receive positive
hover targets; next-note preparation is an action-conditioned alternative, not
an unconditional return to one rest pose. Native IK produces each candidate;
its own low optimization penalty is **not** an admission receipt. Separate gates
check pad placement, >=80% source-hold travel, sampled instrument envelope,
self-section clearance and unintended >=half-travel key depression.

Thresholds, including the 0.5 mm envelope/self proxy tolerances and attack/release
allowance windows, are recorded in `PROTOCOL.json`. Sources and their original
clocks are immutable; physical attack timing, actuation, damping/pedals and
musical audio correspondence have **not** been independently certified. There
is no human-trained naturalness or JEPA model: current comfort, tendon-coupling
and readiness terms are explicitly labeled engineering proxies. The matrix API
accepts replaceable soft scores without changing the physical gate contract.

## Usage

From `rig_realism/`, use the project's NumPy-capable interpreter:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_potential_matrix \
  --midi examples/piano/burgmuller_op100_no2.mid --side R \
  --start 1.45 --duration .75 --iterations 16 \
  --out artifacts/realism/my_new_matrix_run
```

Or use `--exercise held-change|scale|chord|jump`, with an explicit `--side`.
Output directory must not exist; old evidence is never overwritten. Inspect:

- `PROTOCOL.json`: original source records, identities, limits, model/source
  hashes, time layers and declared geometry scope.
- `candidates.json`: every native pose, source assignment and soft feature.
- `matrices.npz`: `unary_NNN` and `transition_NNN` arrays; `inf` = hard rejection.
- `RESULT.json`: path or no-path result, rejection counts, coverage flags.
- `native_path.json`: only when a path exists; exact anchors plus frame sites,
  with **another** proxy check at export sites. This is a native-coordinate
  research format, **not** an automatically promoted Blender/whole-body take.

Source/model hashes and note records are checked again before exporting results.
No rig anatomy, production defaults, published sites, audio or renders are edited.

## Verification and admission

The scoped project unittest invocation covers the existing `test_piano_plan`
entry point alongside `test_hand_potential` (32 tests). The latter covers exact
DP against exhaustive search, lookahead vs greedy dead ends, historical holds,
finger conflicts/unisons/reattacks, analytical motion bounds, failed interior
contact, resource limits, malformed inputs and deterministic/empty behavior.

Experiment results are in `artifacts/realism/piano_potential_matrix_20261015_*/`.
See the adjacent research report for measured outcomes, including retained
failed candidate families. A path is NOT a continuous collision proof, complete
skin result, full arm/interhand solution, human comfort/naturalness result,
source-entry/exit match, or accepted playing performance. Nothing is promoted.

Next additions should address the measured first dead layer: expand audited
pose coverage or supply contact-preserving motion primitives, rather than
weaken hard gates or stack arbitrary classifiers. Full-rig/skin and musical
actuation validation remain independent admission gates.
