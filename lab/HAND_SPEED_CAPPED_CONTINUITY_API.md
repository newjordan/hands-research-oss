# Speed-capped anchor-velocity support API

## Status

Diagnostic only. This is **not** a transition primitive, production hard gate,
new cost term, naturalness grade, trajectory exporter, or performance admission
path. It can prove that a saved pose triple cannot work under unchanged scalar
speed/acceleration bounds. It cannot prove that surviving poses can work.

The original `classify_continuity` default remains unchanged. No MIDI source,
candidate generator, planner cost, physical limit or hard admission gate was
modified. The feature is opt-in to preserve existing callers and schemas.

## Library

```python
from blockout.rig.hand_continuity import (
    classify_continuity,
    scalar_endpoint_velocity_interval,
)

report = classify_continuity(
    layers, duties, limits, unary,
    budget=budget,
    max_triples=10_000_000,
    speed_capped=True,
)
```

Arguments and pre-existing validation match `HAND_ANCHOR_CONTINUITY_API.md`.
`speed_capped` must be an actual Python bool; other values raise ValueError.
Saved finite unary entries must still survive structural/source/anatomical
checks. No geometry is rerun by this function. Infinite unary entries remain
excluded; held-finger ownership and Euclidean wrist bounds remain enforced.
A conservative triple-work preflight still rejects an over-budget request
before triple enumeration, without pruning or growing the budget.

With `speed_capped=False`, the original `hand-anchor-continuity/v1` schema and
average-acceleration decisions are retained. With `True`, the nested report
schema is `hand-speed-capped-continuity/v1` and each centre adds:

| Field | Meaning |
|---|---|
| `average_acceleration_possible_triples` | Survivors of the previous bound before new filtering |
| `velocity_supported_triples` | Survivors also having scalar middle-velocity intersections |
| `additional_velocity_rejections` | Difference between those counts |
| `best_velocity_triple` | Among old-bound survivors, the triple minimizing its worst normalized interval gap; null if no old-bound survivors |

`acceleration_possible_triples` is the count after enabled filtering and equals
`velocity_supported_triples`. `minimum_acceleration_ratio` and `best_triple` keep
the old average-bound meanings and need not describe a surviving triple.
`best_velocity_triple` is a *diagnostic local best*, not a whole-passage choice.
Its witness has original state indices, limiting coordinate, incoming/outgoing
velocity intervals, `signed_gap`, `speed_limit` and `maximum_gap_ratio`.

For incoming interval I and outgoing O, signed gap is
`max(I.low, O.low) - min(I.high, O.high)` in native velocity units. Positive is
incompatible, zero is contact at a single velocity, negative is overlap width
with a negative sign. The witness coordinate maximizes gap/speed_limit across
coordinates. A tolerance of `64*float64_epsilon` in these normalized units
conservatively retains near-zero intersections; it never admits a performance.

A centre with old-bound survivors but no new survivors is classified
`shared_velocity_disconnected`. Older failure labels remain
`speed_disconnected` and `acceleration_disconnected`; otherwise the label is
`necessary_conditions_pass`. Connected pair-state propagation and path
reconstruction use the filtered triples, not independently best local triples.
Empty layers, one-layer and pair-only graphs retain the old handling. This is
still a pose-pair graph, not propagation of continuous velocity sets.

Additional top-level flags:

```text
speed_capped_velocity_support = true
scalar_intervals_exact_in_relaxation = true
velocity_trajectory_consistency_checked = false
velocity_gap_tolerance_in_speed_units = 64*float64_epsilon
sufficient_for_motion = false
continuous_geometry_certified = false
performance_accepted = false
```

## Scalar helper

```python
lo, hi = scalar_endpoint_velocity_interval(average, duration, speed, acceleration)
```

NumPy-broadcasts finite real inputs and returns the exact endpoint-velocity
projection in the scalar, opposite-endpoint-free relaxation. Requires duration,
speed and acceleration >0 and `abs(average) <= speed`; invalid values raise
ValueError, rather than silently clipping an impossible average. An overflowing
or underflowed-to-zero acceleration-duration product also raises ValueError.
Results are float arrays, including zero-dimensional arrays for scalar inputs.
The exactness claim is analytic; implementations use float64 arithmetic and are
not directed-rounding interval arithmetic certificates.

For m=average, h=duration, V=speed, A=acceleration:

```text
L(m) = max(-V, m-A*h/2)                        if m <= V-A*h/2
       max(-V, V-sqrt(2*A*h*(V-m)))            otherwise
[lo, hi] = [L(m), -L(-m)]
```

The formula inverts the integral of `min(V, w+A*t)` at endpoint velocity w.
Position limits, geometry, simultaneous vector-norm coupling and the opposite
endpoint velocity are deliberately relaxed. Use the result to **reject**, not
to infer a complete trajectory or to replace existing admission checks.

## Frozen-source CLI

The existing replay accepts `--speed-capped`. Use the exact measured command
and immutable source paths in `HAND_SPEED_CAPPED_CONTINUITY_RESULTS_20261015.md`.
The outer replay wrapper schema remains `piano-anchor-continuity-audit/v1`;
inspect each nested report's schema for enabled semantics. It checks actual
MIDI source records/hash, hand scale, frozen implementations/model hashes,
original candidate prefixes, and unchanged costs. It records new diagnostic
implementation hashes and refuses an existing output directory.

`lab.piano_velocity_support_witness` independently reconstructs the saved static
masks, speed and ownership checks and the older average-jump bound. It uses 64
bisections of integrated piecewise envelopes, never imports the classifier or
its inverse expression, and compares every centre's old/new survivor counts.
It fails explicitly on borderline normalized gaps (<1e-10) and immutable output
collisions. Its strongest rejection per centre is evidence of impossibility in
this relaxation, not proof that remaining triples form valid motion.

## Remaining work

Passing these checks does not establish shared interval endpoint-velocity
coupling, global through-velocity consistency, wrist vector-norm feasibility,
position-limit preservation between anchors, continuous held contact, skin/key
collision freedom, arm/interhand safety, source key-action correctness or
perceptual grace. It is not a training-data label for “perfect playing.”
Velocity-aware two-sided candidate generation and actual continuous geometry
verification remain separate tasks. Grade grace only after hard physical and
source correctness have been established.
