# Context refit decision — rejected, not integrated

The smooth source-context path and contact-joint refit were evaluated before the
operator rejected increased outward palm rotation. The generated path is kept
for reproducibility but is **not** used in the current piano performance or in
the signed-palm-roll repair.

## Independently observed rejection

Inputs: `artifacts/realism/contact_context_spline_20261014_v2/{PATH.json,
OPTIMIZATION.json,AUDIT.json,MATCHED_MOTION.json}`.

- The optimizer reports success after 77 iterations and positive collocation
  slack. This is not an independent collision certificate.
- The independent left-hand audit passes **48/49** physical samples, not all 49.
  At native site 66 (`t=2.75`), previously unwitnessed triangles intersect key54.
- The matched per-digit material-speed check also finds regressions; the
  all-component local gate is false. The review runner exits 1, correctly
  refusing to render this as an improved playing path.
- A read-only review reproduced a frozen-witness gap: the optimizer's retained
  clearance surrogate is positive at that site while newly discovered
  triangles intersect. Future use would require candidate-driven witness
  discovery and re-solving, plus final full-surface rejection on every diagonal.
- The context interpolator changes both hands' off-grid roots and elbows, while
  the analytical duty/material gate only covers the left. It therefore cannot
  establish a two-hand motion improvement even if its left-hand gate passes.

## Scope and next action

Whole-skin jerk reduction from smoothing the original root was a causal clue,
not an aesthetic instruction to roll the wrist. The operator's later feedback
supersedes any positive visual inference about the existing outward tilt.

The next work is the **signed inward/level posture at the controller before
IK**, followed by actual-mesh both-hand duties and visible roll review. No
freezing the wrist as a playing solution, increasing roll to rescue thumb
contact, rotating already-solved poses, shrinking hands, or manufactured key
travel. The original context research has no full-performance acceptance,
continuous collision proof, human comfort claim, or accepted external joins.
