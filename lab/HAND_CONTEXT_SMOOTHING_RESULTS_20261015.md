# Context, smoothing, and onset grades — 2026-10-15, iteration 12

## Decision

**No new motion is admitted to production.** This iteration adds experimental classifiers and produces reproducible counterexamples to treating smoothness or sampled clearance as complete correctness. Frozen notes, event times, finger ownership, physical limits, and native collision gates are unchanged. The old graph/candidates/costs were not edited.

New findings:

1. A fixed-pose minimum-jerk solution reduces dimensionless integrated squared jerk by **58.9617%** and makes internal jerk continuous to <7e-10, but causes native collisions, lost contact, and joint-position overshoot. Speed/acceleration safety plus better jerk does not imply correctness.
2. A geometry-and-speed/acceleration-only continuation appears locally clear at alpha=0.000732421875, but an independent position-extrema check rejects it: coordinate 15 overshoots its lower bound by **1.914014e-8 rad**. The search's missing position guard was fixed; a fresh, stricter run finds **no nonzero feasible step at 1/4096 line-search resolution**. This is not a proof against every smaller step or every smoothing direction.
3. The prior sampled-clear patch crosses 50% key travel **10.000438 ms early** and 80% **3.588542 ms early** for source 16. Permission to depress a key during the attack-lead window is not onset accuracy. These are geometric proxy timings, NOT calibrated hammer/audio timings.
4. A genuine three-attack, eight-knot context proposal was implemented and independently replayed. The bounded candidate fails geometry, contact, position, speed, acceleration, attack targets, and outgoing insertion. Extending the domain alone did not solve initialization or clearance.

## Frozen protocol and independent grading

The source patch is `artifacts/realism/piano_clearance_preparation_20261015_all_digits/`. Its four anchor times and all position coordinates are held bit-exact for the fixed-pose ablations. New context trials use roles source15/digit1, source16/digit2, source17/digit3; this family already exists in the frozen graph. No fingers, notes, or clock are reassigned. Source pitches are 69, 71, 72.

Native limits remain joint speed 12 rad/s, joint acceleration 200 rad/s^2, wrist speed 1 m/s, wrist acceleration 15 m/s^2. Native contact/environment tolerances, half-open active duties, and inclusive attack-lead/release-tail permissions remain unchanged. Departing held-contact endpoint limits are checked separately from half-open duty membership.

`lab/piano_context_preparation_audit.py` reconstructs power coefficients using endpoint linear systems rather than importing the proposal solver. It uses polynomial roots for scalar and wrist-vector extrema, independently integrates squared jerk, replays native geometry, checks exact events and nextafter event sites, verifies active-source coverage, checks attack targets and departing limits, and recomputes speed-only insertion necessities against all immediate frozen neighbors. Roots are float64 numerical evidence, NOT interval-certified enclosures. Finite native geometry is NOT all-time collision/contact certification.

The `samples` field in the saved audit is the requested uniform-grid count. Actual site counts also include exact events and neighboring floating-point event sites; those added sites explain why failure counts can exceed the saved uniform count. Reported totals below include added event sites and count segment endpoints twice where shared.

## 1. Fixed-position minimum-jerk ablation

Artifacts: `artifacts/realism/piano_jerk_ablation_20261015_fixed_poses/`.

Implementation: `lab/piano_minimum_jerk_ablation.py`. Internal velocities/accelerations are optimized by linear least squares; outer v/a are zero, all q fixed. Three-point Gauss quadrature exactly integrates the quadratic-jerk square up to roundoff. The four-column temporal design has full rank, and the relative normal-equation residual is **4.87838e-16**. There is no physical inequality constraint in this ablation; it is explicitly not an admissible candidate.

Metric: J = T^5 * integral(sum_i((q'''_i / range_i)^2)) dt over the frozen context. The source and fitted curves share T and coordinate ranges, so their costs can be compared without retiming. Original J **6120.203705147902**; unconstrained fitted J **2511.62656910113**; reduction **58.961716%**.

Independent results:

- Maximum internal jerk jump: **6.53017e-10** across all coordinates.
- Peak joint jerk: **9970.3202 rad/s^3**, versus source **43235.7961**.
- Actual scalar speed utilization **0.679803242** and acceleration **0.877312661**.
- Actual wrist-vector utilization **0.205481520 / 0.506330967**.
- Conservative acceleration-control hull **1.50805460**. This hull does not certify acceleration, but actual polynomial acceleration is below the limit; these are not contradictory.
- Native collisions **164/780** sampled sites, all on the last segment; **33** held-contact failures. No unintended-key identity failures in this replay.
- Maximum native environment residual **0.046741686 m**, versus unchanged tolerance **0.0005 m**.
- Minimum held z margin **-0.000119927 m**.
- Minimum polynomial position margin **-0.000349211460 rad**. Coordinates **15 and 16** overshoot their lower bounds between knots despite fixed legal anchor positions.
- Both old frozen boundary obstructions remain, since q endpoints are unchanged.

**Classification: REJECTED**, despite improved jerk and numerical speed/acceleration clearance. Internal C3 does not establish grace, safe geometry, or boundary C3 continuity; outer jerk against preceding/following motion is not certified. No jerk cap or perceptual naturalness calibration is declared.

## 2. Continuation toward the minimum-jerk derivative solution

Artifacts, retained independently:

- `artifacts/realism/piano_jerk_continuation_20261015_guarded_v2/`
- `artifacts/realism/piano_jerk_continuation_20261015_position_guard_v3/`

Implementation: `lab/piano_jerk_continuation_trial.py`. It interpolates internal v/a on one line while q/timing remain fixed. Twelve bisection rounds are a finite heuristic, NOT a monotonic-feasibility or global-optimality proof.

The first completed search checked native geometry, departing contact, and actual speed/acceleration, but **omitted polynomial joint-position inequalities**. It selected alpha **0.000732421875**, with rejected upper bracket **0.0009765625**. J **6114.919639275373**, only **0.0863381%** improvement. Dense independent native replay is clear at **3084 sampled sites**, minimum held z margin **0.0990448 mm**, environment residual **0.496351 mm**. Actual speed/acceleration utilization **0.713135733 / 0.767926693**. Internal jerk jumps remain above **43200**.

However the same independent audit reports position margin **-1.914014e-8 rad**, below its unchanged -1e-10 acceptance tolerance: **REJECTED**. The combined checkpoint initially assumed this candidate's position safety and failed; that failure exposed the missing guard. No tolerance was relaxed.

`BOUND_OVERSHOOT_DETAIL.json` records the mechanism. At the preparation knot coordinate15 is only **9.98165e-11 rad above its lower limit**. The minimum-jerk direction requests outward velocity -0.0473352 rad/s; the tiny accepted geometry-only mixture still has velocity -3.46693e-5 rad/s there. A locally legal pose almost on a hard position bound cannot safely take arbitrary outward derivatives. This explains why derivative-only smoothing needs position-aware constraints and pose slack.

The corrected fresh v3 search includes root-based q extrema. It returns **alpha=0**, rejected upper **1/4096**. Saved q/v/a are exactly the original patch, and independent dense replay reproduces its local native and dynamics grades. **No nonzero smoothing gain is claimed.** The source still fails context insertion and lacks a grace/performance grade.

## 3. Onset proxy versus permission

New code: `lab/piano_proxy_timing_grade.py`, `lab/piano_proxy_timing_replay.py`. New JSON files are appended to the old source artifact directory without replacing its existing evidence.

For source16, independent bisection on direct endpoint-Hermite basis reconstruction reproduces the first power-system/brent-root timings:

| Normalized key travel | Crossing time | Relative to frozen onset 1.677628 s |
| --- | --- | --- |
| 0.5 | 1.6676275616494347 | -10.000438350565 ms |
| 0.8 | 1.674039458037359 | -3.588541962641 ms |
| 0.9 | 1.677697375896927 | +0.069375896927 ms |

Root differences between replays are <3e-14 s, residuals <4e-13 normalized depth. The second replay uses brackets supplied by the first; interpolation and root algorithm are independent, root-existence/completeness is not independently proven. A first attempt incorrectly bracketed the 0.9 crossing before the attack; bisection properly failed because the saved target is about 0.89856, not exactly 0.9 at onset. The retained implementation brackets each discovered crossing instead.

Do NOT choose one convenient threshold and call it sound onset: hammer escapement, actual compliant skin/key mechanics, force, MIDI velocity, and audio synchronization are not calibrated. Source15 begins already depressed in this isolated window, so its first onset is left-censored; late 0.9 recrossings are not evidence of extra audible strikes. This establishes a missing classifier, not a measured audible wrong note.

## 4. Three-attack context experiment

New opt-in library: `blockout/rig/hand_context_preparation.py`; runner `lab/piano_context_preparation_trial.py`. Arbitrary 2..20 increasing knots, shared interior q/v/a, all 23 coordinates free, separate source preparation/attack targets, unchanged native constraints. Optional internal C3 and normalized integrated-jerk objective are implemented but not demonstrated feasible. Outer v/a must be explicitly zero; this is not a universal splice API. Input dimensionality, finite time differences, and active-source coverage are checked. Optional callback atomically preserves partial candidates.

First long run: `piano_context_preparation_20261015_c2`. Stopped after >17 minutes: only callback iteration20/40 progress was printed, no final candidate; last printed scaled margin **-3.445026**. Status inconclusive, not a 140-iteration completed run. Sources and `ABORTED.json` are retained. Persistence was added after this failure; no result was invented from the missing final candidate.

Bounded replayable run: `piano_context_preparation_20261015_bounded_v2`. Eight knots at frozen layers `[0,2,3,4,5,6,8,9]`, 1.45 through 1.85368 seconds. SLSQP **12 iterations**, **125.385 s**, 11,480 local geometry evaluations, iteration limit, no optimizer success. No C3 constraint/jerk weight in this run. Final scaled margin **-16.073618**. Callback's final displayed iterate differs from the optimizer-returned iterate; replay uses saved final PATCH, not PARTIAL.

Independent rejection:

- Speed utilization **1.71395830**; scalar acceleration **10.6544336**; wrist-vector acceleration **13.0406469**.
- Position margin **-0.000514336860 rad**.
- Native geometry fails at **1303/1820** sampled sites including event supplements; held failures, unintended depressions, instrument/self collisions present.
- All three attack targets fail. Departing contact fails for sources15 and16.
- First boundary is outside the frozen domain: initialization **UNVERIFIED**, not automatically legal.
- Outgoing layer10: **0/101** candidates pass displacement/speed necessity. Best ratio **28.2643863**, remaining time **2.632 ms**; zero-end-velocity acceleration/speed necessity best **1406.95550**. This rejects this saved finite insertion, not all redesigned contexts.

The wider problem is difficult and this short run is not evidence of impossibility. No useful larger-context pose initialization or physical feasible interior was found here. Do not repeat long uncheckpointed SLSQP or mistake more knots for more geometric slack.

## Verification, artifacts, and limits

Existing entry point: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. ../mv_tools/.venv/bin/python -m unittest discover -s tests -p 'test_hand_potential.py' -q`: **20 tests OK**. This protects the pre-existing potential machinery; it is not a direct unit test of all new APIs.

Each completed numerical experiment has independent replay JSON. Immutable per-run input-source snapshots preserve the exact code version despite later fixes. `lab/piano_iteration12_checkpoint.py` checks the saved numerical evidence and input hashes; **40 local evidence assertions satisfied**, with `performance_accepted=false`, `host_canonical_checkpoint=false`. This is an evidence inventory, not a bound host acceptance test.

Top inventory: `artifacts/realism/piano_iteration12_20261015/CHECKPOINT.json`; mechanism details `BOUND_OVERSHOOT_DETAIL.json`. Report and explicit evidence are published only through the named iteration12 local manifest. No host deposit is invoked.

Outstanding: all-time nonlinear geometry/full skin, arms/interhand, physical key force/hammer/audio timing, full-score execution, global boundary initialization/insertion, calibrated jerk/naturalness grading. None is silently green. Next work should create clearance and joint-bound slack by changing poses jointly with derivatives across a larger event context, and grade onset against a calibrated action model. Fixed-pose derivative smoothing alone did not produce a new admissible candidate at the tested resolution.
