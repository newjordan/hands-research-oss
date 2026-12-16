# Piano hand classifiers — mandatory iteration-15 evidence review

**Status: research reported; performance NOT accepted.** No costly optimization,
benchmark, render, deployment or submission was launched during this checkpoint.
The work reconciles primary saved evidence, fixes a demonstrated coverage bug,
and measures a narrow production-predicate diagnostic. It does not supply a new
motion candidate or claim perfect/graceful playing.

## Literal target and actual delta

The operator's target remains **piano playing with grace and no errors**.
`hands_loop/HANDOFF.md` makes that concrete: no finger/key/self/interhand overlap
in every frame, pedagogically correct fingering and form, comfortable wrists and
hands, and consistent finger/key press, hold and release. For a complete claim,
continuous motion also needs connected score coverage, unchanged physical bounds,
and calibrated onset/release/force or action/audio evidence. There is no externally
bound performance acceptance command and no validated scalar "grace" threshold.

The supported motion improvement in this line of work is **local**, not full-score:

- The coordinated-C2 seed had 3,075/3,075 sampled geometry failures, including
  1,536 unintended-depression reasons. The all-digit clearance patch reduced both
  counts to zero at the same 3,075 segment/time sites.
- The clearance patch covers **1.578944–1.754996 s**, a **176.052 ms** window with
  two held sources and three segments. It has not been inserted into a connected
  accepted performance. Its saved `PATCH.json` SHA-256 remains
  `60b0c6a6e8b567fc10819145445df3512db4523591ae1a6862013ce239c8dc03`.
- Later work strengthened evidence for **that same saved motion**: three all-time
  rig-QA held-pad certificates, fifteen mechanical-bed proxy certificates, and a
  bed-only one-sided wrist-z uncertainty certificate. These are classifier gains,
  not three further improvements in played notes or a new accepted trajectory.
- **This iteration:** the runner no longer silently omits certain short held
  duties; two QA/production ownership counterexamples are explicitly reproduced;
  the unchanged patch has zero strict-production ownership failures at **771
  replay sites**, not an all-time actuation certificate. Historical provenance
  gaps are now visible rather than hidden behind local checkpoint counts.

## Primary sources and reconciliation method

All artifact paths below are relative to `rig_realism/artifacts/realism/`.
The reproducible bounded audit is `lab/piano_iteration15_audit.py`; its saved output
is `piano_iteration15_20261015_audit/RESULT.json`. It reads the patch, protocol,
producer result, independent audit, boundary grade, timing replays, continuous
partitions, sensitivity result and prior local inventories. It validates partition
coverage/status/witness counts and source hashes; it does **not** rerun expensive
interval searches or infer acceptance from process exit.

A separate explicit-root historical audit, `lab/piano_iteration15_provenance.py`,
records **85 JSON artifacts / 680 hash references** in sibling `PROVENANCE.json`.
It includes source snapshots, incomplete attempts and four retained process logs.
Every source-hash check here is a check on available bytes, not authentication of
all historical execution or a machine-roundoff theorem.

### Active claim register

| Claim / artifact | Primary evidence and disposition |
|---|---|
| Locally clear all-digit preparation | `piano_clearance_preparation_20261015_all_digits/INDEPENDENT_AUDIT.json`: 0/3,075 geometry-failed sites; sampled held contact clear. Finite sampling is not complete collision proof. |
| Optimizer reached its limit | Same root `RESULT.json`: 180 iterations, `optimizer_success=false`, scaled margin −2.79806058e−6, `trajectory_admitted=false`. Retained, not relabelled as converged. |
| Position/speed/acceleration pass independently inside window | Independent audit: position margin 0; scalar speed utilization 0.713162687 and acceleration 0.768013781; wrist-vector values also below one. This is a separate polynomial check, not global admissibility or positive robustness at every joint bound. |
| Frozen outer connections fail | `BOUNDARY_GRADE.json`: incoming 0/152 candidates, best speed lower-bound ratio 3.655908801; outgoing 0/126, best ratio 26.670686459. Necessary endpoint transport bounds rule out those frozen neighbors. They do not prove all possible redesigned phrases impossible. |
| Minimum-jerk ablation improves cost but fails | `piano_jerk_ablation_20261015_fixed_poses`: jerk cost 2,511.626569 versus 6,120.203705 (58.9617% reduction); audit has 164 instrument-envelope reasons, 33 source-hold reasons and negative joint-position margin (about −0.00034921146 rad). Rejected. Counts are sampled sites, not notes. |
| Small clearance-only continuation fails position | `piano_jerk_continuation_20261015_guarded_v2`: sampled geometry/contact clear but exact polynomial position margin −1.91401403e−8 rad. Rejected despite tiny error; no limit was weakened. |
| Corrected finite continuation finds no nonzero step | `piano_jerk_continuation_20261015_position_guard_v3/RESULT.json`: alpha 0, rejected upper 0.000244140625. Negative result at tested direction/resolution, NOT a proof that no alternative smoothing exists. |
| Eight-knot, three-attack extension fails | `piano_context_preparation_20261015_bounded_v2`: independent `context_accepted=false`; 1,303/1,799 geometry-failed sites; reasons include 1,213 instrument, 115 self, 1,303 held-contact and 757 unintended-depression occurrences. Reasons overlap and must not be added as disjoint failures. Derivative/position constraints also fail. |
| Attack permission is not onset accuracy | Clearance `PROXY_TIMING_INDEPENDENT_REPLAY.json`: source 16 crosses inferred 50% depth −10.000438351 ms and 80% −3.588541963 ms relative to source onset; 90% +0.069375897 ms. Independent roots reproduced. These are geometric proxies, not measured hammer/audio timing or bound onset requirements. |
| All-time held contact | `piano_interval_contact_20261015_final/RESULT.json`: clearance 3/3 certified; rejected jerk 2 certified + 1 definite witness; scalar replay failures 0/771 and 33/771 respectively. The classifier covers rig-QA contact, not production actuation. |
| Definite rejected-jerk contact witness | Contact result: at 1.696970 s a failing midpoint is reproduced. A witness-containing cell width/fraction is NOT failure duration. |
| All-time mechanical bed | `piano_interval_keybed_20261015_final/RESULT.json`: clearance 15/15 certified and 0/3,855 replay failures; jerk 14 certified + 1 definite mechanical-bed witness and 164/3,855 replay failures. Bed witness at 1.716312 s, about −1.287243 mm signed margin. |
| Bed robustness | `piano_interval_keybed_20261015_robustness/RESULT.json`: all 15 certified under wrist z in [−0.5 µm,0]. A −1 µm translation definitely fails near 1.668860980 s, interval margin −0.390519024 µm, independently native-failing. This does not certify contact under the perturbation. |
| Contact robustness is inadequate | Contact `KNOT_SENSITIVITY.json`: incoming source-16 knot only 0.135068797 nm inside y hitpad band; +1 nm wrist-y fails both interval and native predicates. A positive nominal certificate is not usable multidimensional tracking tolerance. |
| Budget exhaustion does not pass | Saved depth-zero probes remain unresolved; historical contact depth14/20/30 incomplete cells became certified only with depth40 on unchanged motion. Empty failed-attempt output directories are not completed results. |
| Weighted bed policy | Final bed result has tolerance per patch; weight 400, compliance 0.300 mm and residual tolerance 0.0005 imply 0.325 mm allowed geometric overlap, not 0.800 mm and not zero penetration. The five probes/section and 12 sections/digit are finite spatial proxies. |
| Local evidence checks and regression tests | Prior inventories contain 20 (clearance), 40 (iteration12), 103 (contact) and 101 (bed) assertions, all explicitly not host/performance acceptance. Earlier 20-test runs cover pre-existing hand potential, not interval soundness. This iteration ran 28 tests as separately described below. |
| Production unchanged | No patch, source-note times, assignments, production controller, physical bounds or tolerances were edited here; all inspected acceptance/admission flags stay false. Large pre-existing worktree changes were not reset or claimed as this work. |

## Reconciled apparent contradictions

1. **Producer says physical feasibility false; independent audit says local
   derivatives within limits.** In `hand_clearance_preparation.py`, producer
   `conservative_dynamics_within_limits` requires solver success/constraint
   feasibility as well as utilization <=1. It can be false when the solver stops
   at its iteration cap even though separately reconstructed polynomial derivatives
   are within bounds. Preserve both facts; do not use either as full acceptance.
2. **Historical `all_time_contact_certified=false` versus later certificates.** The
   producer snapshot predates the independent interval analysis. It was not
   overwritten. Later narrow certificates strengthen knowledge of the same hash;
   they do not upgrade `all_time_native_geometry_certified` or performance status.
3. **0 sampled clearance failures versus rejected boundary insertion.** Interior
   local correctness and the ability to reach/leave it under fixed clocks are
   different constraints. The frozen outer neighbors still fail necessary bounds.
4. **Source paths in clearance audit mention earlier failing seed.** Those fields
   describe upstream frozen inputs. Its own artifact hashes identify the clearance
   patch being audited. This is not evidence of a switched patch/result pair.
5. **Native contact versus production actuation.** The API already names rig-QA
   contact. This audit gives concrete counterexamples to treating that predicate
   as production ownership, and a bounded saved-patch check rather than claiming
   an actual performance error from a mere scope difference.
6. **Exit zero versus solve.** Retained log 1023 is historical keybed **v1**, not
   final. Log 1025 records the corrected per-root-policy **final** run. Logs 1022
   and 1024 correspond to final contact and robustness results. Saved result paths
   and hashes, not only exits, were inspected. No log is performance acceptance.

## New demonstrated defect and direct fix

`lab/piano_interval_contact_trial.py` previously selected active duties at each
segment midpoint. A long held source over [0,1] plus a second source over [.1,.2]
passes role coverage, but midpoint selection omits the shorter source. The later
assertion only inspects selected duties, so the short hold is never classified.
This is a **runner coverage bug**, not a demonstrated unsound interval enclosure.

`held_sources_for_segment` now checks every positive-length overlapping selected
or assigned duty. It rejects a duty edge inside a segment with `ValueError` and
preflights all segments before interval/replay work. Duplicate/missing records or
roles, nonfinite/invalid intervals and no-held-source segments also fail closed.
Boundary-only contact is excluded from overlap selection; included duties retain
closed endpoint checks. Existing saved clearance and jerk patches both yield
`[[15],[15],[16]]`, so no existing claimed hold is silently dropped in these inputs.
See `HAND_INTERVAL_CONTACT_COVERAGE_GUARD.md` for the corrected contract.

The library's frozen-exact-real interval semantics, predicates and policy were not
changed. Its strongest certificate still concerns exact-real interpolation of
saved binary64 model constants, not every native rounding path or physical skin.

## New QA/production separation measurements

The bounded audit reproduces two synthetic, explicit ownership disagreements:

- A pad **5 µm outside** a white key's gap-adjusted x rectangle passes the QA
  10 µm allowance but fails strict `blockout.contact.on_key`.
- A pad exactly on an adjacent black key's x edge passes QA open-x occlusion
  but fails production closed-x occlusion. The y boundary conventions also differ.

The production path additionally checks thumb pad orientation. The saved held
sources here use zero-based fingers 1 and 2, not the thumb; this is a future grade
requirement, not a newly measured thumb failure in this patch.

Independent native polynomial replay of the saved clearance patch at **257 sites
per held segment / 771 total** found **0 QA ownership failures and 0 strict
ownership failures**. Minimum strict inferred key depths were 0.818389482,
0.847668083 and 0.813232074 for segments 0, 1 and 2. These are dimensionless inferred
kinematic depths, not force or independently simulated key/hammer motion. Finite
sites cannot establish all-time strict actuation; no contradictory saved-patch
failure is invented from the synthetic counterexamples.

## Provenance findings and historical uncertainty

The recent main audit inspects 122 historical references: 120 still match live
files and two refer to the pre-fix contact runner. Both old runner references
match the unchanged archived source in the final keybed run. Old results are
historical results from those archived bytes, not from this iteration's runner.

The wider audit of **85 explicit JSONs** finds **680 references** (references can
repeat the same source/hash):

- **660** match current bytes;
- **20** differ from live bytes; **13** have a matching archived source;
- **7 references / 5 unique historical source versions** do not have a matching
  archive in the inspected roots; **no live referenced path is missing**.

The seven unresolved references are precisely:

- Anchor-continuity `RESULT.json` and `SUMMARY.json`: old
  `lab/piano_anchor_continuity_audit.py` hash `150f1089…` and
  `blockout/rig/hand_continuity.py` hash `aa3cecb5…` (four references).
- Speed-capped-continuity `RESULT.json`: old audit hash `b9bb065c…` and old
  `hand_continuity.py` hash `c283b947…` (two references).
- Pair-preparation `PROTOCOL.json`: old trial hash `dd75b203…` (one reference).

The current files exist; the inspected matching-name snapshot files have different
hashes. **This does not refute those numerical historical reports. It means their
full producer-source reproduction is unresolved from available inspected bytes.**
They must not be used as fully reproducible accepted-motion evidence. Later
position-bounded artifacts and the recent final contact/bed archives remain
separately identifiable. The broader provenance result is explicitly
**`conclusion: inconclusive`**, not rewritten into a green audit. The two earlier
context source changes and the intentionally fixed contact runner are recoverable
from their preserved snapshots. No unexpected performance promotion was found.

## Verification actually executed

From `rig_realism`:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.:tests \
  ../mv_tools/.venv/bin/python -m unittest \
  test_hand_potential test_interval_contact_duty_coverage -q
```

Actual result: **28 tests, OK** (20 pre-existing + 8 focused duty-guard regressions).
The tests protect coverage/selection cases; they do not prove interval soundness.

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_iteration15_audit
PYTHONPATH=. ../mv_tools/.venv/bin/python -m lab.piano_iteration15_provenance
```

Actual results: **133 local evidence assertions satisfied** in the main audit;
wider provenance **inconclusive** for the seven explicit historical references.
Both audit writers refuse to overwrite their result names. The provenance
program's exit zero means the inventory was produced, not that provenance was
complete. Results and command receipts are in
`piano_iteration15_20261015_audit/{RESULT.json,PROVENANCE.json,VERIFICATION.txt}`.
Sources/logs are also snapshotted there. No host canonical checkpoint was invoked.

## Literal remaining target delta and next action

| Required grade | Current state | Necessary next evidence |
|---|---|---|
| Complete source-duty coverage | Corrected fail-closed runner; saved local duties aligned | Keep this precondition on every candidate; split at every duty/policy edge. |
| Actual key actuation | Only QA all-time certificate plus 771 strict diagnostic sites | All-time strict ownership, thumb orientation where applicable, and coupled key response; preserve distinct predicate identities. |
| Continuous full collision safety | Bed proxy certified; upper-key/self only sampled; full skin/interhand/arms unaccepted | Extend continuous guards to upper-key ownership branches and self/skin, then interhand/arm scope. |
| Robustness | Nominal contact y reserve subnanometre; one-sided bed reserve <1 µm | Declare calibrated uncertainty requirements before claiming robust play; jointly move knots and derivatives to create margin in every required predicate. |
| Joined physical phrase | All saved frozen neighbor connections rejected | Redesign a connected wider phrase under unchanged source clock and bounds, not smooth this isolated patch and assume it splices. |
| Smoothness / grace | C2 local structure; jerk ungraded; jerk-only reduction breaks constraints | Agree an interpretable jerk/form/comfort grade and review rendered motion; correctness remains a hard gate, not an average penalty. |
| Musical accuracy | Geometric crossings early; hammer/audio not calibrated | Calibrate onset/release/action/audio measures and tolerances before calling a note timing grade correct. |
| Historical reproducibility | Recent sources recoverable; seven older references unresolved | Locate exact source bytes or perform separately named historical reconstruction; never overwrite old evidence or silently promote it. |
| Full performance acceptance | None; no bound acceptance command | Establish an explicit verifier/coverage contract with operator criteria. Local test/assertion counts never substitute for it. |

**Next action:** resolve/document the historical source limitation as a lasting
boundary, then extend the contact grade to strict production ownership and build
a connected wider-phrase proposal with explicit per-predicate robustness guards.
Do not call the present patch graceful, error-free, production-admitted or complete.
An optional local research manifest is prepared; host canonical checkpoint and
site-ledger synchronization are still required before any host deposit.
