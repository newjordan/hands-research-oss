# Mean-value thumb contact enclosure (iteration 23)

Research-only, opt-in refinement of the nominal native-pad contact classifier. It does **not** change production motion, emitter policy, source timing, fingering, limits or tolerances. It does not admit a complete performance.

## API

```python
from blockout.rig.interval_path import certify_path
result = certify_path(g, times, roles, coordinates, velocities, accelerations,
                      contact_method='mean_value',
                      max_depth=24, max_cells=8191)
```

The default `contact_method='natural'` retains the prior enclosure and result format. Unknown methods raise `ValueError`. All existing fixed-root, fixed-wrist, complete-held-role and input-budget restrictions still apply; see `HAND_C2_HELD_PATH_API.md`. The opt-in result adds `contact_enclosure: mean_value`.

`MeanContactIntervals` in `blockout/rig/interval_contact_mean.py` specializes the thumb only. Other digits retain natural bounds. `ContactIntervals.enclose(controls, finger)` is the new extension point: its default is exactly the former `pad(box(controls), finger)` expression. Midpoint witnesses are unchanged.

## Mathematical contract

On each *local* quintic cell, interval de Casteljau controls enclose the trajectory. Derivative controls `5*(b[i+1]-b[i])` enclose `dq/du` for local `u in [0,1]` (not physical seconds). An interval forward derivative propagates through native-chain Rodrigues rotations, offsets and the same 36 frozen anatomical thumb-pad points.

For constant shift `s`, constant reference `r`, temperature `tau=.0015`, points `P` and their derivatives `D`:

```
w = exp(-(P.z-s)/tau)          dw = -w*D.z/tau
T = sum(w)                    dT = sum(dw)
N = sum(w*(P-r))              dN = sum(dw*(P-r)+w*D)
pad = r+N/T                   derivative = (dN-(N/T)*dT)/T
```

Shift and reference cancel from the exact normalized pad. They may differ between midpoint and whole-cell evaluations without changing the mathematical function. The derivative uses full interval boxes, not finite differences or a single sampled Jacobian. The componentwise integral mean-value enclosure is

```
pad(cell) subset pad(midpoint) + [-.5,.5] * derivative(cell).
```

Intersect this with the prior natural enclosure. A disjoint intersection raises `ArithmeticError`; it is not a pass or a fallback. The argument uses convex derivative boxes, not a fictitious common scalar MVT point for every output component. Subdivision, hard contact predicates, midpoint violation witnesses, and unresolved budget outcomes remain unchanged.

All calculations retain the existing frozen-binary64/exact-real, 30-decimal outward interval scope. This does not enclose native floating-point error, model uncertainty, skin deformation or physical piano action.

## Reproduce the measured experiment

From `rig_realism/`, use a fresh output directory:

```bash
E=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python
HAND_SCALE=.7284 PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages \
  $E -m lab.piano_thumb_mean_trial \
  --out artifacts/realism/thumb_mean_REPRO_v1
```

Defaults load the unchanged larger iteration-22 candidate in `piano_thumb_path_20261015_iteration22_v1` and the frozen `piano_potential_matrix_20261015_burgmuller_grid` protocol. Nothing is optimized or rescaled. Native/emitter replay is independent of interval trajectory evaluation: it solves power-basis coefficients and evaluates the native geometry and actual strictly gated emitter at 4,098 pose sites. It is diagnostic, not continuous proof.

Canonical output: `artifacts/realism/piano_thumb_mean_20261015_iteration23_v1/`. `RESULT.json` retains all 194 continuous obligations and leaf partitions; `AUDIT.json` records replay, derivative/enclosure diagnostics, controls and 116 explicit source/input hashes; content-addressed snapshots are in `sources/`. `INTEGRITY.json` records a subsequent current/archive hash check and exact equality of the 192 noncontact subgrades against the saved natural-enclosure result.

The unchanged 0.3569734 mm gesture now certifies 194/194 obligations instead of the saved 192 certified + two unresolved contact grades. This is approximately four times the travel of the previously certified contracted gesture, not four times the movement of an entire phrase. Both contact classifications use 374 evaluated cells in total, versus the saved natural result's exhausted 16,382. A deliberately raised pad witnesses contact failure, excessive velocity witnesses a kinematic violation, and a one-cell budget remains unresolved.

Native pair clearances retain the pre-existing **-0.5 mm** tolerance: a replay minimum of -0.05179 mm is permitted by that nominal proxy; do not describe this as proof of strictly positive physical separation. The measured native contact reserve is about 5.31 micrometres, and the weakest continuous contact margin only about 41 nanometres. These are not uncertainty/robustness guarantees.
