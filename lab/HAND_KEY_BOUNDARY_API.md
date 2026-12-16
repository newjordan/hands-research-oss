# Closed clipping-boundary grades (opt-in)

Implementation: `blockout/rig/interval_key_boundary.py`.
Trial: `lab/piano_key_boundary_trial.py`.
Read-only structural/native audit: `lab/piano_key_boundary_audit.py`.

## Why this is a separate grade

Native `blockout/contact.py:key_depth` first checks `on_key`, then returns
`clip(R, 0, 1)`, with

```
ell = (key.y0 + key.l - pad.y) / key.l
R   = (key.top - pad.z) / (0.010 * ell)
F_b = key.top - pad.z - b * 0.010 * ell     # b = 0 or 1
```

While the pad remains engaged and `ell > 0`, `F_b` has the sign of `R-b`.
`F_0 < 0` means **raw depth** is negative, not that clipped depth is negative.
Similarly `F_1 > 0` is a raw saturation/overtravel condition; clipping must not
hide it. The new module does not change native clipping, ownership, travel,
thresholds, scoring, trajectories, tolerances, or the default controller.

Zero-depth acquisition is NOT footprint acquisition: this API requires the pad
already be over the same exposed key on every classified cell, including the
zero-depth prefix. It is not a force/contact/hammer-action simulator.

## Calls and states

```python
from blockout.rig.interval_key_boundary import boundary_event, boundary_window

# Prefix raw below 0, bracket strictly increasing F_0, suffix raw above 0.
event = boundary_event(graph, candidate, source, finger, 0, [t_lo, t_hi])

# Every closed original-segment piece stays below raw depth 1.
unsaturated = boundary_window(
    graph, candidate, source, finger, 1, 'below', [t_start, t_end])
```

`boundary_event` also accepts boundary 1 and direction `decreasing`.
`boundary_window` relations are `below`, `above`, `increasing`, `decreasing`;
the last two constrain **F_b'**, not R' away from F_b=0. Use the separate
`interval_key_depth_rate.py` API for actual unclipped depth-rate grades inside
0<R<1.

All routines require complete finite native coordinates/velocities/accelerations
at strictly increasing binary64-normalized times, a declared known source/digit,
bit-identical fixed wrist coordinates and zero wrist jets. Empty or exterior
windows, noninterior/empty event brackets, unknown boundary/direction, nonpositive
durations and invalid budgets are rejected. The low-level routine takes complete
interval quintic controls and positive physical duration.

- `certified`: all required closed cells prove the declared strict sign/rate and
  native key engagement. Event certification includes full saved-horizon prefix,
  bracket and suffix; not just an endpoint sample or a narrow bracket.
- `witnessed_violation`: an engaged midpoint interval proves the opposite strict
  predicate. This is an existential counterexample, not all-time failure.
- `unresolved`: ambiguous engagement/support, equality, or exhausted subdivision.
  It never promotes to a certificate. Violation overrides unresolved, which
  overrides certified in the existing aggregate-state convention.

Every original segment intersection is restricted from its original outward
Bernstein net, never refitted from rounded interior jets. Subdivision halves both
controls and duration. Leaves tile [0,1] with shared closed endpoints; interiors
do not overlap and there are no gaps. The dyadic coordinates are exact binary64
values for the bounded subdivision depth. Required event ranges must be nonempty.

## Smoothness theorem, not an acoustic grade

At a root of F_b,

```
R' = F_b' / (0.010 * ell).
```

Opposite strict prefix/suffix signs, continuity, and a strictly signed bracket
rate prove exactly one crossing. If the bracket lies strictly inside one original
quintic segment, its root is transverse. Clipping then has a zero one-sided
velocity on the saturated side and a nonzero one-sided velocity on the active
side. Consequently clipped depth is continuous but **not C1** at this root.

`raw_depth_rate_at_unique_root_per_s` bounds the nonzero normalized velocity;
`clipped_depth_not_C1_at_unique_root` reports this implication. It does not make
`status='certified'` a smoothness pass: that status certifies the *event*, which
can witness failure of a separate C1-smoothness requirement. The comparison
receipt makes this grade separation explicit. A bracket crossing an original
knot does not receive the non-C1 conclusion. A zero-rate crossing is unresolved
by this strict transversality API, not proven impossible or invalid music.

This is a frozen-binary64/exact-real nominal geometric model. Endpoint jets use
the frozen binary64 Hermite duration; interval time restriction uses exact-real
saved endpoint differences. No native execution-roundoff, uncertain geometry,
actuator, physical key velocity/force, acoustic note-on or perceptual-grace
certificate is claimed.

## Measured iteration-33 fixtures

Bundles under `artifacts/realism/`:

- `piano_key_boundary_20261016_iteration33_baseline_v2`
- `piano_key_boundary_20261016_iteration33_smoothed_v2`
- `piano_key_boundary_20261016_iteration33_comparison_v1/COMPARISON.json`

Both saved candidates certify one upward zero-depth crossing for thumb/source15
and index/source16, and exclude raw depth reaching 1 on their **own** saved
1.45–1.742628 s horizon. There are 6,736 evaluated cells and 3,404 certificate
leaves across these eight contracts. Neither candidate passes the derived C1
clipped-depth grade. No motion was optimized or modified in this iteration.

The trial records 3,404 native midpoint diagnostic sites, **8 containment
mismatches**, zero opposite-predicate failures. The separate audit records
10,212 quarter/mid/three-quarter sites, **24 containment mismatches**, zero
predicate failures. Maximum surface discrepancy outside the interval is
`4.336808689942018e-18 m`, at stationary thumb holds. Counts include repeated
sites across contracts/candidates; audit counts are not unique new coverage.
These discrepancies were NOT erased, tolerated away, or used to widen certificates.
No hardware-roundoff guarantee follows from the exact-real certificate.

The v1 trials stopped on strict native containment assertions after writing
partial thumb receipts. They remain unchanged. The v2 trials separate native
containment and predicate diagnostics; the classifier itself did not change.

Audit invocation, from `rig_realism` (use a fresh output filename):

```
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_key_boundary_audit \
  --bundle artifacts/realism/piano_key_boundary_20261016_iteration33_baseline_v2 \
  --out artifacts/realism/piano_key_boundary_20261016_iteration33_baseline_v2/AUDIT.json
```

The auditor verifies source blobs/current hashes, original-segment/range coverage,
exact-rational leaf tiling, strict saved bounds, derived root-rate aggregation and
control status/witness consistency; then replays native geometry at diagnostic
sites. It does not import the boundary classifier or call a grading routine.
It shares native FK and Bezier evaluation: it is **not** an independent formal
Jacobian/enclosure implementation or an adversarial tamper-proof receipt format.
No broad robustness/tamper qualification of this new auditor was performed.

The saved motions still do not span the final note's entire duty; there is no
full release certificate here. Unsaturated does not imply the stricter existing
mechanical keybed tolerance or full hand safety. Existing safety, early-depth,
release, interhand, uncertainty, scorewide and musical grades remain separate.
