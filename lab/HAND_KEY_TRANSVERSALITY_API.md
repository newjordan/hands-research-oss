# Unique nominal key-depth attacks (iteration 31)

**Scope:** opt-in research classifier, not controller admission, hammer timing,
acoustic timing, full physical safety, or perceptual grace. No motion, score,
fingering, joint limit, tolerance, attack permission, or early-depth policy changes.

## Why add this grade?

`interval_key_threshold.threshold_event()` proves at least one crossing within a
bracket and confines all crossings there. It does not bound the number of roots
inside that bracket. `interval_key_transversality.transverse_event()` conjoins
that result with a strictly positive continuous threshold-surface rate on every
bracket piece. Continuity, exterior signs, and this rate together prove exactly
one upward **geometric** crossing on the declared candidate window.

```python
from blockout.rig.interval_key_transversality import transverse_event
r = transverse_event(graph, candidate, source_id, finger, theta, (lo, hi),
                     max_depth=24, max_cells=8191)
```

`graph` is the existing native protocol graph. `candidate` supplies the complete
shared-knot quintic arrays `times`, `coordinates`, `velocities`, `accelerations`.
`theta` is strictly inside (0,1). The bracket must be internal to the candidate
horizon. Existing threshold validation and the new rate pass must both succeed.
Inputs are normalized to binary64 before either pass, preventing float32-duration
subtractions from describing different interpolants in the two passes.

## Mathematics and units

For native pad coordinate p=(x,y,z), key length L and lever
`ell=(y0+L-y)/L`, use `F=top-z-theta*.010*ell`.
With native ownership and positive lever, `F=0` iff the unclipped depth is theta.
The derivative is

```
F' = -z' + theta*.010*y'/L
D' at F=0 = F'/(.010*ell).
```

Analytic directional pad derivatives reuse the existing FK and normalized
soft-min machinery, including the derivative of its normalization. No finite
difference supplies a certified sign. Thumb support poles return unknown; they
are never replaced with a finite sampled value. Key engagement must hold on the
whole closed interval before a positive rate can certify it.

Degree-5 Bernstein controls differentiate to degree-4 velocity controls via
`5*(B[j+1]-B[j])/duration`. Restriction never refits endpoint jets. Subdivision
halves BOTH the control net and its physical duration; retaining the parent
duration would mis-scale rates. Outward interval bounds refer to the frozen
nominal exact-real model, not native floating-point error or uncertain geometry.

## Outputs and fail-closed behavior

- `status`: certified / witnessed_violation / unresolved for the declared
  **conjunction**, not for musical correctness.
- `confinement`: complete existing prefix/below, bracket/engaged, suffix/above
  receipt with every original segment clipping and closed certificate leaf.
- `rate_parts`: every bracket/segment intersection with a gap-free dyadic leaf
  partition, cell count, strict signed-surface-rate bounds in m/s, and root
  depth-rate bounds in normalized depth/s.
- `root_uniqueness_certified` is true only if both passes certify.
- A strictly opposite signed rate at an engaged midpoint witnesses a violation
  of the declared rate contract. It alone does NOT prove multiple roots.
- Zero/ambiguous rate, uncertain engagement, support poles, depth/cell exhaustion
  stay unresolved. Empty bracket coverage raises instead of certifying vacuously.
- Budgets are per confinement/rate query, not a claimed global time budget.
- `physical_note_on_certified`, `native_roundoff_certified`, `full_safety_certified`,
  and `performance_accepted` remain false.

`KeyTransversalityIntervals.classify_rate()` is the lower-level closed-interval
rate classifier. Its `direction='decreasing'` option changes the declared sign,
not the motion or score. It is useful for negative controls and release research.

## Measured artifacts and reproduction

From `rig_realism`, use the existing `../mv_tools/.venv/bin/python` environment:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
 ../mv_tools/.venv/bin/python -m lab.piano_key_transversality_trial \
 --candidate artifacts/realism/piano_moving_arrival_20261015_iteration28_smoothed_v1/CANDIDATE.json \
 --out artifacts/realism/<fresh-event-bundle>

HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
 ../mv_tools/.venv/bin/python -m lab.piano_key_stroke_trial \
 --bundle artifacts/realism/<event-bundle> \
 --out artifacts/realism/<fresh-stroke-bundle>
```

Output directories must be new. Saved event bundles:
`piano_key_transversality_20261016_iteration31_{baseline,smoothed}_v1`.
Saved completed stroke bundles:
`piano_key_stroke_20261016_iteration31_{baseline,smoothed}_v2`.
Comparison: `piano_key_attack_comparison_20261016_iteration31_v1/COMPARISON.json`.

The event experiment measures sources 15/thumb/A4 and 16/index/B4 at thresholds
.2/.5/.8, replays bracket endpoints independently, reconstructs expected segment
clippings, checks closed dyadic leaf coverage, and retains reverse-direction and
exhausted-budget controls. Each event bundle has a candidate copy, source hash
map, and content-addressed source snapshots.

The stroke experiment grades positive **half-depth signed surface rate** over the
entire outer 20%-to-80% interval, including an original-knot join for source 16.
Its 407 thumb leaves and 136 index leaves per candidate exercise recursive
physical-time scaling. It independently central-differences native surface values
at every certified leaf midpoint. These samples are diagnostics, never the proof.
This is NOT a certificate of actual normalized-depth monotonicity across the
stroke: away from F=0,
`D'=F'/(.010*ell) - (D-theta)*ell'/ell`.

12/12 event contracts and 4/4 stroke-surface contracts certified on the unchanged
pair. There were 1,086 stroke diagnostic sites and zero interval-containment
mismatches. The index event shifts are rigorously separated between candidates;
the thumb event brackets overlap and do not establish exact unchanged timing.
The optional early-depth guard, acoustics, dynamics, uncertainties, complete
release/exterior splice and whole-performance grace remain separate requirements.
