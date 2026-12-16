# Continuous native finger self-separation grade (opt-in research)

Implementation: `blockout/rig/interval_self.py`. Optional dependency remains
`requirements-interval-contact.txt` (`mpmath==1.3.0`). No production controller,
optimizer or admission code imports this classifier. It does not alter motion.

## API

```python
ci = SelfIntervals(rig, fixed_root_rotation, {}, dps=30)
controls = ci.bernstein(q0, v0, a0, q1, v1, a1, duration)
grade = ci.classify(controls, pair_index, minimum_clearance,
                    max_depth=32, max_cells=16383)
```

Coordinates: wrist xyz followed by all native digit joint angles. Root orientation
is fixed; root Euler coordinates are not included. `pair_index` indexes the
native ordered `rig._skin_pairs`; classify **every pair for every segment** for
complete native-proxy coverage. A positive segment duration and finite full
quintic controls are required. The known finite native rig is supplied by the
caller, not validated as arbitrary untrusted input. Invalid index, coordinate
shape, nonfinite controls/policy, and invalid computation budget raise ValueError.
Finite signed clearance thresholds are intentional: **a negative threshold
permits proxy overlap**. The saved protocol threshold is −0.0005 m; it is NOT
zero penetration, contact pressure, or force feasibility.

Outputs:

- `certified`: clearance lower bound meets the threshold throughout every closed
  partition cell, including segment endpoints.
- `witnessed_violation`: at least one exact dyadic midpoint definitely violates
  the threshold. The entire witness-containing cell is **not** proved to fail.
- `unresolved`: no definite witness, but some domain cannot be proved within the
  depth/cell budget. Never admits. Overall status prioritizes witnessed violation,
  then unresolved, then certified.

`cells` is a contiguous partition of [0,1]; `partition_fraction` reports the cell
width totals by status, NOT violation duration. Depth range is 0–40; cell budget
is a positive integer and counts processed subdivision cells. A full midpoint FK
may also be evaluated for an ambiguous cell. Queued cells at budget exhaustion
are retained as unresolved. Depth-zero may certify a constant or sufficiently
wide-clearance curve; it must not falsely fail/accept a merely unresolved curve.
`lower_margin` is rounded downward for display; witness interval endpoints are
expanded one binary64 step outward after conversion. The status decision occurs
before serialization. Early exploratory sources had nearest-rounded witness
output; final evidence uses the corrected outward display and separate snapshots.

## Predicate and enclosure

This encloses the real-valued extension of `HandRig._skin_geometry` and
`_skin_clearances`, not unrestricted physical collision detection. Native has
14 skin tubes: three per nonthumb and two thumb phalanges; thumb metacarpal is
excluded. There are 78 different-finger tube pairs. Same-finger geometry, palm,
webbing, arms, interhand, full skin/mesh and keyboard are not graded here.

Frozen binary64 values include reconstructed native base frames/heads, relative
bone rotations, axes, lengths, skin sections, start/end fractions, the native
branch-knot expression `.1+.4*k`, and the native axial-radius coefficient
`.002*rig.sk.scale`. Endpoints, derivatives and binary64 segment duration are
exact-real inputs. Subsequent arithmetic uses a local outward-rounded mpmath
context, default 30 decimal digits. A certificate is **not** a proof about every
binary64 native execution path or uncertain anatomy.

- Quintic Hermite curves are enclosed by Bernstein control hulls and recursive
  de Casteljau splits; interval Rodrigues FK encloses the relevant fingers.
- Common wrist translation cancels exactly from pair clearance. Root rotation
  remains fixed. This cancellation is not a bound on floating-point subtraction.
- Native compares four endpoint-to-segment candidates plus an interior candidate
  eligible only when `den > 1e-16` and both parameters are in [0,1]. The classifier
  enumerates possible candidates, restricting conditional domains conservatively.
- Native selects minimum **axis squared distance**, NOT minimum skin clearance.
  A candidate is pruned only if its distance lower bound exceeds an upper bound
  from an everywhere-eligible candidate. Every remaining candidate's clearance
  is enclosed and hulled, including all possible ties and section branches.
- The separation-normal fallback at distance `<1e-10` uses the first tube's x
  frame column, preserving pair order. Threshold-straddling cases hull fallback
  and normalized branches. Normalized division is restricted to positive branch
  distance. If interval overestimation loses positive axis lengths, the result
  is unbounded and cannot certify; no epsilon geometry is substituted.
- Radius uses native interpolated elliptical support plus its 2 mm × hand-scale
  axial coefficient. This tube proxy is neither full geometry nor forces.

## Measurement and reproduction

From `rig_realism` (fresh output paths; runners refuse replacement):

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
 ../mv_tools/.venv/bin/python -m lab.piano_interval_self_trial \
 --roots artifacts/realism/piano_clearance_preparation_20261015_all_digits \
         artifacts/realism/piano_jerk_ablation_20261015_fixed_poses \
 --out artifacts/realism/piano_interval_self_REPLAY \
 --max-depth 32 --max-cells 16383

HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
 ../mv_tools/.venv/bin/python -m lab.piano_interval_self_followup \
 --evidence artifacts/realism/piano_interval_self_REPLAY \
 --out artifacts/realism/piano_interval_self_CONTROLS \
 --max-depth 32 --max-cells 16383

HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
 ../mv_tools/.venv/bin/python -m lab.piano_interval_self_evidence \
 artifacts/realism/piano_interval_self_REPLAY \
 artifacts/realism/piano_interval_self_CONTROLS \
 artifacts/realism/piano_interval_self_AUDIT
```

The trial covers all pairs/segments, verifies partitions and source hashes,
archives explicit source bytes, independently solves endpoint power polynomials,
replays 257 native poses per segment, and checks five small coordinate boxes per
pair/segment. Numerical replay and small-box checks are diagnostics, not the
all-time proof. The follow-up only refines prior unresolved grades and searches
bounded single-joint **diagnostic copies** for native failures, then interval
confirms each selected constant pose. The audit checks evidence consistency and
adds zero-overlap witnesses on unmodified trajectories; this does not change the
saved −0.5 mm policy. The audit's local evidence assertions are not host acceptance
or a proof of interval implementation soundness.

Final measured sources and results: `artifacts/realism/`
`piano_interval_self_20261015_iteration17_final/`,
`piano_interval_self_20261015_iteration17_final_controls/`, and
`piano_interval_self_20261015_iteration17_evidence/`.
Exploratory directories remain immutable and distinguishable from final evidence.

A positive self-separation subgrade says nothing by itself about key contact,
keybed or upper-key collision, joint/dynamic gates, connected phrase feasibility,
thumb actuation orientation, attack/release, force/action/audio or graceful playing.
