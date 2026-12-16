# Continuous native upper-key residual grade (opt-in research)

Implementation: `blockout/rig/interval_upper.py`. No production controller or
optimizer imports it. Optional dependency: `mpmath==1.3.0` via
`requirements-interval-contact.txt`. Saved motion and tolerances are not modified.

```python
ci = UpperKeyIntervals(rig, fixed_rotation, keyboard_by_pitch, piano)
curve = ci.bernstein(q0, v0, a0, q1, v1, a1, duration)
grade = ci.classify(curve, finger, environment_tolerance,
                    allowed=[None, pitch1, pitch2, None, None],
                    max_depth=24, max_cells=16383)
```

Coordinates are wrist xyz then all native joint angles; fixed root rotation,
finite native rig and keyboard are caller-supplied. Grade every finger over every
segment and policy piece. Input/budget validation is inherited from
`KeybedIntervals`; five allowed entries must be known pitches or None. Multiple
candidate pitches per finger and duplicate key ownership are deliberately
unsupported and rejected, not silently approximated. `classify` stores this
policy on its instance; do not share an instance concurrently across calls.

## Predicate and scope

This encloses the real-valued extension of the **first, ordinary section block**
of `piano._key_env` in soft mode, NOT its bed, palm/arm or interhand blocks:

- Twelve native `Chain.samples` cross-sections per finger, ellipse lowest z.
- Native vectorized `surface_soft_v`, including white floor/clamp/neighbor mixing,
  both possible adjacent black-key contributions, rail and fallboard blending.
  Do not replace it with the scalar `surface_soft` function: the scalar function
  drops very small black contributions while the vectorized one does not.
- Five native height probes at offsets `.8*(.8*section_width)`.
- QA `rig_qa.pad_on_key` determines if an allowed pitch is pressed. Its exact
  closed/open occlusion inequalities are retained. If pressed, key depth is
  `clip((key.top-pad.z)/max(.010*clip(lever,0,1),1e-9),0,1)`; otherwise zero.
  Uncertain ownership hulls both outcomes, never assumes compression permission.
- Pad give requires a pressing digit, an eligible distal section (or thumb
  phalanx), its complete footprint inside its own key, and no neighboring black
  key obstruction. Unknown branches hull give and zero. Own-key give is NOT
  permitted merely because the fingertip is over some key.
- Native `low > .02 m` skips the ordinary upper residual only. Equality is active;
  a box straddling the boundary hulls the skipped and unskipped branches.
- Margin is `environment_tolerance - max(surface-low-give,0)`. In particular a
  section well above the key has margin equal to the tolerance, not an infinite
  clearance reserve. The caller's tolerance is unchanged and nonnegative.

Frozen binary64 rig constants, endpoints, duration, and reconstructed model data
are exact-real inputs. All subsequent arithmetic uses a local outward-rounded
mpmath context (default 30 decimal digits). This is NOT a proof of every binary64
native execution path, uncertain anatomy, physical collision or key action.

## Three distinct outcomes

`certified` requires all lower margin bounds >=0 on every closed partition cell.
`witnessed_violation` requires a definitely negative upper bound at an exact dyadic
midpoint; its cell width is NOT failure duration. `unresolved` means the depth or
cell budget cannot establish either; it must never admit. All pending cells remain
in the complete partition at exhaustion. Overall priority is violation, unresolved,
certified. Witness display endpoints are rounded outward after binary64 conversion.

## Moving-key temporal policy

`lab.piano_interval_upper_trial` reproduces the QA audit's attack/release allowance
windows, not a physical action trajectory or production thumb-orientation gate.
The runner splits each saved motion segment at every allowance-window edge. It
restricts the same quintic with interval de Casteljau, preserving endpoints and
velocity/acceleration data without resynthesizing the motion. Window constants are
frozen binary64; restriction ratios use outward interval arithmetic. Both closed
neighboring pieces are graded, so a discontinuity is not skipped at its exact
boundary. At coincident closed-window edges it rejects multiple candidate keys
for one digit and any isolated exact-event policy not covered by an adjacent
piece. Such a singleton needs explicit point grading in an extended caller; it
is never silently omitted. Every held source is preflighted by the existing
coverage guard.

## Reproduction

From `rig_realism`, fresh output path required (no clobber):

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
 ../mv_tools/.venv/bin/python -m lab.piano_interval_upper_trial \
 --roots artifacts/realism/piano_clearance_preparation_20261015_all_digits \
         artifacts/realism/piano_jerk_ablation_20261015_fixed_poses \
 --out artifacts/realism/piano_interval_upper_REPLAY \
 --max-depth 24 --max-cells 16383
```

The runner archives source/input bytes, checks unchanged hashes, complete
partitions, and every interval witness against independent power-basis/native
replay. It additionally measures give/skip/white-index/black-search boundaries.
Small-box replay/enclosure and floating differences are diagnostics, not proof of
the interval implementation. A near-zero rail cancellation can differ by about
2e-20 m between the exact-real extension and native binary64 arithmetic; branch
measurements record this explicitly, with a 2e-15 m diagnostic comparison bound,
NOT an extra classification tolerance. Certificate decisions do not use that bound.

This subgrade does not certify mechanical bed, self/full-skin/interhand clearance,
production ownership/actuation, thumb orientation, force/pressure, onset/release,
audio, robust connected phrases or graceful error-free playing. Any failed or
unresolved hard gate must remain separate from a smoothness/style grade.
