# Endpoint-speed reachability grading: a necessary-condition diagnostic

## Scope

`blockout/rig/hand_potential.py` now attaches `MatrixResult.reachability` to every
finite solve. Existing pose selection, rest-to-rest quintic interpolation, soft
costs, hard gates, limits, path export and acceptance flags are unchanged.
The new field is appended with a default to preserve existing positional result
construction. This is a diagnostic grade, **not** a learned classifier or a new
motion primitive.

For a candidate edge from pose `q0` to `q1` in original time `dt`, define:

```
required_time = max_k(abs(q1[k] - q0[k]) / speed_limit[k])
if Euclidean wrist limit is configured:
    required_time = max(required_time, norm(q1[:3] - q0[:3]) / wrist_speed_limit)
rho = required_time / dt
```

Integrating any differentiable, speed-limited curve gives the necessary
inequality `rho <= 1`. Thus `rho > 1` rules out every such interpolant between
these fixed endpoints, not just the current quintic. This calculation does not
assume zero endpoint derivatives. Floating-point output is not a formal
interval-arithmetic certificate; values close to one need numerical care.

## Returned grades

- `boundaries`: per-boundary minimum `rho` over statically admitted pairs with
  compatible held-source ownership; counts of compatible and speed-possible
  pairs; and a best-pair witness with limiting coordinate or Euclidean wrist
  metric. This is **local**, not necessarily connectable to other best pairs.
- `first_speed_disconnected_layer`: earliest layer unreachable from layer zero
  when retaining only pairs with `rho <= 1`. `null` does not admit a performance.
- `minimum_uniform_speed_scale_lower_bound`: global minimax dynamic programming
  result `min_path max_edge rho`. It is a lower bound on a hypothetical uniform
  scaling of all configured speed limits needed to connect these fixed poses.
  It is **not** a recommendation to raise limits, a tempo adjustment or a bound
  on all anatomically possible playing strategies. `null` means there is no
  compatible static/ownership sequence, even in this relaxation.
- `lower_bound_path`: indices of a global minimax lower-bound witness, separate
  from `MatrixResult.path`. It is never passed to the motion exporter.
- `acceleration_checked`, `transition_geometry_checked`, `performance_accepted`
  remain false in this diagnostic. Static admissibility uses the solver's unary
  gates; if the caller provided no native geometry gate, none is implied here.

A value below one is only a necessary-condition pass. Acceleration, endpoint
velocity compatibility, hold/contact-manifold motion, collisions, key actuation,
full skin, interhand/arm feasibility and naturalness remain separate gates.
An endpoint-displacement impossibility is conditional on the supplied candidate
poses, clocks, configured limits and ownership policy. It does not prove that a
musical passage is unplayable.

## Implementation invariants

Source identities, source duty boundary layers and finger occupancy validate
before the diagnostic. Unary-infinite states and changes of fingers on continuing
held duties are excluded. Empty layers propagate disconnection; a single
admitted layer has a zero lower bound. Stable first-index tie handling matches
the original finite-DAG convention. The existing edge/state budget bounds this
additional pair scan; no sampling, beam pruning or geometry callback suppression
is introduced into admission.

## Frozen native audit

`lab/piano_speed_reachability.py` reads the previous run's candidates and unary
costs, reconstructs its limits, and invokes the real solver with the recorded
static mask. This deliberately avoids re-solving IK or inventing new poses.

Before reporting it checks:

1. Recorded model/source input hashes match, except the intentionally edited
   `hand_potential.py` (both old/new hashes are disclosed).
2. `HAND_SCALE` matches, MIDI records and canonical source digest match, and
   frozen layer clocks match the recorded protocol.
3. All recorded unary costs are reproduced exactly.
4. Every originally admitted transition retains exactly its old motion cost.
5. Inputs remain byte-identical throughout the audit.

It explicitly says `native_geometry_rerun=false`; native environment, source
contact and self-clearance admission are inherited from the original static
mask, not independently recertified. It does not reconstruct the original
attack/release role sidecar for new native-geometry admission, rerun rejected
transitions or certify any lower-bound witness as playable. Input file hashes
are integrity/provenance records, not an independent authenticity guarantee.

Example (from `rig_realism/`, output directory must not already exist):

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_speed_reachability \
  --frozen artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid \
  --out artifacts/realism/piano_speed_reachability_20261015
```

The concrete result and limitations are recorded in
`HAND_SPEED_REACHABILITY_RESULTS_20261015.md`.
