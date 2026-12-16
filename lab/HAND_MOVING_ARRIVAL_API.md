# Coupled moving arrival, smoothness diagnostics, and evidence-separated grades

Research only. No actuation or production admission. Existing classifiers, note
clocks, fingers, physical limits and tolerances are unchanged.

## Constructive local result

Bundle `artifacts/realism/piano_moving_arrival_20261015_iteration28_followup_v5`
contains the first checked moving-index entry with a movable onset endpoint and
nonzero onset jet. It spans **[1.45, 1.742628] seconds**. This is a local prefix,
not the complete source16 duty, thumb release or full phrase.

- Source15, thumb, pitch69: duty `[1.578944, 1.6776280000000001]`.
- Source16, index, pitch71: duty `[1.6776280000000001, 1.776312]`.
- Thumb permission closes at `1.7576280000000002`, outside this prefix.
- Index permission opens at `1.647628`; synthesis evaluates the forbidden
  left-side pose separately from the newly granted boundary.
- Index continued through65ms after its onset; its next33.684ms are not covered
  by this particular bundle. No end-time or role change hides that omission.

`blockout/rig/interval_entry.py::certify_entry_path` reports `certified`:
**2,306 subgrades, 15,292 evaluated classifier cells, 8,799 terminal leaves**.
No violated/unresolved subgrade. It checks original-segment kinematics, anatomical
thumb, mean-value contact/ownership for active duties, all-digit upper/keybed/
forbidden-depression predicates and78 self-pairs. Every temporal open-interior
policy is checked on its closed restriction, plus all exact musical boundaries
and polynomial-join singletons. Shared knot jets give a nominal C2 path, not C3.

These counts mean different things and must not be interchanged.

## Independent audit

`lab/piano_moving_arrival_audit_v3.py` checks every declared source against current
and archived bytes; reconstructs the temporal policy, polynomial-join boundary
superset, required predicates and gap-free `[0,1]` subgrade leaf coverage. It
independently reconstructs quintics from endpoint Bernstein controls, evaluates
with constant-preserving de Casteljau, then replays native geometry and the
actual gated emitter for BOTH roles. It does not call the production classifier
to generate a new proof. The saved interval result remains the continuous proof;
the samples audit implementation agreement only.

Audit bundle `artifacts/realism/piano_moving_arrival_20261015_iteration28_audit_v3`:
8,208 pose evaluations,zero failures,128 source references checked. Min held
emitter depth:thumb .8005986723261941,index .8195878311688779; minimum required .8.
Sampled peak joint speed9.527503386383627rad/s and acceleration194.03503504586394
rad/s² versus unchanged12 and200 limits. Nominal interval proof independently
checks all kinematic gates. Hardware roundoff,physical onset,uncertainty/full
skin and exterior splice are not certified.

Earlier audit failures are preserved:
1. v1 expected only musical-edge singletons; the real verifier checks polynomial
   joins too. v2 reconstructs that larger set rather than weakening coverage.
2. v2's weighted-sum de Casteljau generated14 spurious position-limit failures
   in a constant thumb coordinate, all at a joint one ULP inside the limit.
   v3 uses `a+u*(b-a)` instead of `(1-u)*a+u*b`, preserving constant coordinates.
   It uses no clipping,tolerance widening or changed motion. Nonconstant
   coordinates are evaluated normally; hardware numerical robustness remains open.

## Grades before grace

`lab/piano_motion_gradecard.py` emits a separate card from explicit candidate,
classifier and audit receipts, checks the candidate/result/source hashes, and
never averages away an unresolved/violated safety predicate. Grades:

1. local nominal safety: `certified` / `witnessed_violation` / `unresolved`;
2. native diagnostic replay: evaluations and failures,not proof;
3. smoothness: physical-unit diagnostics,rankable only after local safety;
4. perceptual grace,physical onset,full performance,exterior splice,uncertainty:
   separate `unresolved` fields unless independently established.

`lab/piano_motion_grades.py` analytically differentiates original quintics,
finds nominal polynomial derivative extrema numerically,and integrates squared
jerk algebraically. These are diagnostic binary64 computations,NOT outward
certificates and NOT calibrated artistic scores. Quantities remain per coordinate:
root in metres,joints in radians; joint jerk rad/s³,integral jerk² rad²/s⁵.
The legacy aggregate join-error summary mixes coordinate units; use the audit's
unit-separated root/joint discrepancy summaries instead.

The first local candidate has joint peak jerk49523.943915610755rad/s³ and maximum
jerk jump78242.26384205942rad/s³. C2 does not establish graceful motion.
`lab/piano_moving_arrival_jerk.py` adds jerk/integrated-jerk/jump penalties only to
proposal generation. It MUST reclassify with the unchanged entry verifier before
being eligible for any smoother-candidate comparison.
`lab/piano_smoothness_compare.py` emits unit-separated pairwise diagnostics with
no pass/perfection threshold. A low metric cannot rescue an unsafe candidate.

## Important source-review errata

- The old `piano_moving_arrival_trial.py` screen reused a thumb-only emitter
  replay and did not gate on its separately returned emitter failures. Treat
  early trial screens as proposals,not two-role emitter evidence. Final v5 uses
  `piano_moving_arrival_refine.py::replay`,which checks both roles,and its independent
  audit uses the actual per-role emitter. The frozen source is retained verbatim.
- `piano_moving_arrival_smooth_give.py` claims its surrogate never adds give where
  native give is absent. That description is FALSE if the pad lacks ownership:
  hypothetical depth/give ignores that discrete ownership gate. All soft synthesis
  surrogates here are NONCONSERVATIVE PROPOSAL OBJECTIVES,not rejection/safety
  certificates. The final unchanged native/interval gates do check ownership.
- One-sided synthesis repair specifically covers this index permission opening,
  not arbitrary role closing. The unchanged verifier checks all policy cells and
  exact boundary singletons; sampled synthesis is never the acceptance check.
- Optimizer budget exhaustion/status0 is not success. v5 used400nfev and is
  accepted locally solely because its separate unchanged classifier certified.

## Reproduction

From `rig_realism`,prefix each Python command with:

```sh
HAND_SCALE=.7284 PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages \
OPENBLAS_NUM_THREADS=1 /home/frosty40/h3_band_TFCV/.venv_blockout/bin/python
```

Use FRESH output paths (immutable output refusal is deliberate):

```text
-m lab.piano_moving_arrival_boundary \
  --resume artifacts/realism/piano_moving_arrival_20261015_iteration28_followup_v4/OPTIMIZATION.json \
  --out artifacts/realism/YOUR_FRESH_MOVING_ENTRY --max-nfev 400 --certify

-m lab.piano_moving_arrival_audit_v3 \
  --candidate artifacts/realism/piano_moving_arrival_20261015_iteration28_followup_v5 \
  --out artifacts/realism/YOUR_FRESH_AUDIT --samples 1025

-m lab.piano_motion_gradecard \
  --candidate artifacts/realism/piano_moving_arrival_20261015_iteration28_followup_v5 \
  --audit artifacts/realism/piano_moving_arrival_20261015_iteration28_audit_v3 \
  --out artifacts/realism/YOUR_FRESH_GRADECARD.json
```

Related explicit continuation experiment: `lab/piano_moving_release_trial.py`.
It optimizes thumb release before its original permission closes,retains the
certified onset prefix,then checks a horizon ending1µs before source17 starts.
That scope does NOT certify source16's closed end or source17. Original saved
thumb motion files are not changed; the continued thumb segment is new motion
and must be reclassified. Read the continuation bundle's real RESULT.json,
not its sampled screen,to determine its status.

## Completed extension and smoothing measurements

The following are three distinct, immutable candidates, not a combined motion:

| Bundle suffix | Horizon (s) | Certified subgrades | Evaluated classifier cells | Terminal proof leaves | Independent native/emitter evaluations |
|---|---|---:|---:|---:|---:|
| `piano_moving_arrival_20261015_iteration28_followup_v5` | 1.45–1.742628 | 2,306 | 15,292 | 8,799 | 8,208 |
| `piano_moving_release_20261015_iteration28_followup_v1` | 1.45–1.776311 | 3,173 | 18,355 | 10,764 | 11,285 |
| `piano_moving_arrival_20261015_iteration28_smoothed_v1` | 1.45–1.742628 | 2,306 | 14,986 | 8,646 | 8,208 |

All three original RESULT.json files are `certified`, with zero unresolved or
violated subgrades. All three independent audits report zero native/emitter
failures, for **27,701 evaluations total**, not 27,701 unique poses. Their respective
source manifests contain128,124,129 verified references; duplicates must not be
called unique files. The extension reclassifies new thumb release motion through
its actual permission closing at1.7576280000000002. It ends at1.776311, exactly the
saved binary64 time1µs before source17 begins: neither source16's closed end at
1.776312 nor source17's onset is certified. Its longer horizon cannot be used for
an unnormalized jerk comparison against the shorter entry.

Same-horizon baseline/smoothed joint diagnostics:

| Quantity | Baseline | Smoothed | Reduction |
|---|---:|---:|---:|
| Integrated squared jerk (rad²/s⁵) | 125823252.62882644 | 112541870.16007887 | 10.5556% |
| Peak jerk (rad/s³) | 49523.943915610755 | 41971.96650923552 | 15.2491% |
| Largest join jerk jump (rad/s³) | 78242.26384205942 | 59003.752231978986 | 24.5884% |

Smoothed native replay min index hold .8199972689707296, sampled speed9.5320023563
rad/s, acceleration194.0133514037rad/s². Limits remain12/200; both candidates
passed the same unchanged continuous gates. Shared jets establish C2 nominal
continuity only; jerk discontinuities and perceptual grace remain unresolved.

## New timing blocker: native permission is not a note-on contract

`lab/piano_emitter_event_diagnostic_v2.py` calls the actual private emitter API
with both role gates. The earlier v1 passed an unsupported keyword and emitted no
result. Corrected v2 found sampled upward half-depth brackets for baseline:

- source15:1.56036978125–1.560399078125s, about18.55ms BEFORE score onset;
- source16:1.66382672265625–1.6638475390624998s, about13.79ms BEFORE score onset.

These brackets are sampled and not continuously certified. Half-depth is NOT
calibrated as acoustic onset. They expose that permission allows preparatory
key depression, not that the original safety certificate is false.

`lab/piano_onset_proxy_guard.py` adds a SEPARATE, explicitly chosen diagnostic
contract: no QA-owned pad below half travel during the preparation window ending
1ms before onset. It preserves the original permission contract/result. Both
baseline and smoothed candidates return `witnessed_violation` for BOTH roles.
An existing outward interval depression predicate establishes the witnesses;
`lab/piano_onset_proxy_witness_audit.py` independently reconstructs Bernstein
poses, checks native QA ownership/half-depth and calls the actual gated emitter:

| Source | Witness time (s) | Lead before score | Baseline emitted depth | Smoothed emitted depth |
|---|---:|---:|---:|---:|
| 15 | 1.563444 | 15.5ms | .6085734939526756 | .6085734939526756 |
| 16 | 1.66647 | 11.158ms | .5764008875299741 | .5766140577652832 |

These four witness replays are separate from the27,701 zero-failure native safety
replay evaluations: they intentionally establish violations of the additional
onset-proxy guard, not failures of the original native safety contract.

`lab/piano_motion_gradecard_v2.py` combines explicitly hashed safety,audit,guard
and witness receipts without blending the grades. It reports:
- local nominal safety:`certified`;
- optional no-early-half-depth guard:`witnessed_violation`;
- combined local-safety-plus-declared-onset-proxy:`witnessed_violation`;
- smoother score cannot offset the timing violation;
- actual acoustic onset,perceptual grace and whole performance:`unresolved`.

The guard's present audit format supports witnessed rejection only; it does NOT
validate success from an incomplete horizon or promote a missing query to a pass.
The1ms cutoff and.5 depth are explicitly diagnostic choices,not silently relaxed
musical tolerances. Actual hammer/action/note-on calibration is still required.

Next productive task: synthesize position,velocity,acceleration at a chosen
pre-onset threshold bracket AND at onset,with full continued holds/release,then
reclassify all existing gates plus the independently named timing proxy. The
saved thumb preparation itself crosses half-depth early,so merely fixing the
index or lowering jerk cannot repair both onset proxies. Retain original note
clocks and reclassify any retimed/reconstructed thumb motion. Do not infer that
an added proxy is the real instrument's acoustics.

## Conditional 1ms-guard endpoint obstruction; centered experiment NOT promoted

A necessary full-speed reverse query fixes the SMOOTHED index onset pose and
wrist,permits all terminal index velocities in[-12,12]^4,then asks whether a path
can avoid QA-owned half-depth at the saved time1ms earlier. Other digits are
irrelevant to this pad-only necessary predicate. The original outward interval
arrival classifier at8191 cells left6 regions unresolved. An opt-in centered-pad
experiment (`blockout/rig/interval_pad_mean.py`) was tested,not installed as a new
default. At32767 budget it returned `certified_infeasible` after16781 evaluated
cells,8391 excluded leaves,zero unresolved. Crucially,the PAIRED original natural
pad classifier at the SAME32767 budget produced a byte-for-byte identical result.
Therefore no centered-enclosure gain is established; budget alone resolves this
query,and the original natural-enclosure certificate is the retained baseline.

Baseline bundle:
`artifacts/realism/piano_moving_arrival_20261015_iteration28_onset_reach_baseline_v1`.
Paired measurement:
`artifacts/realism/piano_pad_enclosure_20261015_iteration28_comparison_v1`.
`lab/piano_onset_guard_reach_baseline.py` refuses any mismatch between the complete
paired original result and prior experiment before making a fresh immutable copy.
`lab/piano_onset_guard_reach_audit.py` independently checks the90-digit Decimal
full-speed reverse box and exhaustive leaf topology,and replays every leaf center
plus16 corners through native QA and actual permitted emitter. Experimental copy
completed142647 evaluations,zero diagnostic failures,min native half-depth excess
.002179340744398236m,min emitted depth.7761546633626202. Baseline's separate audit
is separately recorded; do not conflate repeat evaluations with unique poses or
use samples as the continuous proof. The full-speed reverse interval exclusion is
conditional to this exact endpoint,fixed wrist,limits and chosen proxy threshold;
not universal onset impossibility or acoustic calibration.

Consequence:another route to this SAME smoothed endpoint cannot satisfy the
additional1ms half-depth guard under the existing bounds. Change endpoint / classify
wrist motion,or calibrate a real action/onset contract. The original native-safety
certificate still stands. A blanket1ms guard is not automatically attainable or an
instrument fact. Preparation permission itself remains unchanged.

Centered diagnostic details:1632 finite-box/native samples,zero nonzero-box
containment failures,finite-difference directional derivative discrepancy
1.3285116930161767e-11. Original singleton strict-native-containment attempt failed
because native binary64 and exact-real pad differ by1.0408340855860843e-17m; v2
reports that discrepancy separately and claims NO hardware-roundoff proof. The
opt-in mean enclosure is mathematically reviewed via integral directional derivative
on hull(Q,c),but not promoted as a demonstrated classifier improvement. Existing
native skin-pad regression passed1 test with pre-existing ResourceWarnings.

Baseline audit completed at
`artifacts/realism/piano_moving_arrival_20261015_iteration28_onset_reach_baseline_audit_v1`:
122 source references,142647 native/emitter evaluations,zero diagnostic failures;
min native half-depth excess.002179340744398236m,min emitted depth.7761546633626202.
Its result hash is exactly the paired result hash. These repeated evaluations are
separate from the experimental copy142647 and constructive27701; no unique-pose
count is claimed.
