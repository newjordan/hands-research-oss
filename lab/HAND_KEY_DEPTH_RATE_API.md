# Actual continuous native key-depth-rate grade (research only)

## Purpose and scope

`blockout/rig/interval_key_depth_rate.py` adds an opt-in grade of **actual normalized
key depth throughout a stroke**, not just the derivative of a fixed threshold
surface or the depth rate at its root. It does not synthesize motion, modify a
controller, change note times/fingering/tolerances, or admit a performance.

Exact-real nominal proxy contract: binary64 knot jets, rig constants and fixed
rotation bases are frozen constants; subsequent arithmetic is outward interval
arithmetic (30 decimal places by default). This is not a binary64 implementation
roundoff proof, uncertainty certificate, or hammer/acoustic action model.

For an engaged native pad `(x,y,z)`, key length `L`, top `T`, travel `.010 m`:

```
ell = (y0 + L - y) / L
D = (T - z) / (.010 * ell)
D' = (-z' * ell + (T-z) * y'/L) / (.010 * ell**2)
   = -z' / (.010 * ell) + D * y' / (L * ell)
```

The second term is the **lever correction**. It is not generally zero, and
substituting a fixed threshold for `D` is only valid where `D` equals that threshold.
Every certified closed leaf proves native `contact.on_key` engagement, `ell>0`,
`0<D<1` and the requested strict sign of `D'`. Consequently clipping is inactive
and the derivative is that of actual native `contact.key_depth` on this leaf.
Ownership uses native production edges/black-key occluders, not expanded QA edges.

## API

```python
from blockout.rig.interval_key_depth_rate import depth_rate_stroke
result = depth_rate_stroke(
    graph, candidate, source=16, finger=1,
    window=[1.6549727155108058, 1.6764268903081583],
    direction='increasing', max_depth=24, max_cells=8191)
```

The graph/candidate follow the existing saved native-motion protocol. The candidate
must have finite complete knot positions/velocities/accelerations, strictly
increasing binary64-normalized times, a declared source/digit role and bit-identical
fixed wrist positions with zero wrist derivatives. A nonempty closed window must
lie inside the candidate. The grade covers every original segment/window
intersection. Shared knot positions ensure continuity; physical derivatives are
piecewise/one-sided at knots under the frozen-duration convention. No additional
claim of exact physical-time C2 continuity is made here.

`KeyDepthRateIntervals.classify_depth_rate(controls, finger, pitch, duration, ...)`
is the lower-level complete native degree-five Bernstein-net interface. The
supplied duration must be finite and strictly positive. The control net is
restricted by outward de Casteljau, not a rounded jet refit. Degree-four derivative
controls are `5*(B[j+1]-B[j])/duration`; both net and exact supplied duration halve
on each dyadic subdivision. Analytic pad derivatives include FK, elliptical support
and normalized softmin; support-pole ambiguity fails closed.

`max_cells` is a **per-part** evaluated-cell budget, not a global stroke budget.

## Outcomes and receipts

- `certified`: every nonempty closed leaf satisfies all predicates above.
- `witnessed_violation`: an engaged interior-depth midpoint rigorously has the
  opposite strict rate sign. This is a counterexample, not an all-time violation.
- `unresolved`: uncertain/zero sign, clipping/ownership/pole uncertainty, or resource
  exhaustion. No sample or empty partition can replace a proof.

The stroke result has original segment IDs, physical part endpoints, dyadic leaf
endpoints, outward serialized depth/rate/vertical/correction bounds, counters and
scope flags. No `performance_accepted`, `physical_note_on_certified`,
`native_roundoff_certified` or `full_safety_certified` promotion occurs.

## Reproduce the measured iteration-32 case

Run from `rig_realism`:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_key_depth_rate_trial \
  --bundle artifacts/realism/piano_key_transversality_20261016_iteration31_smoothed_v1 \
  --out artifacts/realism/NEW_UNIQUE_OUTPUT_DIRECTORY
```

Use `...iteration31_baseline_v1` for the baseline. Outputs refuse directory reuse.
The trial checks parent candidate/protocol hashes, retains explicit parent event
receipts, archives current source files, classifies outer 20%-to-80% root brackets,
checks segment/leaf tiling and diagnoses one native central-difference site per
certified leaf. Reverse-direction, exhausted-budget, empty-window and zero-duration
controls are retained. These are research measurements, not a new unit-test suite.

Separate read-only audit, using three native diagnostic positions per leaf and
exact `Fraction` reconstruction of their times:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_key_depth_rate_audit \
  --bundle artifacts/realism/piano_key_depth_rate_20261016_iteration32_smoothed_v1 \
  --out artifacts/realism/NEW_UNIQUE_AUDIT.json
```

This audit does not import/invoke the new classifier; it checks source blobs,
current source hashes, candidate/protocol/parent binding, complete closed tiling,
strict serialized depth/rate ranges, and the actual reverse/budget control receipts.
It is structurally independent but shares native FK and saved source data. Finite
differences corroborate the theorem; they do not establish continuous validity or
independently formalize the analytic interval Jacobian.

## Measured finding, not a universal grade

Both saved candidates certified thumb/source15 and index/source16 throughout their
outer 20–80% windows: **4/4 strokes**, **1,096 leaves**, **2,186 evaluated cells**.
Trial diagnostics: **1,096 sites**, zero failures. Separate audit: **3,288 sites**,
zero failures, with three sites/leaf (midpoint positions overlap the trial; do not
add these counts as independent unique evidence). Source checks: 794 map entries
per bundle, 1,588 across both, with repetitions explicitly counted.

The thumb correction is strictly negative throughout both thumb windows (whose
saved certificate outputs are identical)
(interval union `[-1.37555206764, -0.03217764290] /s`). The index correction enclosure
straddles zero; sampled positive corrections do not prove its all-time sign.
Smoothed index's vertical-only lower enclosure is negative while its actual-rate
lower enclosure is positive: this is interval dependency/lever evidence, **not a
witnessed vertical reversal** or proof of better grace. Bounds are conservative;
comparing their lower ends is not a performance ranking.

Full depression/release, other score events, calibrated action, onset policy,
uncertainty, exterior splices, interhand constraints and grace remain unresolved.
The optional early-depth guard remains a witnessed violation. This grade does not
cancel it or combine the separate release candidate with either tested motion.
