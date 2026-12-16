# Exact finite skin-footprint contact (experimental API)

`blockout/rig/skin_footprint.py` is an **opt-in optimizer aid**, not a playing,
comfort, force or continuous-clearance certificate. It does not modify hand
anatomy, skin, piano, notes, finger ownership, key commands, or audit tolerances.

## Convention

`FiniteSkinFootprint(scene, pitch, edge_margin=2e-6)` uses the finite exposed
convex key-top pieces from `ExposedTopEnvelope`, including white-key notches and
black-key shadow exclusion. Metres internally; a positive signed gap is above
the commanded plane, a negative gap crosses it **inside that usable footprint**.
The minimum includes eligible distal vertices and the complete intersections of
all supplied distal triangles with every footprint piece. For nonplanar quads,
supply both diagonals independently; mixed triangle combinations cannot introduce
a lower point than the union already enumerated. This statement is about normal
support, not about the complete self-intersection audit.

```python
gap = footprint.minimum(points, triangles)  # metres, or None
slacks = footprint.held_slacks(points, [diagonal_0, diagonal_1])
# two inequalities per diagonal: gap >= 0, gap <= 2 micrometres
```

An empty intersection returns **None**, never invented zero/contact. For an
optimizer, that state yields fixed-size negative approach penalties from finite
vertex distances; these penalties are only a heuristic and may stall. A minimum
can move between clip corners/triangles, so the residual is piecewise smooth,
not globally differentiable. All finite supplied material triangles are visited;
no old-pose witness shortlist controls support.

The batched Sutherland–Hodgman routine bounds polygon storage by `3+n` corners,
retains degenerate/vertical XY projections, and uses the scalar clipper's exact
halfspace sign. Invalid nonfinite coordinates, negative indices, wrong geometry
shape, invalid insets and nonpositive bands fail closed with `ValueError`.

## What still needs an independent check

- Hinge inversion by unchanged `skin_key_action` at independently varied depths:
  finite footprint geometry changes with depth, so normal contact at a fixed
  command alone cannot prove matching actuation.
- BOTH/mixed self/interhand surfaces, neighboring keys, instrument solids and
  releases from original source duties. Instrument clearance is not force.
- Actual Blender limit-surface parity/action, off-collocation samples and later
  whole-path source-join jets/body/costume checks. A small model/renderer difference
  can change a marginal action verdict despite passing the looser parity gate.
- Human comfort or naturalness is not established by historical photographs or
  coordinate jerk metrics. No handbook-derived numerical comfort threshold is
  asserted.

`lab/duty_spline_trial.py --surface-contact` switches the optimizer constraint only.
`--initial-from` requires an identical source/window/path and bounded finite native
parameters. `--jerk-budget-from` pins a previously independently audited identical
path and adds **comparative no-increase** selected-hand joint RMS/peak, root RMS
and wrist rotation-chart RMS jerk inequalities; these are soft optimizer terms,
not clinical limits or an acceptance rewrite. A violated budget remains failure.
Pinned infeasible boundary poses still reject BEFORE fitting. Old treatments are
not silently reclassified or substituted.

`--joint-rms-weight W` optionally adds `W * exact_joint_RMS_jerk / 1000` to the
least-squares residual. `W` must be finite and nonnegative; zero retains the
archived objective. Gauss3 integration is exact for the squared quadratic jerk
of this degree-five coordinate path. It is an engineering cost, not a clinical
threshold, SO(3) angular jerk, or hard no-regression guarantee. Root/wrist and
all40 native finite differences are separately measured. It does not alter
independent geometry or original-duty actuation checks.

The [four-treatment experiment](references/surface_contact_20261013/RESULT.md)
finds that a denser grid plus soft comparative budgets is the stronger local
lead, but still fails sampled duties and exceeds motion budgets. Exact clipping
alone and an extra jerk cost both leave unseen neighboring-key penetration.
No version is promoted to the production controller.
