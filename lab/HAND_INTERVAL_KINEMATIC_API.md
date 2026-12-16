# Continuous kinematic hard subgrade (opt-in research)

Implementation: `blockout/rig/interval_kinematics.py`. Uses the pinned optional
mpmath dependency and the existing quintic Bernstein/de Casteljau machinery.
No production controller or optimizer imports this module.

```python
ci = KinematicIntervals(limits, dps=30)
controls = ci.bernstein(q0, v0, a0, q1, v1, a1, duration)
grade = ci.classify(controls, duration, max_depth=24, max_cells=8191)
```

Coordinates are wrist xyz then native joint angles. The first three coordinates
are translations, not root Euler angles. Bounds must be finite, ordered and of
equal size; coordinate speed/acceleration and root Euclidean limits are positive.
Inputs contain six finite interval controls per coordinate, positive finite
physical duration, depth 0..40 and positive integer processed-cell budget.

The classifier encloses frozen binary64 endpoints, duration and limits treated
as exact reals. Arithmetic thereafter is outward rounded. On each temporal cell,
physical first and second derivatives use Bernstein differences divided by the
cell's physical duration. Root velocity/acceleration use squared Euclidean norms,
not just three independent coordinate limits. A certificate requires every
margin lower endpoint >=0 throughout every closed cell. Definite failure requires
an exact dyadic midpoint margin upper endpoint <0; its containing cell width is
NOT violation duration. Exhausted/pending cells are retained as `unresolved` and
never accepted. Midpoint witnesses evaluate separate position and derivative
control nets, so derivatives are not erased by a constant-position construction.
Witness interval display is expanded outward by one binary64 step.

This is not a proof about every floating-point evaluation path, uncertain
measurements, actuator tracking, geometry, force or grace. Limits have mixed
units; a scalar minimum over position margins is an inventory value, not a
meaningful Cartesian clearance radius. Numerical root finding is independent
corroboration only; it is not the certificate implementation.

Reproduce from `rig_realism`, using a fresh output directory:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
 ../mv_tools/.venv/bin/python -m lab.piano_interval_kinematic_trial \
 artifacts/realism/piano_pose_slack_20261015_iteration18_refine \
 artifacts/realism/piano_pose_slack_KINEMATIC_REPLAY
```

All three segments of the iteration18 diagnostic pose-slack candidate certify
in one processed cell each. Two separate constant/linear controls definitely fail:
an anatomical position outside its box and a root velocity norm above its limit
while each coordinate speed remains below its limit. Independent scalar power
replay reproduces both witnesses. The initial run's archive-path bug is preserved
as a failed exploratory directory; final measured evidence is the sibling
`piano_pose_slack_20261015_iteration18_kinematics_final/`.

Shared candidate knots preserve internal C2 continuity. Candidate endpoint poses
are changed, however: zero endpoint derivatives DO NOT repair external position
seams. It must not be spliced into the original motion without re-solving joins.
Contact, ownership, upper surface, mechanical bed and self-separation are separate
hard grades. No full-score, action/audio, robustness or performance admission is
provided by this API.
