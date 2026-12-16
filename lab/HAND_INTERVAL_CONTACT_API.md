# Interval native-pad held-contact classifier (opt-in research)

Implementation: `blockout/rig/interval_contact.py`.
Optional dependency: `requirements-interval-contact.txt` (`mpmath==1.3.0`).
No production motion or graph-selection code imports this module.

## Contract

`ContactIntervals(rig, rotation, keyboard, dps=30)` creates an independent mpmath
interval context (20–100 decimal digits). `bernstein(q0,v0,a0,q1,v1,a1,h)` forms
six interval Bernstein controls per native coordinate. Coordinates are wrist
translation followed by all native joint angles. Root orientation is fixed.
Each coordinate is a quintic Hermite curve with shared supplied endpoint q/v/a.
`classify(controls, finger, pitch, hitpad, minimum_depth, contact_tolerance,
max_depth=14, max_cells=20000)` grades **one assigned held source** over the
closed normalized segment [0,1]. Digits are zero-based. Call it once for each
held source, splitting at every duty/assignment/policy discontinuity.

Output status:

- `certified`: every closed leaf is enclosed inside every contact predicate.
- `witnessed_violation`: at least one dyadic midpoint has a definitely failing
  predicate. Other intervals may also be unresolved. NOT a claim that the whole
  witness-containing cell fails.
- `unresolved`: no definite witness, but some cells cannot be certified within
  the depth/cell budget. NEVER interpreted as physical failure or admission.

`cells` partition [0,1]; `partition_fraction` sums their widths by classification.
The **witnessed_violation fraction is not failure duration**. Adjacent closed
cells overlap only at endpoints. Max-depth accepted range is [0,40], preserving
exact dyadic partition endpoints in binary64. A positive cell budget is required;
pending cells after exhaustion become unresolved, not discarded. Malformed
coordinate shape, nonfinite controls, bad policies and budgets raise ValueError.
This is not a general untrusted-input interface: callers supply the native finite
rig/keyboard and rotation. It does not synthesize or silently adjust controls.

## Mathematical scope

The certificate is conditional on **fixed binary64 native rig constants**
(including precomputed base frames, offsets, relative rotations, axes, lengths,
interpolated sections and thumb angular samples), treated as exact reals.
Saved endpoint q/v/a and binary64 segment duration h are also exact-real inputs.
Subsequent Bernstein/trigonometric/sqrt/exp/division operations are outward-rounded
mpmath interval operations. It is not a proof about bit-for-bit floating-point
execution or uncertain/measured human skin. A finite scalar-native cross-check
is recorded separately and cannot substitute for interval inclusion.

It encloses `Chain.effector`, not the bone endpoint or `eff_local`: distal
elliptical supports for nonthumbs, the anatomical flesh-hemisphere samples for
the thumb, and the same normalized soft minimum. Subtracting an arbitrary common
exponential shift and centering the weighted quotient do not change its real
value. Rodrigues rotation order and frozen chain-base transforms follow native FK.

Contact follows the exact-real extension of the **existing rig_qa policy**, NOT
`blockout.contact.on_key` (which has different tolerances/edge conventions):

- key rectangle with its existing 10-micrometre edge allowance and key gaps;
- all black-key occlusion rectangles (closed y and open x);
- the supplied digit/formation-dependent front-to-back hitpad band;
- pad z between the full-bed surface minus `contact_tolerance` and the
  minimum-held-depth surface **plus the existing fixed 1e-9 m comparison slack**.

The last allowance is explicit, not a new uncertainty tolerance. In particular,
`contact_tolerance=0` does NOT disable the native +1 nm upper comparison slack.
No claim of ideal zero-slack contact should be inferred at such settings. A
review raised this potential ambiguity; measured runs retain exactly the native
policy rather than relaxing or substituting a different tolerance.

This establishes height consistent with **some inferred key depression** in the
permitted held range. There is no independently prescribed moving key trajectory,
force/hammer/action/audio model, onset accuracy, attack/release certificate,
full-skin certificate, collision certificate, naturalness or full-score acceptance.
A mathematically positive margin is not a robustness or grace grade.

## Reproduction

From `rig_realism`, with the existing numpy/scipy environment and optional pinned
mpmath installed, use a fresh output directory (the runner refuses replacement):

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_interval_contact_trial \
  --roots artifacts/realism/piano_clearance_preparation_20261015_all_digits \
          artifacts/realism/piano_jerk_ablation_20261015_fixed_poses \
  --out artifacts/realism/piano_interval_contact_REPLAY \
  --max-depth 40 --max-cells 8191
```

The runner asserts selected-hand duty coverage, duty-edge splitting, finite
ordered time/coordinates, and unique source roles. It records source/input
hashes, checks them after replay, and compares interval witness sites with an
independent power-basis endpoint solve plus scalar native FK/contact evaluation.
Five tiny coordinate-box FK cross-checks per held segment and 257 scalar replay
sites per held segment are diagnostics only. The emitted certificate depends on
interval enclosure, not those samples. A max-depth-zero budget probe is recorded
as unresolved for each measured segment.
