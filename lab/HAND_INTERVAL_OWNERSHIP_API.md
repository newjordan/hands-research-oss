# Continuous production spatial-ownership subgrade

Implementation: `blockout/rig/interval_ownership.py`, opt-in only. No production
controller imports this module. Uses the existing pinned optional dependency
`mpmath==1.3.0` and `ContactIntervals`' independent interval context, native pad
FK, quintic Bernstein controls and de Casteljau subdivision.

## Contract

```python
classifier = OwnershipIntervals(rig, fixed_root_rotation, keyboard_by_pitch)
controls = classifier.bernstein(q0, v0, a0, q1, v1, a1, duration)
grade = classifier.classify(controls, finger, pitch,
                            max_depth=24, max_cells=8191)
```

Coordinates are wrist xyz followed by all native joint angles; fingers are
zero-based. The method certifies the exact-real extension of the spatial rule in
`blockout.contact.on_key(..., margin=0)` for a native finite rig and keyboard.
Saved binary64 endpoints, duration and constructed model constants are frozen as
exact reals; subsequent arithmetic is outward rounded at 30 decimal digits by
default. This is **not** a proof of every binary64 execution/roundoff path or of
physical measured skin.

The obligations intentionally differ from `ContactIntervals`' rig-QA policy:

- x lies inside the gap-adjusted closed key rectangle, with **no QA 10-um edge
  allowance**;
- key y-front is included; key y-rear/pivot is **excluded**;
- for a white key, inspect exactly its adjacent MIDI pitches `pitch-1,pitch+1`;
- an adjacent black key blocks ownership on its **closed x boundaries**, included
  y-front, and excluded y-rear. Thus escape in x requires a strict inequality;
  escape at the black y-rear may use equality.

`ownership_predicates` retains a `(margin, strict)` pair per rectangle obligation.
For `strict=True`, certification requires lower endpoint >0, and a definite
failure requires upper endpoint <=0. Non-strict obligations instead require >=0
and <0. Occlusion disjunctions preserve their corresponding strictness. An
interval that straddles a boundary is not accepted from its midpoint.

## Output and safety boundaries

- `certified`: all closed temporal leaves satisfy every obligation and escape
  every relevant occluder.
- `witnessed_violation`: an exact dyadic midpoint definitely fails at least one
  obligation. A witness-containing cell is **not** all failing, and its width is
  **not failure duration**.
- `unresolved`: no definite witness but at least one leaf exhausted depth or cell
  budget. All pending leaves are retained; unresolved never counts as passing.

A budget of one cell/depth zero is permitted and may legitimately certify a
sufficiently narrow or constant safe box. It is not required to fail generically.
The measured moving patches in iteration 16 all return unresolved with that budget.

Inputs require every native coordinate, six finite interval controls per row,
a known digit and key, depth in [0,40], and positive integer cell budget. Invalid
shape/policy/budget raises `ValueError`. The caller is responsible for native
finite keyboard/rig construction. Every held duty must be checked after splitting
at source/assignment/policy discontinuities; the shared trial runner preflights
this through the existing `held_sources_for_segment` guard.

`lower_margin` on a certified cell is a downward-rounded lower bound on the four
**own-key rectangle** margins only. Occlusion escapes are certified separately;
they are NOT included in this displayed scalar. It is not a pad tracking radius,
wrist/joint uncertainty certificate, full-contact robustness or grace score.

## It does not certify actuation

This is spatial ownership ONLY. It does not check z/contact depth, hitpad bands,
keybed, full skin, self/interhand collision, timing, action/hammer/audio or grace.
The production thumb orientation gate in `piano._solved_key_depth` is separate and
not implemented here. The saved held digits in iteration 16 are nonthumbs 1 and 2.
Production key-depth thresholding, duplicate-key ownership selection and score
assignment admission also remain separate. This grade must never replace the
existing QA contact, dynamic, collision or score-duty grades.

## Reproduce the measured saved patches

From `rig_realism`, choose a fresh output directory; replacement is refused:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_interval_contact_trial \
  --roots artifacts/realism/piano_clearance_preparation_20261015_all_digits \
          artifacts/realism/piano_jerk_ablation_20261015_fixed_poses \
  --predicate production-ownership \
  --out artifacts/realism/piano_interval_ownership_REPLAY \
  --max-depth 24 --max-cells 8191
```

Omitting `--predicate` retains the existing `qa-contact` path and its native
policy. Each measurement reconstructs the trajectory independently by an endpoint
power-basis linear solve and calls actual scalar `contact.on_key` at 257 sites per
segment plus every interval witness. Five tiny coordinate-box/native-pad checks
per segment are numerical diagnostics, not a roundoff theorem. Input/source bytes
are saved by SHA-256 under `sources/<digest>` and checked unchanged at the end.
Completed evidence remains under
`artifacts/realism/piano_interval_ownership_20261015_iteration16/`.
