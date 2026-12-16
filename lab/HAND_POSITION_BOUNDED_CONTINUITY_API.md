# Position-bounded hand continuity API (opt-in)

## Purpose and safety boundary

Detect an unavoidable position-limit excursion at a shared native-coordinate anchor, independently of the smoothing interpolant. This adds a necessary rejection filter to `hand_continuity`; it is not a new motion generator, physical feasibility certificate or grace score. Production planner defaults and hard gates are unchanged.

## Scalar helper

```python
from blockout.rig.hand_continuity import scalar_position_velocity_interval
lo_v, hi_v = scalar_position_velocity_interval(
    position, lower, upper, incoming_duration, outgoing_duration, acceleration)
```

All inputs broadcast as float64 arrays. Positions and limits must be finite, limits strictly ordered, positions within the closed interval, and durations/acceleration strictly positive. Nonrepresentable intermediate arithmetic raises `ValueError`. Zero acceleration, unbounded limits and one-sided/missing temporal horizons are not supported by this two-sided helper. The return is an interval of necessary physical velocities at the middle anchor. No speed cap is applied here; callers intersect with speed-capped support.

For outward speed w and horizon h, the unavoidable excursion is `w*t-A*t*t/2` at `t=min(h,w/A)`. Its inverse for available room d is `sqrt(2*A*d)` when `d<=A*h*h/2`, otherwise `d/h+A*h/2`. Incoming time reverses the velocity signs. Hence, with rooms d−=q−lower, d+=upper−q:

```text
lower velocity = -min(C(d+,h_in), C(d−,h_out))
upper velocity = +min(C(d−,h_in), C(d+,h_out))
```

The finite-horizon branch must not be replaced with a mandatory stopping-distance rule. At an interior exact bound this interval is [0,0], but first/last anchors are not subjected to this two-sided test.

## Finite classifier

```python
report = classify_continuity(
    layers, duties, limits, saved_unary,
    speed_capped=True,
    position_bounded_coordinates=tuple(range(3, 23)),
)
```

`position_bounded_coordinates=None` is the unchanged default. An explicit nonempty sequence of unique in-range integer coordinates enables the filter; Boolean/duplicate/out-of-range indices and missing `speed_capped=True` raise `ValueError`. The caller is responsible for asserting these selected limits are genuine all-time coordinate bounds—not search-box extents, wrapped angular chart cuts, or pose-dependent constraints.

The native audit selects anatomical rig joints only (coordinates 3..22). It deliberately excludes wrist translation coordinates 0..2 because their adapter limits are a candidate-search box. The generic API does not infer anatomy or this distinction from index values.

Existing structural validation, saved unary mask compatibility, complete source boundary coverage, held ownership, speed constraints, Euclidean wrist constraints, triple preflight budget and average-acceleration bound remain in force. Position caps are cached for each middle-layer candidate. After earlier scalar velocity support, the new interval is intersected with the shared support in the declared coordinates. Gaps normalized by coordinate speed greater than `64*float64_epsilon` reject; uncertain small gaps are retained. Retention is not admission. Float64 arithmetic is not a formal directed-rounding proof.

With the option enabled:

- schema: `hand-position-bounded-continuity/v1`;
- `position_bounded_coordinates`: explicitly selected indices;
- `position_envelope_necessary_only=True`;
- `endpoint_velocity_coupling_checked=False`;
- each centre gains `position_supported_triples`, `additional_position_rejections`, and `best_position_triple`;
- `velocity_supported_triples` and `additional_velocity_rejections` still describe the earlier shared-velocity stage, before the new rejection;
- `best_position_triple` is the least normalized-gap witness, not the strongest rejection. It may be a surviving or boundary triple. It includes original candidate indices and limiting coordinate/intervals;
- a newly disconnected centre uses `classification='position_velocity_disconnected'`;
- connected pair-state propagation uses survivors of all enabled filters;
- legacy `acceleration_possible_triples` reflects survivors of all enabled continuity filters. Prefer the explicitly named stage counts for interpretation.

`necessary_condition_path` remains a pose-pair path in a relaxation, not a consistent endpoint-velocity trajectory. `sufficient_for_motion`, `transition_geometry_checked`, `continuous_geometry_certified`, and `performance_accepted` remain false. No new geometry is certified.

## Frozen native audit

From `rig_realism/`, use the existing frozen replay driver with `--position-bounded-joints`; this implies `--speed-capped`. The driver reconstructs the original model, checks saved candidates/static and admitted transition costs, and selects only anatomical joint coordinates. Use the exact `HAND_SCALE=.7284` environment of the frozen artifact; see the measured-results command. An existing output directory is refused to protect prior artifacts.

`lab/piano_position_support_witness.py` provides a separate frozen calculation. It does not import the continuity implementation. Integrated velocity envelopes and direct braking excursions are inverted by 64-step bisection; per-centre old/new counts must match and input hashes must stay unchanged. Boundary survivors are retained and counted; near-boundary rejections raise. Its audit output is also immutable.

## Remaining gap

Even exact scalar endpoint projections and two-sided position viability can pass while no connecting endpoint-velocity pair exists. Whole-interval endpoint velocity coupling, vector wrist dynamics, native continuous contacts/collisions, full skin, interhand/arm constraints, force, jerk, musical expressiveness and visual naturalness remain outside this certificate. Generate approach/contact/recovery candidates together and propagate consistent velocity sets before optimizing grace. Never use weights to buy away these hard rejections.

Measured counts and reproducible commands: `HAND_POSITION_BOUNDED_CONTINUITY_RESULTS_20261015.md`.
