# Continuous held-contact proxy classification — iteration 13, 2026-10-15

## New result

The saved all-digit clearance patch now has an **all-time held-contact native-pad
proxy certificate on all three segments**, rather than only sampled evidence.
This does not admit that patch as a performance: collisions are still only
sampled, outside phrase connections still fail, onset remains a proxy, and
arms/interhand/full-skin/force/audio/grace remain unaccepted.

More importantly, the new grade exposes an extremely fragile direction missed
by the earlier summary of vertical contact margins: at the incoming source-16
knot, the pad is only **0.135068797 nm inside its front-to-back hitpad band**.
An explicit **+1 nm wrist-y perturbation** makes both the interval predicate and
independent scalar native predicate fail, without changing joint coordinates.
A mathematical proxy certificate is not robust contact. The previously reported
~0.092 mm vertical margin did not measure this band edge.

## Implementation and unchanged constraints

Added opt-in `blockout/rig/interval_contact.py` and pinned optional
`requirements-interval-contact.txt` (`mpmath==1.3.0`). No production imports.
The classifier uses 30-decimal-digit outward-rounded interval arithmetic,
quintic Hermite Bernstein controls, de Casteljau subdivision and interval native
FK/elliptical support/softmin. It includes exact existing key ownership, black
occlusion, hitpad and hinged-depth predicates. Shared q/v/a are read, not changed.
No notes, roles, clocks, limits, native tolerances, costs or poses were modified.
The runner and sensitivity measurement hash their inputs before/after.

States are **certified / witnessed_violation / unresolved**. Budget exhaustion
cannot certify or imply a measured violation. A witness-labelled cell means a
failing midpoint exists, not that its entire duration fails. See
`HAND_INTERVAL_CONTACT_API.md` for precise frozen-constant scope and edge policy.

## Measured replay

Authoritative full partitions, knot margins, budget probes and input hashes:
`artifacts/realism/piano_interval_contact_20261015_final/RESULT.json`.
Source: `lab/piano_interval_contact_trial.py`.

Measured max depth 40, max evaluated cells 8,191 per held segment. Actual run:
18.163 seconds on this host; no benchmark or timing optimization claim.

| Saved patch | Segment / source | Result | Evaluated cells | Certified leaves | Scalar replay failures |
|---|---|---|---:|---:|---:|
| all-digit clearance | 0 / 15 | certified | 695 | 348 | 0 / 257 |
| all-digit clearance | 1 / 15 | certified | 631 | 316 | 0 / 257 |
| all-digit clearance | 2 / 16 | certified | 1,213 | 607 | 0 / 257 |
| fixed-pose minimum jerk | 0 / 15 | certified | 337 | 169 | 0 / 257 |
| fixed-pose minimum jerk | 1 / 15 | certified | 1,045 | 523 | 0 / 257 |
| fixed-pose minimum jerk | 2 / 16 | witnessed violation | 95 | 47 | 33 / 257 |

Clearance interval spans stored times 1.578944 through 1.754996 seconds
(176.052 ms). Closed segment endpoints are included in this contact grade; it
does not grade attack permission or release semantics. Scalar replay uses an
independent endpoint linear solve in power basis, then the original native FK
and `rig_qa` predicates. Each of the six segments also passes five native-pad
inclusion cross-checks for tiny coordinate boxes; this is diagnostic evidence,
not an independent formal proof of the interval implementation.

The rejected minimum-jerk patch has a **definite lower-bed-contact failure at
1.696970 s**, normalized segment coordinate 0.25. Its enclosing cell is [0,0.5]
in normalized coordinates. Exactly one interval witness was needed and it was
reproduced by scalar native evaluation. The witness-cell fraction 0.5 must NOT
be reported as 50% failure duration. Its 33 sampled failures are separate evidence.

## Why the shallow result was unresolved, not a physical failure

Historical immutable outputs:

| Run directory suffix | Max depth | Third-segment unresolved fraction | Classification |
|---|---:|---:|---|
| `v3` | 14 | 0.00042724609375 | unresolved |
| `depth20` | 20 | 0.00000667572021484375 | unresolved |
| `depth30` | 30 | 0.0000000009313225746154785 | unresolved |
| `final` | 40 | 0 | certified |

Directories use prefix `piano_interval_contact_20261015_`. Increasing the budget
resolved the thin incoming-knot cell without changing its motion or policy. The
minimum displayed certified leaf margin on the final third segment is
1.184712509e-11 m (a conservative interval lower bound, NOT the actual global
minimum). For segments 0 and 1 the bounds are 1.101695746e-6 m and
2.862616981e-6 m. Bounds compare different spatial predicates and omit occlusion
separation, so do not reinterpret them as a general geometric robustness radius.
All six max-depth-zero/max-cells-one probes are unresolved, never falsely clear.

The preliminary `v1`/`v2` attempts failed on interval API usage; `depth40` failed
an overbroad source-coverage assertion that included the opposite hand. Those
empty output directories are not evidence of a result. Correct coverage checks
now apply to the selected hand source IDs, without dropping active selected
sources. The `v3`/`depth20`/`depth30` source pair is preserved under
`v3/source_snapshot/`; later code adds coverage/probes and increases the allowed
budget. Historical reports were not rewritten and the checkpoint validates
snapshotted original source hashes rather than claiming no source drift.

## Sensitivity experiment (new robustness evidence)

Source: `lab/piano_interval_contact_sensitivity.py`.
Artifact: `..._final/KNOT_SENSITIVITY.json`.
Source 16, digit 2, pitch 71 at time 1.677628 s:

- Native pad y = 0.045999999864931196 m; band = [0.028, 0.046] m.
- Interval unperturbed rear margin = +1.3506879696276692e-10 m.
- Requested wrist-y perturbation = +1e-9 m; stored shift is
  9.999999994736442e-10 m. No joints changed; no motion proposal saved/promoted.
- Shifted native pad y = 0.046000000864931195 m.
- Shifted interval rear margin = -8.649312025108772e-10 m.
- Original native contact and interval inclusion: true. Shifted native contact:
  false; interval definite rejection: true.

This kills the hypothesis that the formerly unresolved tiny cell necessarily
means actual contact loss, but also kills the hypothesis that this saved patch
has meaningful robustness in every contact dimension. No environmental
uncertainty estimate is invented. Even this deliberately tiny perturbation fails.

## Review and verification status

A bounded read-only review found no false-positive mechanism in Bernstein/FK/
softmin/ownership/subdivision within the frozen-constant proxy scope. It flagged
a policy ambiguity: native contact uses a fixed +1e-9 m upper-height comparison
slack even if `contact_tolerance=0`. We retained that unchanged native policy and
explicitly document it rather than calling it ideal zero-tolerance contact.
The certificate also infers a permissible depression from pad height; it does
not prove consistency with an independently simulated moving key.

- Pre-existing entry point: `python -m unittest discover -s tests -p
  'test_hand_potential.py' -q`: **20 tests passed**. These are existing graph/grade
  regression tests, not tests of the new interval implementation.
- Final measured replay: completed with explicit per-segment outcomes above;
  all definite witnesses reproduced, all 19 recorded input hashes unchanged.
- Sensitivity replay: both predicates independently discriminate the 1 nm shift.
- `python -m lab.piano_iteration13_checkpoint`: **103 local evidence assertions
  satisfied**, saved in `..._final/CHECKPOINT.json`. This is an evidence inventory,
  not host canonical checkpoint, performance acceptance or a formal proof.

## Next useful step

Use a vector of per-predicate robustness margins when proposing new trajectories,
not only vertical depth slack or a single aggregate smoothness score. Move q as
well as derivatives to produce real hitpad/joint/clearance slack under unchanged
clock and limits, then extend interval inclusion to collision predicates. Keep
continuous-time correctness, uncertainty robustness, smoothness and musical/audio
timing as separate grades. No certificate here repairs the still-failing outer
phrase connections or establishes error-free/graceful playing.
