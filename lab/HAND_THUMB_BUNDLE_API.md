# Held-thumb feasibility and conjunctive interval grade

Research-only, opt-in. Added in iteration 21 (2026-10-15). **Not production admission, a splice repair, full skin, physical action, or graceful performance.**

## Why this exists

A thumb-facing certificate is not a conjunction of piano constraints. All 192 active-thumb poses in the frozen Burgmuller candidate bank fail native environment admission. A bounded proposal solver can restore two of three measured seeds without changing the admission thresholds. A small moving segment from one restored seed now has all supported nominal-proxy grades certified together.

## Runtime and reproduction

From `rig_realism/`:

```bash
# Existing local environment has scipy/numpy; the extra path supplies mpmath 1.3.0.
E=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python
export HAND_SCALE=.7284
export PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages
$E -m lab.piano_thumb_feasibility_trial --seeds 3 --max-nfev 250 \
  --out artifacts/realism/piano_thumb_feasibility_REPRO
$E -m lab.piano_thumb_bundle_trial \
  --restoration artifacts/realism/piano_thumb_feasibility_REPRO \
  --out artifacts/realism/piano_thumb_bundle_REPRO
$E -m lab.piano_thumb_bundle_evidence \
  --candidate artifacts/realism/piano_thumb_bundle_REPRO \
  --restoration artifacts/realism/piano_thumb_feasibility_REPRO \
  --out artifacts/realism/piano_thumb_bundle_audit_REPRO
```

Use fresh output directories; runners refuse existing output paths. Numerical dependencies: numpy, scipy and optional `requirements-interval-contact.txt` (`mpmath==1.3.0`). Default model/calibration/environment settings, except the explicit frozen hand scale. No altered tolerances or alternative rig limits.

Measured canonical output names replace `REPRO` with `20261015_iteration21_final`, except the audit uses `piano_thumb_bundle_20261015_iteration21_audit_final`. The bank is `artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid`.

## Library contract

```python
from blockout.rig.interval_bundle import certify_quintic
result = certify_quintic(g, start, end, roles, q0, q1,
                         max_depth=24, max_cells=8191)
```

- `g` supplies the existing native rig, root rotation, keyboard, duties, limits and spec; it does not construct candidates.
- Native coordinates are wrist xyz followed by native joint angles (23 coordinates in this measured model), not Euler root angles.
- Fixed wrist orientation; fixed wrist position, checked byte-for-byte between endpoints. Complete finite endpoints and positive finite duration are required.
- Zero velocity and acceleration at each end; a single quintic connects the positions. No exterior trajectory compatibility is implied.
- Nonempty, distinct, unambiguous source/digit roles. The declared source set must exactly match every duty touching the **closed** interval. Every declared duty must be held throughout the complete interval. Attack/release permissions therefore cannot change inside the supported domain. General changing-role windows are refused, not midpoint-approximated.
- Roles imply exactly one allowed pitch per owned digit; all other pitches are forbidden. No hidden extra roles are accepted.
- Conjoins held QA pad contact, strict production ownership, thumb-facing when assigned, five upper-key checks, five mechanical-bed checks, five forbidden-depression checks, every native finger self-pair and one kinematic check.
- `certified` requires every check to be `certified`. A definite failure dominates; otherwise any unresolved subcheck makes the bundle unresolved. Budget exhaustion is never success.
- In this rig/source case the complete obligation set has 97 entries: 1 contact + 1 ownership + 1 facing + 5 upper + 5 bed + 5 depression + 78 self + 1 kinematics.

The module is a conjunction/orchestrator over the existing interval primitives. Their frozen binary64 constants are treated as exact reals, with outward arithmetic at 30 decimal digits. This does **not** certify every native floating-point operation, uncertain geometry, physical compliance or rendered full skin. Its result explicitly keeps `performance_accepted=False` and `native_roundoff_certified=False`.

## Proposal and independent replay

`lab/piano_thumb_feasibility_trial.py` inventories the saved bank then tries a bounded least-squares feasibility proposal on unique facing-safe seeds, ordered by native environment residual. Its soft penalties and requested-depth envelope are heuristics, not certificates. The actual native gate recomputes depression from actual pad ownership after solving. Solver convergence is not required for a valid measured pose and solver termination is not counted as admission.

`lab/piano_thumb_bundle_trial.py` uses the restored source-15 pose and unchanged segment-3/4 times, proposes small thumb-coordinate changes, finite-screens native predicates and then calls the full interval bundle. Screening is explicitly noncertifying.

`lab/piano_thumb_bundle_evidence.py` separately solves the endpoint-constraint linear system for power coefficients and Horner-evaluates 1,025 poses. It never invokes interval trajectory helpers. Native geometry, joint bounds, facing, and the actual posture-gated key emitter are replayed. The audit independently reproduces all 192 bank inventory reason sets and all three restored-pose verdicts, checks the exact 97-obligation set, verifies contiguous complete saved partitions, checks recorded references, and snapshots/hashes explicit source/input files. This is a cross-check, not a proof of interval implementation soundness.

## Measured limits

The successful movement changes a thumb angle by only -0.001 rad; endpoint thumb-pad displacement is 17.189394 micrometres over 77.368 ms. The restored start differs from its bank seed by as much as 0.1654003234 in a joint coordinate. It cannot simply be spliced into the saved phrase. The held-contact interval lower reserve is only 0.147116 micrometres. Some unused joints remain within about 1e-12 rad of a bound. Negative self clearance inside the preexisting 0.5 mm allowance is retained. These are nominal certificates, **not robustness margins**. Larger motion, connected entry/exit, uncertainty and perceptual grace remain open.
