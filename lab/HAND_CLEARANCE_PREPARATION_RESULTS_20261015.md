# All-digit clearance-aware C2 preparation — measured result, 2026-10-15

## New finding

A bounded opt-in all-digit proposal removes the preceding experiment's sampled
native geometry and unintended-note failures **without changing note times,
ownership, physical limits, or native tolerances**. Independent replay of the
saved patch finds **0 geometry failures and 0 held-contact failures at 3,075
segment/sample sites** (3,073 unique times; shared anchors are counted twice).
The idle fingers now remain at least **1.329732 mm above the undeformed key
surface** at those sites.

This is a **locally sampled-clear patch, not an accepted performance**. A new
boundary grade rejects its connection to **every saved neighboring candidate**
on both sides, even by speed alone. Clearing a local motion does not make it a
usable phrase. No global infeasibility or global optimality is claimed.

## What changed

Added `blockout/rig/hand_clearance_preparation.py`, used only by an opt-in lab
runner. Compared with the preceding wrist/old-finger/new-finger family:

- Free all 23 native coordinates (wrist translation and all five fingers),
  instead of transporting idle pads with locked finger angles.
- Collocate the unchanged native key-envelope residuals, self-envelope margins,
  unintended key-depression checks, held source pad bands, preparation and attack.
- Require idle pads to hover 1 mm above undeformed keys. Use a 0.1 mm held-contact
  inset and a 0.05 mm native-envelope inset at proposal sites. These are stricter
  proposal targets, not relaxed gates.
- Keep shared q/v/a quintic joins, zero boundary v/a, the same source clock,
  scalar joint derivative bounds and Euclidean wrist bounds.
- Use pose-local finite-difference FK Jacobians chained through affine polynomial
  maps. This bounded run used 120,177 local geometry evaluations, rather than
  perturbing the entire trajectory for each global variable.

No production import, graph insertion, note/digit reassignment, old candidate
replacement, old cost change, retiming, physical limit change, invented jerk cap,
or accepted render. Original input hashes matched before and after replay.

Inspection additionally found that idle-pad transport was not the sole collision
source in the old patch: its held index finger also crossed the native key-bed
envelope. Freeing idle fingers alone is therefore not a sufficient repair.

## Recorded bounded experiment

Artifacts: `artifacts/realism/piano_clearance_preparation_20261015_all_digits/`.
Seed: `piano_c2_preparation_20261015_coordinated_v3`, trial 0, unchanged source
15/digit 1/pitch 69 to source 16/digit 2/pitch 71. Digits are zero-based.
Times: 1.578944, 1.656312, 1.677628, 1.754996 seconds (stored float64 values in
`PATCH.json` are authoritative). Duration 176.052 ms; three segments.

Nine collocations per segment, four static prefits with budgets of 100 function
evaluations each, then at most 180 SLSQP iterations. Dynamic solve used about
180.33 s. It stopped at its iteration limit, not solver success. Saved final
scaled constraint margin is -2.79806058e-6: the epigraph lies slightly below its
conservative acceleration hull. This is **not** a physical limit exceedance:
the maximum hull utilization is 0.768015, well below 1. The optimizer's
`proposal_constraints_feasible=False` and `conservative_dynamics_within_limits=False`
remain unchanged in its original result; those flags include solver convergence.
Use the separately reconstructed physical grades below, not a solver status,
for interpreting the saved iterate. No convergence/optimality claim is made.

## Non-compensating grades

These are distinct diagnostics, not an average, learned classifier, or musical
quality score. A good mark cannot cancel a rejected or unmeasured gate.

| Grade | Measured saved-patch outcome | Scope |
|---|---|---|
| Native geometry | 0 / 3,075 failing sites | Finite native pad/section proxy only |
| Source hold contact | 0 / 3,075 failing sites; minimum z margin 0.0978345 mm | Active duties; ownership unchanged |
| Unintended key depression | None at any sampled site | All five pads vs native keyboard |
| Idle pad top clearance | Minimum 1.329732 mm | Digits 0, 3, 4 at sampled times |
| Instrument envelope | Maximum residual 0.487809 mm vs unchanged 0.500000 mm tolerance | Only 0.0121911 mm sampled margin; not zero penetration |
| Self envelope | Minimum margin 0.150217 mm above unchanged tolerance | Not a full triangle-skin certificate |
| Actual coordinate speed | 71.3163% of unchanged limit | Float64 power-polynomial stationary points |
| Actual coordinate acceleration | 76.8014% of unchanged limit | Same independent polynomial calculation |
| Wrist vector speed / acceleration | 24.4168% / 76.8012% | Euclidean vector extrema |
| Joint positions | Within unchanged box; some joints on bounds | No positive anatomical margin claimed |
| q/v/a joins | Maximum reconstruction residual 2.274e-13 | Different units; see detailed JSON |
| Jerk | Maximum joint jerk 43,235.7961 rad/s³; join jumps 43,233.9058 and 43,235.7959 rad/s³ | No jerk limit or grace admission |
| Incoming saved-graph splice | **Rejected: 0 / 152** neighbors meet even speed-only displacement bound | Immediate predecessor layer 2 |
| Outgoing saved-graph splice | **Rejected: 0 / 126** neighbors meet even speed-only displacement bound | Immediate successor layer 7 |
| All-time nonlinear geometry | **Unverified** | Sampling is not a certificate |
| Full skin / other hand / arm / force / audio / naturalness | **Unverified** | Not evaluated |
| Performance / grace acceptance | **Not accepted** | No acceptance command is bound |

The independent audit solves an endpoint linear system in the power basis. It
neither imports the new proposal nor uses its Jacobian. Scalar extrema come from
polynomial roots; vector extrema use stationary points of squared vector norm.
These are numerical float64 measurements, **not directed-rounding enclosures**.

## Comparison with the fixed preceding patch

Both use the same native gates and the same 1,025 sites per segment.

| Diagnostic | Previous coordinated C2 | All-digit native-clearance C2 |
|---|---:|---:|
| Native geometry failure sites | 3,075 / 3,075 | 0 / 3,075 |
| Held-contact failure sites | 0 | 0 |
| Unintended-depression failure sites | 1,536 / 3,075 | 0 |
| Actual coordinate speed utilization | 0.508307 | 0.713163 |
| Actual coordinate acceleration utilization | 0.535030 | 0.768014 |
| Peak joint jerk (rad/s³) | 30,119.895 | 43,235.796 |

The clearance improvement costs dynamic headroom and higher jerk; it is not
uniformly more graceful. This is a paired diagnostic of two saved proposals,
not an ablation proving which variable or optimization choice caused the gain,
and not an error-rate estimate over pieces or human performances.

## Boundary obstruction, independent of interpolation

`BOUNDARY_GRADE.json` compares the saved new endpoint with **every** frozen pose
in the immediately adjacent layer, without excluding any by static geometry,
roles, or costs. Thus even this relaxed superset has no possible speed-bounded
connection. A necessary condition is `abs(q1-q0) <= speed_limit * duration` for
each coordinate, valid for every interpolant satisfying the same speed cap.

- Incoming: 21.316 ms to the predecessor. Best of 152 poses still needs
  **3.6559088005×** the speed cap (coordinate 13, best candidate index 9).
- Outgoing: 2.632 ms to the successor. Best of 126 poses still needs
  **26.6706864589×** the speed cap (coordinate 10, best candidate index 121).

The saved patch also has zero velocity at both ends. The stronger necessary
bound integrates `min(V, A*t)`: displacement cap `A*h*h/2` if `h <= V/A`, else
`V*h - V*V/(2*A)`. This requires no constraint on the far neighbor's velocity.
Best utilizations become **20.5812092× incoming** and **1,215.9887443× outgoing**.
Speed-only rejection already suffices. These bounds reject this patch against
this finite saved context, not all possible redesigned neighboring motions.

The full phrase is therefore still blocked. The next necessary experiment must
expand coordinated clearance through the surrounding event windows and carry
consistent endpoint derivatives, rather than insert this patch, slow the music,
relax the gates, or merely add another smoothing weight. Jerk must then be given
an explicit, justified grade rather than inferred from C2 continuity.

## Reproduction

From `rig_realism/` with the existing local environment:

```sh
export HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.
PY=../mv_tools/.venv/bin/python
# Use a FRESH output directory; original evidence must not be overwritten.
$PY -u lab/piano_clearance_preparation_trial.py \
  --out artifacts/realism/piano_clearance_reproduction_FRESH \
  --max-iterations 180 --collocation-samples 9 --static-iterations 100
$PY -u lab/piano_c2_preparation_audit.py \
  artifacts/realism/piano_clearance_reproduction_FRESH --samples 1025
$PY -u lab/piano_clearance_boundary_grade.py \
  artifacts/realism/piano_clearance_reproduction_FRESH --samples 1025
```

The actual saved run was process 1004, independent audit 1005, boundary replay
1006; all exited 0. Exits are not physical acceptance. One existing regression
entry point ran after the implementation: `python -m unittest discover -s tests
-p 'test_hand_potential.py' -q`: **20 existing tests passed**. Those tests do not
exercise or certify the new optimizer; the artifact replay is the measurement
for this experiment. No broad redundant test suite or new invented performance
test was used. A timed-out advisory architect subagent returned no usable result;
no delegated conclusion is counted as evidence.

Saved protocol hashes cover the frozen matrices/poses/roles, parent patch,
proposal, runner, native model and independent audit implementation. The boundary
grade records its own input/source hashes. `CHECKPOINT.json` is a local evidence
inventory only, not the host canonical loop checkpoint or performance acceptance.
No canonical acceptance command is bound; research continues.
