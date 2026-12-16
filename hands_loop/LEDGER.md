# Piano hands loop: ledger

One row per iteration. Pieces: CDL = Clair de Lune 30 s (`--dur 30`), KS = full Knight's Suite. Hand: mpfb unless noted.
Columns: pen = finger-frames >1 mm inside a key (max mm); reach = pressing frames with the fingertip >3 mm off its key; cross = non-thumb crossed pairs; splay = over-splayed; pad = strikes in the hit pad. Add columns as new checks land (hand-to-hand, mesh overlap, form, contact).

| iter | time | change | CDL pen | CDL reach | CDL cross | CDL pad | KS pen | KS reach | KS cross | KS splay | KS pad | frames looked at / verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 10-08 23:29 | v11 MPFB hands (baseline files in baseline/) | 5 (3.2) | 8/3140 | 13 | 96.2% | 759 (63.2) | 6299/23100 | 1001 | 3511 | 82.0% | site section "Real rigged hands: MPFB2 (v11)" |
| base-m | 10-08 23:29 | same code, mannequin hand (control) | 1 (1.0) | 0/3140 | 16 | 96.3% | 99 (20.5) | 5483/23100 | 540 | 3304 | 82.6% | |
| rough-60s-status | 10-14 12:57 | 60 s rough status render (KS 260–320 s, native .7284, physical warmup) published to site | — | — | — | — | 5336/6162 reach (237mm pinky) | — | 170 | 0 | 95.8% hitpad | site section "Piano status: 60-second rough render"; pen 2536/14880 (15.2mm), hands overlap 5, posture clean (0 outward-roll, max roll 3.0°) |
| reach-investigate | 10-14 14:10 | reach blocking: tried ROLL_STAGGER, _place outer-anchor, faster hand spring, wrist leap-lead. Chopin probe reach 403→402..409 (no gain); pen 197→184 (kept ROLL_STAGGER+place). Confirmed structural: rapid leaps need >0.6m wrist travel in <50ms; two-finger-same-key overlap (100 frames); IK-level reach is the real fix. Kept: ROLL_STAGGER=True + _place outer-anchor (pen down). Reverted: spring/lookahead (no reach gain). | — | — | — | — | 403/487 (probe) | — | 10 | 0 | — | test_piano_plan 15/15 OK; reach unchanged, needs IK/solve-stage work |
| reach-final | 10-14 14:40 | reverted IK leap-hold (no effect; roots/qprior path overrides). Net kept this leg: ROLL_STAGGER=True + _place outer-anchor (Chopin probe pen 197→184, reach unchanged 403/487). Reach is IK/solve-stage and structural (wrist >0.6m leaps <50ms); not movable by planning tweaks. Next: IK-level contact-lock with a real fixed root, or per-frame reach export to localize. | — | — | — | — | 403/487 (probe) | — | 10 | 0 | — | test_piano_plan 15/15 OK |
| reach-deep | 10-14 15:30 | Deep reach investigation. Measured: wrist 211mm from its OWN planner target during pinky leaps (key92 x=.435 -> target .389, actual .14) and never approaches across a 5s hold; wrist peaks 0.014m/frame then REVERSES despite a 29cm gap. Ruled out by experiment: LEAP_V leap-relief (1e9/1.4/0.8 all -> reach 402-403/487, no gain), hand spring, leap-lead, _place anchor, IK leap-hold. Conclusion: binding constraint is in the whole-hand wrist SOLVE, not the planner or smoothing. Kept: ROLL_STAGGER=True + _place outer-anchor (pen 197->184 on probe). All else reverted. | — | — | — | — | 403/487 (probe) | — | 10 | 0 | — | test_piano_plan 15/15 OK; reach needs wrist-solve contact anchoring (P-bound by contacts), a structural change |
| wrist-lead | 10-14 16:20 | distance-scaled wrist leap lead in hand_track (dur = max(0.12, move/0.9+0.05, capped 0.9*gap)): hand starts big moves early at ~0.9 m/s travel. Chopin probe reach 403->398, pen 197->196; Czerny unchanged 456. Principled, no regression. Kept. | — | — | — | — | 398/487 (CDL probe) | — | 10 | 0 | — | test_piano_plan 15/15 OK |
| hold-drift | 10-14 16:50 | tried wrist drift toward next note during long holds (free wrist while finger holds) -> Chopin reach 398->412 WORSE, pen 196->200. Reverted. Held fingers need the wrist anchored; drifting breaks contact. Net kept remains: ROLL_STAGGER + _place anchor + leap-lead (Chopin 398/487, pen 196). | — | — | — | — | 398/487 | — | 10 | 0 | — | test_piano_plan 15/15 OK |

| matched-science-20261015 | 10-15 | Four matched solver/wrist variants rejected by fresh Mozart/Rach gates; corrected previous9%hit claim to106/234physicalonsets and1355/5435holds. Strict source timing bug fixed (.005->.205 delay prevented,2046notes retained,10reversedgroups->0). NOT a motion win: Rach pen142->207 after original duties restored. Baseline timestamped minute live; new minute job727 running. See PIANO_20261015_FINDINGS.md. | — | — | — | — | KS96/96,Moz408/435,Rach402/455 | — | 16plan tests green | 0acceptedmotioncandidates | — | Source-fidelity gain only; same-finger holds and raw23-note overlaps remain explicit failures |

| phase-hierarchy-20261015 | 10-15 01:30 | Opt-in source-duty-first whole-hand solver: onsets13→17/20,9→12/15,4→6/12 on Burgmüller/Clementi/new Mozart176.25s; holds49→55/65,34→46/60,20→29/49. **Reject all3:** penetration184→202,221→169,97→105; p95jerk135.8→149.3,207.0→208.8,146.8→162.9. Pipeline loss:45/62 and38/51 visible duty targets under3mm passA lost after wrist smooth+fixed fingers. | — | — | — | — | — | — | — | — | — | 8constraint tests OK; actual2s matched MPFB preview+sampled review, neither natural. No production promotion. See PIANO_HIERARCHY_20261015_REPORT.md; no jobs left. |

| temporal-root-20261015 | 10-15 02:05 | Same-frame seed correctness fixed;8existing+3focused testsOK. Weak prior rejected (>2xjerk). Temporal wrist refit Burg attacks13→19/20,holds49→60/65; Brahmsholds30→34/185. Both REJECT:pen184→231/197→340,jerk136→199/169→240. Visible native ellipse residual also worsens31→91,97→235/480 despite capsule metric mismatch. Worst idle-digit keyboard collision evidenced. | — | — | — | — | — | — | — | — | — | Actual96newBlenderframes;2s48fmatchedtimestampedvideo+sampledreview,no convincing naturalness gain.No model/defaultprior/minute/site changes.See PIANO_TEMPORAL_ROOT_20261015_REPORT.md. |

| idle-coordinate-20261015 | 10-15 | Exact contact-preserving idle-only repair: native idle67→41/96→54/10→5, p95jerk199→169/240→223/213→211 on Burg/Brahms/freshChopin. All48frame actualsurface counts down;4Blenderlevel2paritysites<0.001mm. | — | — | — | — | — | — | — | — | — | NOTpromoted:p95jointspeedup,Chopinlocaltrianglepair+36;inheritedactivefailures. Actual2s96Blenderframes exportverified/presented,visiontimeout meansnaturalnessunreviewed. See PIANO_IDLE_CLEARANCE_20261015_REPORT.md. |


## 2026-10-15 continuation: velocity-safe idle projection and source-duty feasibility

- New opt-in lab tools: `rig_realism/lab/piano_idle_velocity_projection.py`, `rig_realism/lab/piano_duty_feasibility.py`. No default/model/MIDI/minute render changes this iteration.
- Full report: `rig_realism/artifacts/realism/PIANO_VELOCITY_AND_DUTY_20261015_REPORT.md`. Read this first before more tuning. Final measured projector v4 in `idle_velocity_{dev,validation,chopin}_20261015_v4/`, all source snapshots/hash identical.
- Final guards preserve pointwise original joint-speed increments, active/prep/release digits, roots/body/keys/clocks, per-solid triangle counts, full sampled skin and both collision proxies. Frozen prior idle proposal is only a target. Near-zero skin gain once all guards applied: dev vertices 8133→8133, Brahms 37775→37775, Chopin 4406→4392. Tri pairs 76168→76168 / 281219→281200 / 50375→50140. No per-hand-frame triangle regression. Native envelope 91→90 / 235→234 / 68→68; capsule 139→139 /168→168 /78→77. Contacts unchanged. p95/peak speed+jerk unchanged but Chopin median pad jerk worsens 23.8232→24.1637. No promotion.
- Earlier v3 passed actual-skin gates but native envelope dev 91→92: guards need both, not either. Pointwise zero-speed equalities caused SLSQP native segfault in v2 Brahms; null-space elimination in v3/v4 avoids observed path. v1 sorted-speed guard rejected all; v1 Chopin bad-path/retry logs are failures, not evidence.
- Significant new independent bound: all two-hand ownership partitions of original interior duties, <=5 keys/hand, minimize max hand span. Chopin 8/48 sampled frames require >=199.75mm vs model 190mm. Clip event sweep infeasible time .3330104167s. Full-score sweep: Chopin 52.9954424771/217.809428s (450 elementary intervals), Brahms 10.7475/279s (34), Burgmüller 0/26.052576s. Model necessary-condition bound, NOT universal human impossibility. Do NOT enlarge hands or shorten source to hide it.
- Fresh Chopin current assignment has 19/48 same-finger overlapping-source-duty frames. At f2/97.323104s R digit3 holds both pitch68 and76. Isolated local strict _hand_score under existing ownership remains infeasible both hands; retains/reports conflicts. Burgmüller/Brahms sampled windows have 0 span-bound failures and 0 finger-conflict frames: their missed contact is still a separate IK problem.
- All 3 MIDIs have zero CC64. Explicit key-action/pedal evidence is needed, not invented sustain. `duty_bound_{dev,validation,chopin}_20261015_v3.json` has exact event sweep, hashes, CC64 context. Code implements enumeration+breakpoint sweep; no notes modified.
- Actual new Blender candidate rendered; matched baseline prior render confirmed exact same motion except cameras. `idle_velocity_visual_20261015_v4/comparison.mp4`: 48f/24fps/2s/1920x700, decode errors0, source identity checked. Sampled VLM review returned this time: no convincing naturalness improvement; cannot assess motion stiffness from3stills. REVIEW.json corrects its guessed clip length and unjustified index attribution (only dev R thumb changed). Presented in Stage.
- Existing compatibility test_hand_constraints 8/8 and separate test_physical_key_plan strict_hold_conflicts...1/1 pass. They are not candidate-performance certificates. Independent all-96-hand-frame skin audits finished. `idle_velocity_20261015_FINAL_AUDIT.json` summarizes direct pointwise/sorted speed and local skin deltas; `idle_velocity_20261015_REPRODUCIBILITY.json` hashes dependencies/assets.
- Next: stop blind idle-weight tuning. Upstream source/key-action admission plus explicit pedal semantics for literal infeasible duties; independently solve a span-feasible missed active-contact passage with coupled wrist+active digits+actual skin and motion guards. Final all-guarded idle projector is diagnostic, not a visually useful solution. No task completion / naturalness approval.


## Phase/skin transition continuation — 15 October (research iteration5)

Report: `rig_realism/artifacts/realism/PIANO_PHASE_SKIN_20261015_REPORT.md`.
Evidence: adjacent `PHASE_SKIN_EVIDENCE_20261015.json`.

- New local static witnesses: Burgmüller R f18/current thumb A4 reaches0.8450791 skin-derived travel vs baseline0.2544649, zero selected-hand/instrument triangle intersections and zero both-diagonal/mixed self-crossings vs baseline413. Original model/clock/source duties, other hand and nonselected frames unchanged. All7 selected-hand static gates pass. Separate R f19 ring E5 witness reaches0.8496624, likewise0self/0instrument crossings and no unintended >=half-travel key. NOT trajectory/performance/naturalness acceptance.
- Exact failure localization: baseline413 and first coupled candidate434 mixed-diagonal crossings are intradigit folds (middle/ring proximal-middle), not interdigit collisions. Open-PIP pose-search restriction removes them. Restriction is not anatomical remodel or human-calibrated style. Soft witness continuation alone worsened folds; rejected.
- Actual Blender open-PIP f18 comparison rendered/presented. Production L2 evaluated parity:56338vertices, max0.0007022148mm vs unchanged0.01mm tolerance. Still only; VLM previous comparison attempt timed out. Naturalness unreviewed.
- Contact bridge is a decisive failed experiment:0.125s native cubic smooth bridge,9sites, zero measured self/instrument intersections at9/9; original firm hold fails at7/9 (all7interior). Correct cubic peak joint speed7.28148377rad/s <12, so velocity-feasible smoothing does not preserve held contact. Original RESULT mislabeled quintic/use1.875; immutable CORRECTED_RESULT fixes analytical coefficient1.5; geometry/contact unchanged.
- No controller/model/default/render promotion. New lab sources piano_phase_skin_refit.py, piano_phase_skin_audit.py, piano_phase_transition_probe.py. Tests actually run:hand_constraints8/8; distinct self-witness machinery7/7. Final artifact cross-check explicitly passes2static witnesses and rejects trajectory7/9.
- Next: contact-manifold trajectory/collocation while retaining thumb source hold and preparing ring through finite white-key corridor; actual complete-skin/no-accidental-note/temporal/source-join gates before moving visual review and fresh-song validation. Do not blend good endpoint poses as if that certifies the transition.
- Retained failed diagnostics include import/export errors and post-gate diagnostic filename collision; not green verification. Earlier solver hashes were read after live source edits; current runner captures solver/input bytes before solving, exports captured source, detects mid-run source changes. Final source snapshot folder phase_skin_sources_20261015; not proof earlier versions executed byte-identically.

## 2026-10-15 — iteration 6: contact-preserving preparation and exact triangle blind spot
- Fixed-root right ring preparation on Burgmuller f15..18 (10.098664–10.223664 s): all 9 quintic samples retain literal A4 >=.8; zero both-diagonal self crossings / instrument triangle hits; no off-duty key >=.5. Peak joint speed9.06365 rad/s; local source joins NOT validated. Actual Blender/CPU L2 parity <=.00090943 mm.
- Close-up visual review rejected that endpoint's ring hook. Reduced ring DIP31.3→15.2 deg using exact distal triangle/SAT guard on MIDI75 plus thumb/root coordination. New static endpoint passes all 7 independent gates, holds A4 .8496746 and hovers E5 .04994 mm. Actual L2 renderer parity .00070246 mm. Naturalness comparison timeout, not accepted.
- New failure localization: shallow ring face enters D#5 while NO ring vertex is inside its footprint; clipped-face gap -6.29248 mm. Triangle guard fixes endpoint, but naive shallow quintic path depresses D#5 .846997/.948516 at u=.75/.875. No promotion.
- Exact source-boundary audit proves literal >=.8 inside / <.5 outside source gates requires >=.3 normalized depth jump at onset/release. Corrected bridge probe now audits exact boundary neighborhoods AND off-duty travel. Physical attack/release policy remains unresolved; no source retiming or pedal invention.
- Existing tests: physical key plan11/11, hand constraints8/8, triangle contact8/8. Consolidation check: `cd rig_realism && OPENBLAS_NUM_THREADS=1 ../mv_tools/.venv/bin/python -m lab.piano_preparation_summary`.
- Report: reports/research-af3e49db0c75553c455f4800ab46a44d-6.md. Next: sampled/continuous triangle-constrained trajectory around D#5 with thumb hold, not more endpoint blending. Defaults/model/movie unchanged this iteration.


## Iteration 7 — 2026-10-15, curved preparation rejected; new ring-fold and source-join witnesses

Canonical report: `../reports/research-af3e49db0c75553c455f4800ab46a44d-7.md` (workspace relative `reports/...`). Current scene/model/default movie left unchanged by this iteration.

- Added opt-in `piano_preparation_curve.py`, independent `piano_preparation_curve_audit.py`, matched render helpers and fold-localization tools. Trial `artifacts/realism/phase_curve_20261015_v2/` has saved source/endpoints/solver/controls, digest binding and `DEPENDENCIES.json` post-trial snapshot.
- V2 complete 65-site full-L2-skin audit over source 10.098664–10.223664 s: all 65 assigned thumb holds supported in final achieved scene, no wrong half-travel keys, no keyboard triangle intersections or measured vertex penetration, sampled bounds and arm lengths good. **29/65 self-clear failures**, phases .296875–.734375, peak full-quad pair count 154. Midpoint ring MCP 1.795947°, PIP 50.098298°.
- Independent actual Blender check: parity worst 0.00090943 mm across three poses; isolated **right-hand actual evaluated Blender triangles have 74 crossings at midpoint**. One nonadjacent witness is 0.36090774 mm long. CPU region localization is ring `finger4-1`/`finger4-2`. The earlier whole-scene count 231 includes the other hand; do not attribute that to this repair.
- V2 analytic speed 12.026956 rad/s (fails 12), jerk 161365.50943 rad/s³ (14.4123× direct), microscopic analytic bound excess 1.331e-7 rad (fails auditor's 1e-7 threshold although all 65 sampled bounds pass). Optimizer hit evaluation limit, not converged. No promotion.
- Static sensitivity `v2/FOLD_SURVEY_FIXED/RESULT.json`: lowering midpoint ring PIP to 40° or 30° at unchanged MCP/other pose removes measured self crossings with no key intersections; achieved A4 .848371565 unchanged. This is a useful single-pose direction, not a global anatomical cap or continuous path proof. First survey failed on wrong JSON field name; corrected serial survey completed nine cases.
- **Source join lower bounds:** entry to unchanged frame14 needs mean 13.67217 rad/s, exit to unchanged frame19 16.63268 rad/s in 1/24 s each. Dominant mismatch is idle middle PIP (q index10). Endpoints differ from original frames15/18 by 38.4983°/39.1297° max joint and 7.52524/13.81456 mm wrist. Wider source-context refit required; ring-only detour cannot fix this.
- Actual matched Blender movie/sheet under `v2/REVIEW/MATCHED.mp4`, `.png`, displayed in Stage. Real time and 4× slow diagnostic dwell explicitly labelled. Video vision timed out; still vision found no convincing naturalness win, borderline scooped/hooky detour and stiff idle middle. `VISUAL_REVIEW.md` records scope. Tests: pre-existing `test_triangle_contact.py` 8/8 OK, not proof of performance quality.
- V3 trial adds provisional 40° PIP preparation ceiling plus analytic speed residual: stopped at55 evaluations, not converged, speed11.950313, bound excess6.3325e-5 rad, jerk245083.79382. Nine-site diagnostic under `phase_curve_20261015_v3/AUDIT/`; consult canonical report supplement for completed outcome. Do not promote based on speed or PIP cap.
- Next: wider source-anchored native joint solve that includes idle middle and C5/A4 then A4/E5 transitions, explicit rendered self-contact, source join/velocity checks, independent dense skin audit plus interhand checks and multi-angle visual motion review. No song retiming, note deletion, asset shrink or hidden rule relaxation.


### Iteration 7 completed v3 diagnostic supplement

`phase_curve_20261015_v3/AUDIT/RESULT.json` completed 9/9 sampled geometric/contact/arm/bounds checks, including self-clearance. Analytic speed11.950313 passes12, analytic bound excess6.3325e-5 rad still fails. No v3 dense audit/render/visual acceptance. High jerk245083.79382 and identical impossible unchanged-adjacent-source joins remain. Candidate only. Measured summary: workspace `reports/research-af3e49db0c75553c455f4800ab46a44d-7-summary.json`; canonical report includes completed supplement and reproduction commands. Do not treat nine samples as continuous clearance or naturalness proof.


## Iteration 8 — cooperative preparation, completed independent checks

Distinct new direction: two native C2 modes sharing ring preparation with wrist translation + thumb, same endpoints/125ms clock/anatomy/duties. Projected candidate `rig_realism/artifacts/realism/cooperative_preparation_20261015_iter8_projected/`. Peak joint speed11.950313→5.933386rad/s, acceleration827.332624→161.370767rad/s², jerk245083.793824→15468.434933rad/s³ (−93.69%). Exact-bound-safe polynomial by removing only q2/q12 interior bump modes, not clipping/relaxation; analytic bounds0excess. Added wrist excursion peak1.29594mm. **17/17** independent samples pass all7 static gates incl A4hold (min.828624), mixed-quad self0, keyboardtri0, arm/bounds. Partial unassignedB4 max.174741, NOT zero accidental motion. **3/3 actual Blender** right-hand exports at u=.25/.5/.75: self0/keytri0, max vertex residual penetration.000120213mm, wholeCPU/Blender paritymax.000909429mm. Source-bound actual checker reproduces; existing native_joint_path7/7 + hand_constraints8/8.

Important regression: wrist/root integrated squared jerk26.983888→1401.705114m²/s⁵ (51.95×), joint equivalent693623719.351→8760824.834rad²/s⁵. Do NOT aggregate unlike units or call this total smoothness. Root-jerk guard needed. Actual matched Blender video3s384f128fps1440x600 labelled125ms repeats and4xslow, no endpoint freezes, decode0; presented. Sampled sidecar sees modest intermediate silhouette/coordination improvement, not convincing grace; parked idle digits persist. Root rotation identical interpolation (corrected review overinterpretation).

New context lower-bound: middle PIP q10, not ring, limits joins. Immediate frames14/19 need13.672/16.633rad/s mean. Even rest-to-rest C2 quintic anchors13/20 require12.246/15.758rad/s; first necessary passing anchors12/21 require8.755/10.592rad/s over.125seach (wider context9.973664–10.348664). Necessary only, no safe/contact/source-join proof. Next coupled wider window includes idle middle, holds and source transitions, simultaneous root+joint dynamic guards, dense/interhand+actual visual admission.

Oldv3 **65/65** completed: all6 non-bound gates pass incl self/key, but4bound failures u=.6875/.703125/.71875/.734375; analytic excess6.3325e-5rad. Oldthree actual selected right sites self0 (otherhand notadmitted). No rig/model/default/minute/site changes, no promotion/naturalness acceptance. All jobs finished or explicitly stopped; serial abandoned optimization and multiprocessing failure retained as failed attempts, not results. Canonical detailed report `reports/research-af3e49db0c75553c455f4800ab46a44d-8.md`, measured31-source hash summary beside it.


### 2026-10-15 loop iteration 9 — skin-layer ablation and protected joint corrective

Real new layer tested: Blender preserve-volume skinning fails to clear inherited middle folds (actual triangle131->121 at f14,65->59 at f16). MCP/PIP survey14cases: MCP changes alone don't change fold counts; PIP30 clears f16 but still wrongD# .758/shallowA4 .399. Compact C2 bend-collar smoothing on middle/ring protects all five digits' distal L2 stencils exactly (65/69 active base verts). At24iterations actual Blender f16/17/18 both-diagonal crosses128/382/409->0/0/0, actual topology/bijective parity max.000094mm; CPU17 interpolated sites self0, distal exact. Inherited keyboard intersections identical before/after f17=496pairs,1.0373mm;f18=274,1.3114mm.

**Reject anatomical promotion:** visual reviews mild improvement but parked/claw pose; quantified middle slab area ratios.685/.579/.584, exact-plane hull ratios.558/.458/.461 (shape proxies not tissuevolume). Inflation1.15/1.30/1.45 kept self0 but failed restore middle profile. Smoothing alone insufficient, need area/shape-constrained corrective or joint remesh/weights before pose-layer coupling. Rig/model/default/score/minute/site unchanged.

**Audit trap fixed:** factory reset removed render monkey-patch; early MATCHED.png both originals and empty ACTUAL_CHECK.json used all([]) incorrectly. Explicitly invalid. Lab-only in-memory render-call instrumentation + nonempty/requested-frame checker fixed; valid exports only ...RENDER_*_hookfixed2, ACTUAL_CHECK_faces.json. Existing skin8/8,mesh_self9/9. Canonical detailed report ../reports/research-af3e49db0c75553c455f4800ab46a44d-9.md; hashes in sibling summary. No naturalness acceptance/complete-motion proof.


### 2026-10-15 iteration 9 follow-up — little/thumb paths, boundary falsification

New immutable report: `reports/research-af3e49db0c75553c455f4800ab46a44d-9-followup.md` (workspace-relative); 74 explicit source hashes and measured results in sibling `-followup-summary.json`. Earlier iteration9 report/manifest unchanged; production bind SHA256 remains852695737fa6b66304cfde771918505eedad66fce3417484d7cc18a0dc994b25. No default/controller/model/minute/site promotion.

- Frozen-other-DOF little-only arch is feasible locally: independent17/17 and65/65,10static gates. Dense A4 .8285262538..8499982217, max otherkey .1780111600; actualBlender0/8/16 self0/key0, maxparity .0000905642mm. Appearance mixed (softer drape vs tucked hook), NOT naturalness accepted.
- Thumb distal extension not required at hardest endpoint: thumb-only nonextended native[-3.73657,-9.88623,0,0]deg preserves wrist/otherdigits and A4 .8496037221; all10independent gates, actualBlender1site self0/key0 parity .0000811655mm. Static base looks hinge-like, no anatomy approval.
- Thumb redistribution quintic path: independent17/17 AND completed dense65/65 all10static gates. Dense A4 .8436314317..8573549688; max nonrequiredkey .2148767540. ActualBlender3sites self0/key0, parity .0000905642mm. Exact nativepolynomial error3.78e-15rad, peak6.025630rad/s,acc159.417906,jerk11844.527673, boundexcess0. Thumb alone speed5.229727. Rootdynamics/acceleration comfort/interhand/continuousclearance NOT certified.
- Rendered/showed fixed-world matched actualBlender comparisons;1280x620,64fps384f6s,silent.125ms real source, labelled4xslow/repeats/editorial freezes. Moving thumb review rejects finished naturalness: slight distal softness traded for basal kink; wholehand remains posed. No favorable-view cherry-picking.
- Naive surrounding joins explicitly rejected:8/24 pass all6gates,16fail. At10.065768 A4 .4310994415/C5 .6517044856; at10.263135 A4 .0980356713/E5 .9010039557. Real wrongkey/self/keytriangle failures. Separately exact alltimes active>=.8/inactive<.5 requires>=.3instantdepth jump at literal onset/release; continuous predicate incompatible, NOT human/anatomical impossibility. No hidden timing/depth relaxation.
- CENTER_MEMBERSHIP_V2 corrects section diagnosis: same origin/plane enclosed by unfiltered loops at0/8/16; materialfraction1/.816-.821/.660-.663 fails unchanged>.95selector. Openwrist80boundaryedges means solidmembership indeterminate despite oddrays. Old ray-inside wording withdrawn; no cap or volume/anatomy approval.
- Existing tests.test_skin8/8OK (ResourceWarnings retained). Independently reviewed report; corrected 125ms scope to except surroundingjoin audit and added exact dense65 artifact/status. Pinned historical little source hash7435341a...f0f72; later exporter hardening checked via twoendpoint rerun, old sources not relabelled.

Next specific work: distributed CMC/MCP/IP contact-manifold posture informed by actual human reference; fixed oblique thumb-base/fullhand views, longer C5->A4->E5 phrase and explicit root-dynamics/interhand guards. Resolve note-event vs physical-keytravel policy explicitly; cannot optimize away incompatible exact predicates. Retain all visual/anatomy rejections and failedjoins. No loop-complete claim.

- **2026-10-15, endpoint-speed obstruction, not merely smoothing:** Added opt-in finite-planner `MatrixResult.reachability` diagnostics without changing source, physical gates, speeds or motion admission. `tests.test_hand_potential` existing entry point: 20 tests, OK. Frozen Burgmüller R five-note replay reproduces all original unary and admitted edge costs; source/model hashes checked except intentional planner change, native geometry static mask reused (not rerun). Six boundaries have no speed-possible fixed-pose pair under ANY differentiable interpolant. First 2→3: 21.316 ms, best necessary speed ratio 2.015784 (thumb flex 0.515622 rad, 24.1894 rad/s vs 12). Global connected minimax lower bound 2.235808; this is not permission to raise limits. Next needed: earlier backward-conditioned preparation/idle-posture carry with original contact and geometry gates, then evaluate through-motion if speed connectivity exists. Report/API: `rig_realism/lab/HAND_SPEED_REACHABILITY_{RESULTS_20261015,API}.md`; data: `rig_realism/artifacts/realism/piano_speed_reachability_20261015/RESULT.json`. No full-performance or naturalness acceptance.


## 2026-10-15 — Anchor continuity: interpolant-independent acceleration and recovery

Added opt-in `blockout/rig/hand_continuity.py`, frozen graph audit
`lab/piano_anchor_continuity_audit.py`, and independent scalar witness
`lab/piano_anchor_velocity_witness.py`. No production/default planner change.

NEW finding on the five-note expanded contact-preparation graph: the sole speed-
possible 4->5 pair (80->16) has exactly one speed-possible predecessor (layer 3
state 81), and their secant change requires >=233.85974945 rad/s² against 200.
Nonzero anchor velocity cannot repair these frozen neighbors. Its arrival state
also has no speed-possible successor at layer 6; the best held-compatible next
pair needs speed ratio 1.193044087. Accounting for the speed cap yields disjoint
shared scalar velocity intervals [-7.7368,7.7368] and [10.0176398873,12] rad/s.

29 focused unittest cases passed (9 new + 20 existing); frozen-input replay and
standalone independent witness completed with exit 0. Saved static costs and
originally admitted edges reproduced; source, old candidates, model and original
input hashes unchanged. No new transition-geometry certificate or performance
acceptance. Global necessary-condition path remains absent at layer 3.

Results: `rig_realism/lab/HAND_ANCHOR_CONTINUITY_RESULTS_20261015.md` (from workspace)
or `lab/HAND_ANCHOR_CONTINUITY_RESULTS_20261015.md` (from rig_realism).
API: `lab/HAND_ANCHOR_CONTINUITY_API.md`.
Artifacts: `artifacts/realism/piano_anchor_continuity_20261015/`.
Next: generate approach/contact/recovery neighborhoods together, require velocity
support and original held ownership, then rerun native geometry before admission.


## 2026-10-15 — position-limit velocity viability (new necessary classifier)

Added opt-in anatomical-joint position-envelope rejection to hand continuity;
native flag `--position-bounded-joints` implies speed-capped shared velocities
and excludes the wrist candidate-search box. No motion weights/limits/source,
clock, candidates, held ownership, production gates or default behavior changed.
Frozen replay reproduced saved unary and originally admitted edge costs. Existing
`tests.test_hand_continuity`: 9/9 OK (default regression only). Separate bisection
of integrated velocity/braking envelopes reproduced all new counts: original
555→540 (15 additional rejects), expanded 2831→2597 (234 additional rejects).
Centre 14 expanded states 92→78→34 at upper joint bound require shared velocity
[-8,-3.8615478068] rad/s but position viability requires zero; forced incoming
limit excess >=0.03727887866 rad. First graph disconnection remains layer 3;
no accepted performance, continuous geometry or naturalness certificate.
Report: `rig_realism/lab/HAND_POSITION_BOUNDED_CONTINUITY_RESULTS_20261015.md`.
API: `rig_realism/lab/HAND_POSITION_BOUNDED_CONTINUITY_API.md`.
Artifacts: `rig_realism/artifacts/realism/piano_position_bounded_continuity_20261015/`.
Next: endpoint-pair velocity set propagation plus two-sided approach/contact/
recovery candidate generation at layer 3; local filters alone cannot fix motion.

Local research checkpoint receipt: `rig_realism/artifacts/realism/piano_position_bounded_continuity_20261015/CHECKPOINT.json`, sha256 `a1867898b917eadd0636e7548db8e71e37e70133aca09fb837f9220fdb47a2ed`; 17/17 recorded assertions satisfied. Explicit immutable manifest prepared: `.angelX/settlement-exhibits/research-8a2a18da4e033b73b41ee5fe5d914f8b-5.json`. This is a local measurement checkpoint, not the host canonical loop acceptance or a deposit claim.

## 2026-10-15 — rigid-wrist preparation proposals (iteration 6)

Added opt-in `blockout/rig/hand_approach.py`: translate original contact shapes
vertically at no-hold layers only; retain every joint and wrist x/y exactly.
216/216 proposals passed existing native endpoint geometry. Independent audit
confirmed all rigid coordinates, protected inclusive note-offs, requested hover
floors, and existing candidate/cost/mask equality. First attack: 0→154 endpoint-
speed-compatible pairs, best speed utilization 1.2698184698→0.3913509604. Connected
speed disconnection 3→6; position/shared-velocity necessary-condition disconnection
3→5. Unchanged production stop-to-stop planner still fails at 3; best first-attack
quintic needs 56.6644 ms vs 21.316 ms available. Global speed scale lower bound
still 1.9919535601. No accepted motion or grace certificate.
20 existing matrix tests OK; native replay process 980 and independent proposal/
pair audit 981 exited 0. Model reviewer timed out; no approval claimed.
Report: `rig_realism/lab/HAND_RIGID_APPROACH_RESULTS_20261015.md`.
API: `rig_realism/lab/HAND_RIGID_APPROACH_API.md`.
Artifacts: `rig_realism/artifacts/realism/piano_rigid_approach_20261015/`.
Local checkpoint: `rig_realism/artifacts/realism/piano_rigid_approach_20261015/CHECKPOINT.json`, sha256 `5f3ab8aaff1477ea6bd968d2c1097e6d0b7ca621aa74058826aaa47c49b212b9`,
18/18 recorded local assertions satisfied. This is not canonical loop acceptance.
Next: contact-preserving two-sided candidate generation and coupled velocity
trajectory synthesis; do not relax physical/source/ownership gates.
Immutable manifest prepared: `.angelX/settlement-exhibits/research-8a2a18da4e033b73b41ee5fe5d914f8b-6.json`; host deposit not invoked.


## 2026-10-15 — iteration 7: two-sided paired contact preparation
Implemented opt-in `rig_realism/blockout/rig/hand_pair_preparation.py`: old-contact
and wrist exact locks, next-digit contact solve, pre-attack hover and post-handoff
old-digit lift with new contact locked. Selected sources 15→16; no source times,
notes, ownership, physical limits, old candidates/costs or hard gates altered.
27 requests, 7 contact-target successes, 55 extra native solves, 43 new poses,
38 endpoint-admitted. New second-attack arrivals have **zero** speed-compatible
predecessors. Best new/new requires 18.54984422 rad/s, ratio 1.5458203514 and
32.950707 ms vs 21.316 ms. Even any-old→new requires ratio 1.1818373808.
Therefore this 2/6 mm shared-shape family does not resolve the layer-5 necessary
continuity disconnection. Existing production planner still fails layer 3.
20 existing hand-potential tests passed. Process 982 failed only at summary
serialization after saving numeric artifacts; corrected fresh replay 983 exit 0,
independent bisection/connected pair-state audit 984 exit 0. All old costs exact,
43 lock/floor/static checks reproduced; all local continuity rejection counts
and first dead layer independently reproduced. Connected support counts after
centres 1..4: 1781,152,118,0. No accepted motion/skin/grace certificate.
Report: `rig_realism/lab/HAND_PAIR_PREPARATION_RESULTS_20261015.md`.
API: `rig_realism/lab/HAND_PAIR_PREPARATION_API.md`.
Artifacts: `rig_realism/artifacts/realism/piano_pair_preparation_20261015_v2/`.
Checkpoint: `CHECKPOINT.json`, 18/18 local assertions, sha256
`562d3ca2650da2b85512da2d1919dd24233324a0c8bab8e39dc72c19d649aba5`.
Not canonical loop acceptance; no bound acceptance command, host deposit not run.
Next: optimize hover/contact joint excursion under held-contact locks; do not
repeat more copies of this exhausted family. Through-velocity synthesis and
continuous geometry remain necessary. Optional reviewer timed out, no approval.
Prepared immutable manifest:
`.angelX/settlement-exhibits/research-8a2a18da4e033b73b41ee5fe5d914f8b-7.json`.


## 2026-10-15 — iteration 8: joint-minimax preparation and anatomical limit trap
Added opt-in `blockout/rig/hand_minimax_preparation.py`: jointly optimize the next
digit's hover/contact excursion with wrist, held digit and all others bit-exact.
Frozen paired-v2 parent restored exactly (not fresh donor IK); six seed families,
18 additions, 9 native-endpoint admissions. All six optimizers converged. Existing
20 hand-potential tests OK. Process 985 measured the unchanged native graph; 986
independently reproduced endpoint checks, old candidate/role/cost equality, every
boundary/centre necessary rejection count and the new obstruction without IK.

Second-attack speed-compatible pairs: all-family 1→2, new/new 0→1; best all-family
speed utilization 0.9615923131→0.5118751049, speed-only duration 10.91113 ms versus
21.316 ms available. This corrects any shorthand implying the old ALL-family
pair count was zero; the paired family's own new/new count was zero.

But two shared-velocity-compatible triples at centre 4 are both position-rejected.
Best `[103,102,127]` puts coordinate 11 at lower bound -0.18456950172667838 rad;
requires velocity >=4.010901258924835 rad/s where position viability requires 0.
Independent backward integration forces >=0.04021832227211206 rad below bound.
Thus speed-minimax alone discovers a joint-limit trap, not graceful through-motion.
Necessary disconnection stays layer 5; production quintic stays layer 3.
No accepted motion/full-skin/interhand/arm/naturalness certificate or output clip.

Report: `rig_realism/lab/HAND_MINIMAX_PREPARATION_RESULTS_20261015.md`.
API: `rig_realism/lab/HAND_MINIMAX_PREPARATION_API.md`.
Artifacts: `rig_realism/artifacts/realism/piano_minimax_preparation_20261015/`.
Local checkpoint: `CHECKPOINT.json`, sha256
`3542d18a98ba9185938507d2c48782c2ac294f87867eb394fe1b9e62177b69a8`.
This is a local measurement receipt, not the host canonical checkpoint/acceptance.
Next: position/velocity-aware proposal optimization including both neighbors;
coordinate 11 needs 0.0402183 rad incoming room at the measured required velocity,
and successor acceleration also remains unsupported. Do not merely reweight or
copy the bound-saturated pose. Prepared immutable manifest:
`.angelX/settlement-exhibits/research-8a2a18da4e033b73b41ee5fe5d914f8b-8.json`.
Host deposit not invoked; no canonical loop acceptance command is bound.


## 2026-10-15 — iteration 9: shared-velocity cubic rejection grades

Opt-in four-anchor single-digit C1 proposals: early hover, late hover, attack,
held recovery at unchanged layers 3/4/5/6; reuse zero-velocity recovery at 7.
Separate poses and shared interior velocities; Bernstein position/speed/
acceleration control bounds, nonlinear anchor pad targets. No production import,
retiming, note/ownership/limit/gate/model change. Epigraph deliberately not capped
at 1: numerical `feasible` is NOT physical admission or a perfect/grace grade.

Six converged SLSQP proposals (11–33 iterations), 30 added poses, 11 native
endpoint-admitted (layers 3/4/5/6/7: 4/3/2/1/1). Independent power-basis audit
confirms **0/6 saved cubics** meet actual joint dynamics; not merely conservative
speed-hull rejection. Actual speed ratios .6536601841,1.0757971863,.9860962785,
1.7126248542,1.1898697858,1.9014277209. Acceleration ratios 1.2983292581,
3.0121931908,1.8014008621,8.0235487436,2.4972613247,10.1493081732.
Trial2 hull speed1.161423 but actual .986096: keep conservative suspicion separate
from actual overspeed. Best saved speed7.843922rad/s still acceleration259.665852
rad/s² > unchanged200. Trial0 internal acceleration jump405.035788rad/s²;
C1 is not bounded-jerk grace. No global infeasibility/optimality claim.

**New nonlinear-contact counterexample:** trial3 attack/recovery endpoints pass
native geometry; their cubic has 27/31 interior geometry failures, 16/31 held
contact failures. At t1.70422325, source16 pad1.5726453865mm below already-tolerated
lowest hold surface. Endpoint contact + ownership is not continuous contact.
365 native failing evaluations/594 (shared anchor duplicates; not a statistical
error rate or distinct-time count). No all-time/full-skin geometry certificate.

Independent audit reproduces old coordinates/roles/unary/edge cost prefixes,
locks, hover floors, all continuity boundary/centre counts. Centre4 has36 speed,
4 average-acceleration/shared-velocity,0 position-supported triples. Connected
necessary first-dead remains5; production quintic first-dead3. No path improvement.
20 existing `test_hand_potential` tests OK; not new optimizer validation. Runner988
and audit989 exited0; artifacts provide measured rejection evidence, not acceptance.
Failed initial job987: old loader required absent native_solves summary; corrected
dedicated frozen loader before optimization. Skeptic subagent timeout, no approval.

Report: `rig_realism/lab/HAND_VELOCITY_PREPARATION_RESULTS_20261015.md`.
API: `rig_realism/lab/HAND_VELOCITY_PREPARATION_API.md`.
Artifacts: `rig_realism/artifacts/realism/piano_velocity_preparation_20261015/`.
Local inventory receipt `CHECKPOINT.json`, sha256 `b6f0e79117b12b708d0bd362c599cf8f95351c9cb23819ad02767dd32078d688`.
This is not the host canonical checkpoint/acceptance. No loop acceptance command
bound. Next: coordinated contact-preserving C2 proposal across both neighbors,
interior held constraints, separate wrist/joint dynamics; do not repeat this
six-seed C1 family unchanged. No graceful/error-free playing or learned grade claim.
Prepared immutable explicit-source manifest:
`.angelX/settlement-exhibits/research-8a2a18da4e033b73b41ee5fe5d914f8b-9.json`.
Host deposit not invoked; requires host checkpoint and site-ledger receipt sync.

## 2026-10-15 — iteration 10: C2 contact coordination exposes idle-pad transport

New opt-in `blockout/rig/hand_c2_preparation.py`: shared q/v/a quintic Bernstein
controls, coordinated wrist+old/new fingers, physical scalar AND Euclidean wrist
derivative hulls; nine finite contact collocations/segment with .1 mm inset and
closed held-contact handoff limit. No production import, graph changes, source
retiming, ownership reassignment, old candidates/cost changes, or gate relaxation.
Four bounded proposals: single/coordinated scopes before/after strengthened
contact constraints. Final coordinated v3 stopped at 180 iterations (not solver
success), residual -2.70056e-8. Independent power-basis endpoint-system audit of
saved iterate measures speed .5083072320, acceleration .5350297314, wrist vector
speed .2067503221 and acceleration .5350297316 under unchanged limits. q/v/a
join residual <=1.14e-13; jerk jumps 8526.72/30119.89 rad/s^3, no declared jerk cap.

New concrete result: **0 held-contact failures / 3075 finite sites**, minimum
z margin +.091692 mm. But instrument collision at **3075/3075 sites**. Unowned
notes now separately traced: idle digit3→pitch72, digit4→pitch74, both at all
1025 recovery samples. Direct anchor kinematics proves exact locked-angle idle
pad displacement equals wrist translation to <=2.78e-17 m. At attack those pads
are 1.790546 and 1.985691 mm below their unowned half-depth surfaces. Joint-angle
locks do not preserve world-space idle clearance. This is not a contact/timing
or speed failure. Coordinated collision constraints must include idle digits.
Single-digit ablation still exceeds actual acceleration (v2 1.24253, v3 1.63111);
local nonconvergence does NOT prove global single-digit impossibility.

20 pre-existing hand-potential tests OK after first implementation; no invented
performance tests. Independent processes 1002/1003 exit0, matched original
hashes, reconstructed polynomials, vector extrema, native gates and locks.
Failed 990/991 loader schema, 998/999/1000 audit CLI/rename/path lookup attempts
are documented, not counted as physical rejection evidence. Original v2 sources
archived before revisions; explicit hash-matched snapshot replay retained.
Optional reviewer timed out; no external approval claimed.

Report: `rig_realism/lab/HAND_C2_PREPARATION_RESULTS_20261015.md`.
API: `rig_realism/lab/HAND_C2_PREPARATION_API.md`.
Final evidence: `rig_realism/artifacts/realism/piano_c2_preparation_20261015_coordinated_v3/`.
Local CHECKPOINT: 16/16 evidence assertions satisfied; SHA256
`76a47f5072e7a48975d9efc8744842b96f2e98d96e35bbab80edd8da0677ad3c`.
Not canonical loop acceptance; no bound acceptance command. No all-time contact
certificate, full skin/interhand/arm check, grace classifier, or accepted clip.
Next: free idle digits in a coordinated-clearance proposal with native envelope
collocation and both held duties. Do not repeat angle-locked idle transport.
Prepared immutable manifest:
`.angelX/settlement-exhibits/research-8a2a18da4e033b73b41ee5fe5d914f8b-10.json`.
Host deposit not invoked; host checkpoint and site-ledger receipt still required.


## 2026-10-15 — iteration 11: all-digit clearance succeeds locally, boundary grade rejects insertion

New opt-in `blockout/rig/hand_clearance_preparation.py`: all 23 native coordinates
free, same shared-q/v/a quintic path, unchanged source clock/ownership/limits and
native gates; finite native key/self-envelope, unintended-note, held-duty,
preparation/attack constraints plus stricter 1mm idle hover. Local-pose FK
Jacobians chain through affine polynomial maps. Production graph untouched.
Bounded static prefits then 180 SLSQP iterations, 180.33s, 120177 local geometry
evaluations. Iteration limit, no solver success; scaled epigraph residual
-2.79806e-6. No convergence or optimum claim. Saved physical hulls <.768015;
solver-coupled feasibility flag is NOT used as physical acceptance.

Independent endpoint-system/power-root replay: **0 geometry failures, 0 held
contact failures, no unintended key depression /3075 sites (3073 unique times)**,
versus prior patch geometry3075/3075 and unintended1536/3075. Minimum sampled
held z margin .0978345mm; idle top clearance1.329732mm; native environment margin
only .0121911mm (tolerance unchanged .5mm), self margin .150217mm. Actual joint
speed .7131626865, acceleration .7680137813; wrist vector .2441680020/.7680120022.
q/v/a reconstruction residual2.274e-13. Peak joint jerk43235.7961rad/s^3;
join jerk jumps43233.9058/43235.7959rad/s^3: NOT a grace pass. Some joints at bounds.
Inspection found old held index finger native key-bed collision too, not only
idle transport; freeing idle fingers alone was not shown sufficient.

**New boundary obstruction** (`lab/piano_clearance_boundary_grade.py`): no
candidate in either immediate frozen neighbor layer can connect even under
speed-only displacement necessity, independent of interpolant. Incoming0/152,
best3.6559088005x at h.021316s, coordinate13; outgoing0/126,best26.6706864589x at
h.002632s,coordinate10. With zero patch endpoint velocities, integrated
min(V,A*t) bound best20.5812092x/1215.9887443x. Rejects this finite insertion,
not all redesigned contexts. Non-compensating classification: local geometry
sampled-clear; dynamics numerical-clear; context REJECTED; grace UNVERIFIED.

Existing hand-potential tests20 OK. Independent processes1005/1006 exit0,
original hashes and polynomial extrema reproduced. Process1004 exit0 only means
proposal artifact written, not acceptance. Advisory subagent timed out; no
result counted. No all-time nonlinear geometry/full skin/arm/interhand/force/
audio/naturalness/performance acceptance. No command bound for canonical acceptance.
Next necessary action: expand clearance-aware preparation/recovery across both
neighboring event windows with consistent derivatives, then explicit jerk grade.
Do not insert the isolated clean patch or relax speed/timing/gates to hide rejection.

Report: `rig_realism/lab/HAND_CLEARANCE_PREPARATION_RESULTS_20261015.md`.
API: `rig_realism/lab/HAND_CLEARANCE_PREPARATION_API.md`.
Artifacts: `rig_realism/artifacts/realism/piano_clearance_preparation_20261015_all_digits/`.
Immutable source snapshot included. Local inventory CHECKPOINT:20/20 evidence
assertions, sha256 `90c223f4af8c35b2a628542c8d8b60a26984b5a36831b931efa7abeaf628106d`.
Not a host canonical checkpoint or acceptance. Prepared named explicit-source
manifest `.angelX/settlement-exhibits/research-8a2a18da4e033b73b41ee5fe5d914f8b-11.json`.
Host deposit NOT invoked; requires canonical checkpoint and site-ledger receipt sync.


## 2026-10-15 — iteration 12: smoothing exposes position/onset gaps; no candidate admitted

Opt-in arbitrary-knot `hand_context_preparation.py`, runner and independent
context audit added: all 23 coordinates free, source15/1,16/2,17/3, shared interior
q/v/a, zero outer derivatives, unchanged frozen clock/limits/native gates. Exact
events and nextafter sites, active-source coverage, separate departing contact,
attack target, jerk integral and boundary checks. API validates time shape/deltas,
explicit rest boundary, normalized jerk objective; atomically persists PARTIAL.
Production graph untouched.

New exact fixed-position minimum-jerk least-squares ablation: J6120.203705 ->
2511.626569 (**58.9617% lower**), normal residual4.878e-16, internal jerk jumps
<7e-10. Actual speed.679803/acc.877313, but collision164/780, hold loss33,
position margin-.000349211rad; REJECTED. Thus C3/low jerk is not safety or grace.
Geometry-only continuation alpha.000732421875: J decrease.0863381%, native clear
3084 dense sites, but independent q-extrema finds coordinate15 lower-bound
overshoot1.914014e-8rad. Evidence checkpoint initially failed on this mistaken
position-safety assumption; missing guard fixed without tolerance relaxation.
Fresh v3 position-aware line search returns alpha0 (old q/v/a bit-exact), upper
1/4096. No new nonzero safe smoothing at tested resolution. At preparation q15
is only9.98e-11rad above lower bound; minjerk direction v15=-.0473352rad/s
points outward. New pose slack, not merely derivative interpolation, is needed.

New onset proxy grade on original patch: source16 50% depth crossing10.000438ms
early,80%3.588542ms early,90%.069376ms late. Direct endpoint-Hermite+bisection
reproduces power-system/brent roots to<3e-14s (shared brackets). Attack permission
window is not onset accuracy. No hammer/audio calibration/extra-note claim.

Expanded context long run1007 stopped after>17min, printed iteration40 only, no
final candidate; explicit ABORTED/inconclusive. Bounded v2 run1014:12 iterations,
125.385s,11480 local FK checks, no convergence. Independent actual speed1.713958,
acc10.654434,wristacc13.040647,geometry1303/1820 failed incl event samples,
position-.000514337rad,attack/held failures. Outgoing0/101,best28.264386x speed,
2.632ms; initialization outside frozen domain UNVERIFIED. No impossibility claim.

Existing hand potential20 tests OK. Independent saved replay for each completed
experiment; exact historical input source snapshots preserved. Local evidence
checkpoint40/40 assertions (NOT host canonical/performance acceptance), at
`artifacts/realism/piano_iteration12_20261015/CHECKPOINT.json`. Full report:
`rig_realism/lab/HAND_CONTEXT_SMOOTHING_RESULTS_20261015.md`.
No all-time native geometry/full-skin/arms/interhand/force/audio/full-score/grace
acceptance. Next: create clearance and joint-bound slack by jointly moving q and
derivatives across wider event context, then calibrate onset against action model.
Prepared immutable explicit-source manifest research-8a2a18da4e033b73b41ee5fe5d914f8b-12;
host deposit NOT invoked and host canonical checkpoint/site-ledger sync required.


## Iteration 13 — continuous held-contact proxy + nanometre fragility (2026-10-15)

NEW: opt-in interval_contact.py certifies held native-pad contact for all three
segments of the saved all-digit clearance patch. Bernstein subdivision + interval
native FK/support/softmin; 30-dps mpmath, fixed binary64 rig constants interpreted
as exact reals. Three statuses certified/witnessed_violation/unresolved; budget
exhaustion never admits. No production hooks, modified limits, note clock, roles,
costs, saved motion or patch promotion. Pin optional mpmath 1.3.0 separately.

Measured final cells 695/631/1213 (348/316/607 certified leaves); each independent
257-site native replay has 0 contact failures. Rejected fixed-pose minimum-jerk
patch has definite lower-bed contact failure at 1.696970 s, independently scalar
reproduced; 33/257 sampled third-segment failures. Witness-containing cell width
is NOT failure duration. All six shallow budget probes remain unresolved.

Deeper subdivision resolved incoming thin cell: third-segment unresolved fraction
4.27246e-4 at depth14, 6.67572e-6 at depth20, 9.31323e-10 at depth30, 0 at depth40.
NEW fragility: source16/digit2/pitch71 incoming knot y-band rear margin only
+1.35068797e-10 m (0.135nm). +1nm wrist-y perturbation definitely fails both interval
and scalar native contact. A positive ideal proxy certificate is NOT robust grace.

Artifacts: rig_realism/artifacts/realism/piano_interval_contact_20261015_final/
RESULT.json, KNOT_SENSITIVITY.json, CHECKPOINT.json, REVIEW.md. Full report/API:
rig_realism/lab/HAND_INTERVAL_CONTACT_RESULTS_20261015.md and
HAND_INTERVAL_CONTACT_API.md. Historical v3/depth20/depth30 results untouched;
original source pair retained in v3/source_snapshot for hash validation.
20 pre-existing hand_potential tests passed (not new interval implementation
coverage). Final measured replay and sensitivity explicit; 103 local evidence
assertions satisfied, NOT host canonical checkpoint/performance acceptance.
Fixed native +1nm height comparison allowance and inferred key-depth scope now
explicit. No collision/full-skin/arms/interhand/forces/audio/onset/grace acceptance;
outer phrase connections still rejected. Next: jointly move q/derivatives to
create per-predicate hitpad/joint/clearance robustness, then interval collisions.
Immutable explicit-source manifest research-8a2a18da4e033b73b41ee5fe5d914f8b-13
prepared for optional local deposition; host deposit NOT invoked. Host canonical
checkpoint/site ledger sync remain required before any deposit.


## Iteration 14 — continuous mechanical-keybed grade + vertical robustness (2026-10-15)

NEW: opt-in blockout/rig/interval_keybed.py encloses native Chain.samples
(12 elliptical sections/digit, 5 heightfield probes each) and the weighted
mechanical-bed suffix of piano._key_env continuously over the exact-real frozen
binary64 Hermite curve. No pressing exemption; no upper-key fast-path bypass.
All-ones key depths simplify white mixing; enumerate black searchsorted branches.
Native probe offsets are +-0.64*width, not complete-disc/full-skin coverage.

Unchanged clearance patch: ALL 15 segment/digit grades certified, 3001 processed
cells / 1508 leaves. Independent native power-solve replay: 0 failed sites across
3855 segment/digit/time sites (12 section margins each). Rejected minimum-jerk
patch: 14 certificates plus a definite segment2/digit2 mechanical BED failure at
1.716312s, margin -1.287243mm; native replay reproduces. 164 sampled failures
reproduced, but that count was known: new result isolates bed cause + witness.

NEW ROBUSTNESS: all 15 grades remain certified with wrist-z interval [-0.5um,0]
over complete curves, max-depth24 / max-cells32767 per grade. 5905 processed cells /
2960 leaves; smallest certified robust margin 4.51901879e-11m. Local numerical
thin point at 1.6688609798426606s has +0.609480976um native nominal margin; exact
interval point evaluation and independent scalar native both FAIL after -1um z
translation (margin -0.390519024um). Ideal proxy's minimum nominal bed reserve is
bounded approx 0.500045..0.609481um; not a global numerical extremum claim.
This bed-only uncertainty does not certify contact/joints/derivatives; previous
y-band subnanometre fragility still applies. 2 shallow probes unresolved, 5 invalid
requests rejected. Current tolerance .0005 with weight400 and compliance .3mm
means .325mm overlap allowance, NOT .8mm or zero penetration. Limits unchanged.

Results: rig_realism/artifacts/realism/piano_interval_keybed_20261015_final/
RESULT.json, CHECKPOINT.json, source_snapshot/; sibling *_robustness/RESULT.json.
Historical v1 sources/results preserved. Review found multi-root policy reporting
bug; fixed per-patch tolerance metadata and reran final measurement. Final main
20 source/model/patch hashes and robustness7 hashes match and are archived.
20 pre-existing hand_potential regression tests OK; not new interval coverage.
101 local measured-evidence inventory assertions satisfied; NOT host canonical
checkpoint/performance acceptance. Full report/API: rig_realism/lab/
HAND_INTERVAL_KEYBED_RESULTS_20261015.md and HAND_INTERVAL_KEYBED_API.md.
No production motion, notes, assignments, limits, previous reports or patches
changed/promoted. Not full collision certification, force, sound, onset, grace
or error-free playing. Next: jointly move knots/derivatives for robust margins
under contact/joint guards; upper-key ownership branches and self-clearance.
Immutable named manifest research-8a2a18da4e033b73b41ee5fe5d914f8b-14 prepared;
host deposit NOT invoked; host canonical checkpoint/site ledger sync required.


## Iteration 15 — mandatory evidence review, coverage fix, provenance blocker (2026-10-15)

No costly optimization, benchmark, render, submission or deployment launched.
Reconciled iterations 10–14 against saved primary artifacts and extended explicit
historical provenance through anchor/speed/position, rigid/pair/minimax/velocity,
C2, clearance and interval grades. Literal target remains graceful, error-free,
connected score performance; no accepted motion and no bound host verifier.

NEW demonstrated bug: interval-contact trial midpoint selection silently omits a
short held duty elsewhere inside an unsplit segment. Direct runner fix now checks
EVERY positive-length overlapping selected/assigned duty and fails with ValueError
unless duty edges are segment boundaries, preflighting all segments before interval
work. Saved clearance and rejected-jerk duties both remain [[15],[15],[16]], so no
saved certificate is invalidated by this bug. New focused guard tests cover split,
missing/duplicate roles, no-duty, malformed interval and saved-input cases.

NEW explicit QA/production separation: pad 5um beyond gap-adjusted white x edge or
exactly at black x edge can be QA-owned but not production-owned. Existing API was
already scoped to rig-QA, not strict actuation. Bounded native power-basis replay
of saved clearance: zero strict ownership failures at 771 sites; minimum inferred
strict depths .818389482/.847668083/.813232074. This is NOT all-time actuation,
thumb orientation, force, hammer/audio, onset or performance certification.

Evidence reconciled: same unchanged local patch hash 60b0c6a6...c8dc03; interior
sampled geometry 3075->0 sites from C2 seed; 3 held-contact and 15 bed continuous
proxy certificates. Frozen joins still 0/152 incoming and 0/126 outgoing (best
necessary speed ratios 3.6559/26.6707). Jerk-only smoothing remains rejected; guarded
v2 overshoots position; position-guard v3 alpha0; eight-knot context remains failed.
Producer nonconvergence and later local polynomial dynamics pass are different
predicates, not conflicting acceptance. Subnanometre contact-y fragility and
submicrometre bed reserve remain; .325mm bed overlap allowance is NOT zero overlap.
1023 log is keybed v1; 1025 is corrected per-root-policy final; exits not acceptance.

NEW provenance blocker: broad inventory 85 explicit JSONs, 680 hash references:
660 live matching; 20 historical differences, 13 recoverable from snapshots;
7 references / 5 unique historical source versions not found in inspected archives
(anchor continuity RESULT+SUMMARY, speed-capped RESULT, pair PROTOCOL). No live
referenced paths missing, no unexpected promotion. This wider audit conclusion
is INCONCLUSIVE, not disproved history or a green reproduction claim. Recent
main audit's two newly stale runner references match unchanged archived old source.

Executed: existing unittest entry point + focused coverage module, 28 tests OK
(20 old + 8 new; not interval soundness). Bounded main audit: 133 local evidence
assertions satisfied; not host canonical checkpoint or performance acceptance.
Saved results/sources/logs/receipt: rig_realism/artifacts/realism/
piano_iteration15_20261015_audit/{RESULT.json,PROVENANCE.json,VERIFICATION.txt,
source_snapshot/,retained_logs/}. Comprehensive claim register, contradictions,
negative results and literal remaining delta: rig_realism/lab/
HAND_ITERATION15_EVIDENCE_REVIEW_20261015.md. Runner contract addendum:
HAND_INTERVAL_CONTACT_COVERAGE_GUARD.md. No prior results/reports/patches rewritten.
Next: retain historical provenance limits; extend strict actuation grade and
propose wider connected robust motion under unchanged clocks/bounds, not isolated
jerk-only smoothing. Host checkpoint/deposit not invoked. Optional immutable
research-8a2a18da4e033b73b41ee5fe5d914f8b-15 manifest prepared for local inspection;
host checkpoint success and site-ledger sync still prerequisite to host deposit.


## Iteration 16 — continuous production spatial ownership (2026-10-15)

- New opt-in `blockout/rig/interval_ownership.py` preserves strict production `contact.on_key` spatial boundaries: no QA allowance, excluded key rear edge, closed black x occlusion, adjacent MIDI keys only. No production controller/default change.
- Existing interval runner now accepts `--predicate production-ownership` (default remains QA), saves content-addressed source/input bytes, and checks them unchanged. Saved clearance and rejected jerk each certify all 3 held segments; scalar native replay 0/771 ownership failures per patch. All 6 nominal depth-zero/cell-one probes unresolved.
- Crucial grade distinction: rejected jerk is spatially over its correct keys throughout but retains its separate definite held-contact and mechanical-bed failures. Current replay reproduces 33 QA-contact failures on its last segment. Do NOT substitute ownership for depth/contact or average away failed grades.
- Separate diagnostic-only COPY with +20mm wrist-x gives 3 definite `x_right` witnesses at 1.617628, 1.666970, 1.716312s; actual production ownership fails 257/257 replay sites per segment and reproduces each witness. Original saved patches/clocks/roles/limits/tolerances unchanged. Witness-containing widths are NOT failure durations.
- Existing relevant regression entry point: `test_piano_contact test_interval_contact_duty_coverage`, 21 tests OK; pre-existing JSON ResourceWarnings retained. No new tests counted as proof.
- Canonical evidence: `rig_realism/artifacts/realism/piano_interval_ownership_20261015_iteration16/{RESULT,SUMMARY}.json` and `negative_control_replay/RESULT.json`. Summary matches patch/protocol identities and segment times with historical QA-contact/bed results, validates partitions and source snapshots, NOT performance acceptance.
- Report: `reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-16.md`; API: `rig_realism/lab/HAND_INTERVAL_OWNERSHIP_API.md`. Exact-real frozen binary64 proxy, not all native roundoff paths; no thumb orientation, force/action/audio, full skin, onset/release or full-score grace certificate.
- Next: longer connected-phrase design under separate ownership/contact/collision/dynamic gates and explicit physical timing policy. Frozen joins and tiny held-hitpad robustness remain blockers. No performance promotion, render, optimization, host acceptance or loop completion.


## Iteration 17 — continuous native finger self-separation + explicit overlap grade (2026-10-15)

NEW opt-in interval_self.py encloses native skin-tube pair clearance with interval
FK, all possible closest-axis candidates, native ellipse/section/fallback branches
and complete fail-closed Bernstein partitions. No production hooks or changed
clocks, roles, coordinates, limits, tolerances, optimizer, render or promotion.
Frozen binary64 exact-real proxy, NOT all native roundoff paths or full skin.

Final all-time saved-policy grades: 78 pairs x 3 segments = 234/234 certified for
EACH unchanged patch (clearance and rejected fixed-pose jerk smoother), 468 total.
Threshold stays -0.0005m; evaluated cells 7370/7256. Native independent power-basis
replay 1542 poses / 120276 pair checks, 0 saved-policy failures; 2340 small-box
cross-checks diagnostic only. Initial bounded run had 3 unresolved pair-44 cases;
depth32/cells16383 resolved them, final full replay uses corrected source snapshot.
Depth-zero probes 90 certified/144 unresolved and 89 certified/145 unresolved;
a safe wide box may legitimately certify, budget exhaustion never admits.

NEW distinction: saved threshold permits overlap, not zero penetration. Separate
zero-overlap diagnostics on unchanged segment2 have exact interval witnesses at
fraction .75 (~1.735654s), pair35 index-middle phalanx / middle-distal phalanx:
clearance native -0.322087438mm, smoother -0.219185956mm. Native replay agrees.
These are NOT saved-policy failures; proxy is not full-skin physical penetration.
Witness-cell widths are NOT failure duration. Sampled minima about -0.350mm.
Two diagnostic constant copies, index MCP-abduction -0.1rad, have native clearances
-2.821306mm / -2.986366mm and definite interval saved-policy failures. No copy saved
as a replacement patch or claimed feasible connected motion.

20 pre-existing hand_potential regressions OK (not interval soundness proof).
2014 local evidence assertions satisfied (NOT host checkpoint or performance
acceptance). Source/result/input hashes and archived source bytes checked.
Source-supplied adversarial review found nearest-rounded witness display issue;
fixed by outward conversion and final measured trials/audit rerun. Earlier
exploratory results/snapshots unchanged. New source exact-real scope explicit.

Report: reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-17.md; API:
rig_realism/lab/HAND_INTERVAL_SELF_API.md. Canonical local evidence directories:
rig_realism/artifacts/realism/piano_interval_self_20261015_iteration17_final/,
..._final_controls/, ..._evidence/ (includes audit, review and retained logs).
Rejected smoother passing self-separation does not override contact/bed failures.
No complete collision, upper-key, thumb-orientation, force/audio/onset/release,
full-score grace or robust-performance claim. Existing frozen joins/contact/bed
fragility and historical provenance gaps remain. Next: native upper-key environment
grade with moving-key policy, then connected robust phrase design under separate
unchanged hard gates. Optional explicit immutable iteration17 manifest prepared;
host checkpoint/deposit not invoked, site sync prerequisite remains.


## Iteration 18 — continuous upper-key residual with moving keys (2026-10-15)

New opt-in blockout/rig/interval_upper.py encloses native ordinary ellipse-section
upper-key residuals, including vectorized soft surface, inferred QA key depths,
strict 20mm skip and conditional own-key give. No production import or change.
Unchanged clearance patch: 20/20 finger/policy-piece grades certified, 2386
processed cells /1203 leaves; 5140 independent native digit-time sites, 0 failures.
Rejected jerk: 18 certified +2 definite failures, middle AND unpressed little
finger segment2, at exact midpoint 1.716312s: -0.257917129mm /-0.199269898mm.
211 native sampled failures reproduce (116 middle,95 little), not failure duration.
Ownership/self-separation pass cannot override this distinct upper-surface gate.

New policy coverage: next key eligible at 1.647628s, INSIDE segment0; split gives
4 pieces per patch, not3. Exact/nextafter native replay at6 sites passes. General
coincident closed-window third-singleton policy could otherwise be omitted; runner
now refuses unsupported singleton or two-key/same-digit event policies. Two
synthetic boundary controls reject. Four diagnostic-only constant copies fail
interval+native after removing permissions or lowering wrist3mm; originals intact.

Total38 certified/2 witnessed/0 unresolved; 4196 cells/2118 leaves. Shallow probe:
21certified/17unresolved/2definite fail. 156 surface-branch sites per patch; max
exact-real-vs-native discrepancy6.416e-19m. First failed exploratory run stopped on
2.236e-20m rail cancellation; preserved. Diagnostic2e-15m comparison is NOT a
classification tolerance, margins unchanged. Source scope is exact-real frozen
model, NOT universal binary64/physical collision. Small-box margin misses zero.

13 existing piano_contact regressions OK (ResourceWarnings retained), 2605 local
evidence assertions satisfied;25 source/input references archived+hash checked.
Local CHECKPOINT.json is evidence inventory, NOT host canonical acceptance.
Final directories: rig_realism/artifacts/realism/
piano_interval_upper_20261015_iteration18_final/ and ..._final_evidence/.
Report: reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-18.md; API:
rig_realism/lab/HAND_INTERVAL_UPPER_API.md. Prior experiments unchanged. Reviewer
seat timeout not counted as approval; logical/limited expression review saved.
No motion, note clocks/fingers, derivatives, limits or tolerances changed; no
trajectory promotion or expensive optimization. Bed/palm/arm/interhand/fullskin,
thumb actuation, force/action/audio/onset, robust connected phrase, graceful or
error-free performance NOT established. Next: jointly move knots+derivatives for
connected robust phrase under separate unchanged contact/ownership/upper/bed/self/
joint gates, including idle fingers, before style scoring. Immutable iteration18
manifest prepared; host deposit NOT invoked; host checkpoint/site sync required.


### Iteration18 follow-up — pose-aware smoothing candidate (2026-10-15)

New bounded diagnostic search jointly nudges near-limit joints inward, wrist
y-0.1mm/z+0.05mm, and mixes2% toward rejected jerk donor derivatives. Times,
roles, limits/tolerances unchanged. Chosen among3 sampled-clear/12refine choices.
Dimensionless jerk6120.203705->5977.304051,2.33488396% lower. Minimum sampled
held y/depth reserve74.475964um vs seed0.000135um; numerical active joint reserve
~0.796mrad vs zero; mixed-coordinate min is NOT Cartesian clearance radius.

ALL278 continuous nominal subgrades certified,0unresolved: contact3,strict
ownership3,bed15,self234,upper20,kinematics3.12850processed cells/6564leaves.
70675 mixed-unit subgrade replay sites0failures; separate independent power
replay1548poses0native failures. Norm/coordinate speed+acc limits hold. Native
max env.428183mm against unchanged.5mm; min self-.309449mm against allowed
-.5mm, NOT zero-overlap. Sampled bed margin20.0465um,upper71.8168um; NOT robust
uncertainty bounds. New outward kinematic grade includes derivative-duration
scaling and Euclidean wrist norms; two failures reproduced as negative controls.

20pre-existing hand_potential regressions OK;1048combined evidence assertions;
38source/input/resultfiles captured+hash checked. Old bed runner had hashes/no
archive; contemporaneous matching bytes now archived, not retroactive provenance.
Failed exploratory archive/layout audits remain distinct from final measurement.

CRITICAL: q endpoints changed by constant pose offset. Internal C2/zero endpoint
v/a do NOT repair external position seams. NO splice/promotion/global phrase
acceptance. Original endpoint joint saturation blocks uniform positive reserve
if endpoints fixed. Next expand connected phrase solve or anchored-interior
candidate, then repeat gates. Full skin/force/audio/grace/error-free NOT claimed.
Report reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-18-followup.md; new API
rig_realism/lab/HAND_INTERVAL_KINEMATIC_API.md. Measured artifacts prefix
rig_realism/artifacts/realism/piano_pose_slack_20261015_iteration18_ suffixes
refine,contact,ownership,bed,self,upper,audit_v1,kinematics_final,combined_final.
Fresh immutable followup manifest, prior18 report/manifest unchanged. Host
checkpoint/deposit not invoked; local inventory is not host acceptance.


### Iteration18 anchored continuation — seamless local smoother (2026-10-15)

New endpoint-anchored sampled-jet bump jointly changes interior q/v/a, exterior
q/v/a bit-identical.16choices,6improving sampled-clear; selected scale2/mix.05.
Native piecewise quintic (NOT global degree6 motion). Jerk6120.203705->5778.686786,
5.58015608%lower. ALL278 separate continuous nominal grades certified0unresolved:
contact3,ownership3,bed15,self234,upper20,kinematic3.12944cells/6611leaves.
70675mixed-unit subgrade replay0failures; independent1548poses0native failures.
20existing regressions OK,1044inventory assertions,38source/input/results archived
+hashed. Exact exterior q/v/a/clocks/roles invariants checked. Saved seed unchanged.

Held contact sampled reserve83.155570um; max native env.449989mm vs.5mm allowance;
self-.349574mm vs allowed-.5mm; sampled bed3.174607um/upper50.010950um. NOT robust
uncertainty boxes or zero penetration. Exterior joint saturation retained, so no
uniform joint reserve. Lower jerk does NOT mean perceptual grace; C2 NOT C3.
Endpoint seam issue from18-followup removed locally; no full phrase/physical
performance admission. Still no thumb actuation-orientation/unintended-depression
all-time gate, full skin/interhand/force/action/audio/fullscore/grace guarantee.

Artifacts prefix rig_realism/artifacts/realism/piano_anchored_bump_20261015_iteration18_
suffix final,contact,ownership,bed,self,upper,kinematics,audit_final,combined.
Report reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-18-anchored.md; API
rig_realism/lab/HAND_ANCHORED_BUMP_API.md. New18-anchored manifest immutable; old
18reports/manifests unchanged. Host checkpoint/deposit not invoked. Next add
remaining actuation/unintended-contact gates and uncertainty-aware phrase study.

### Iteration19 — all-digit continuous unintended-depression grade (2026-10-15)

NEW opt-in interval_depression.py matches NativeMatrix QA pad forbidden-key
half-depression predicate, including idle digits/all88keys. QA10um closed
footprint/allblack strict-x closed-y occlusion, NOT contact.on_key ownership.
Found pitch71/digit2 permission edge1.647628s INSIDE saved segment0; split EVERY
attack/release edge by outward deCasteljau, no rounded jet refit. Interior closed
permission sets conservative at edges; exact boundary permissions saved.

Seed20/20 + anchored smoother20/20 nominal grades certified,0unresolved;
842cells/441leaves. Initial depth18 seed middle/segment1 unresolved; depth32
resolved; both measurements retained. Depth0 probes4certified/36unresolved,
never budget-to-pass. 2constant pose permission-removal controls witness MIDI69
index forbidden depression; native emitter independently reproduces. Controls
NOT replacement motion or original-policy failures.

Independent endpoint-constrained power fit/Horner -> NativeMatrix.geometry_reasons:
3096poses/1362240digit-key sites,0forbidden failures. Event edges/nextafter sites
included.3451local assertions,31archived source/input refs hash checked;8existing
duty coverage regressions OK,3new Python files syntax compiled. No soundness or
host acceptance inferred from tests. Source-supplied bounded review found no
false-cert/witness issue; earlier reviewer timeout/path-only calls not approval.

Frozen-binary64 exact-real nominal pad proxy; not all native rounding or physical
zero-touch. Halfdepth equality safe under saved native rule; small unwanted
travel NOT excluded. No changes to motions/qva/clocks/roles/limits/tolerances,
production hooks,optimizer or earlier artifacts. No optimization launched.
Thumb orientation/actuation (no held thumb here), robust uncertainty/fullskin/
interhand/force/action/audio/connected fullscore/perceptual grace remain open.
Next: nonvacuous thumb-bearing phrase + orientation controls, then robustness.

Report reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-19.md; API
rig_realism/lab/HAND_INTERVAL_DEPRESSION_API.md. Evidence prefix
rig_realism/artifacts/realism/piano_interval_depression_20261015_iteration19_
final(first39/1),refined(final40/0),evidence(independent audit/review/logs/local
CHECKPOINT inventory). Immutable19manifest published3explicit UTF8 sources;
status reported only. Host canonical checkpoint/receipt sync/deposit NOT invoked.

## Iteration20 — continuous anatomical thumb-facing subgrade (local reported evidence)
Added opt-in interval_thumb.py and frozen-bank measurement/independent-emitter
runners. Nonvacuous right-hand Burgmuller thumb duties15/16/17/18/22. 192saved
active-thumb poses:136facing certificates/56definite facing violations;16violations
without source-contact rejection but ZERO pass all other geometry. Actual
_solved_key_depth under restored posture-gate mocks suppresses44otherwise-positive
depths;130facing-valid poses emit depth;18never emit depth. Not an accepted-path hole.
14unchanged adjacent quintic primitives selected by endpoint strata from1584eligible;
10moving/4static. Depth0:7certified/7unresolved. Depth18:10certified/4witnessed,
0unresolved;138processed cells/76leaves. Four failures independently reproduced;
all start invalid-facing, no interior-only miss demonstrated. Independent native
513sites/edge:7186poses,6605safe/581failing control sites.25archived input/source
references hash checked;1263local audit assertions,NOT soundness/host acceptance.
One preexisting planned-attitude regression OK;two mistyped selectors failed
lookup and ran no tests;existing JSON ResourceWarnings. Exact-real30dps frozen
proxy,NOT all native rounding:singleton/native gap up to2.220446049250313e-16,
not a bound. Normalization retained;witness partition fractions NOT duration.
No saved motion,score,clock,roles,tolerance,production default or optimizer change.
No new smoother promoted. Need jointly feasible thumb-bearing connected motion
then uncertainty/native-roundoff/moving-wrist/fullskin/interhand/action/audio/grace.
Report reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-20.md;API
rig_realism/lab/HAND_INTERVAL_THUMB_API.md; evidence prefix
rig_realism/artifacts/realism/piano_interval_thumb_20261015_iteration20_v1 + audit_v1.
Manifest20reported only;no host checkpoint/receipt-sync/deposit invoked.


### Iteration21 — jointly feasible nominal held-thumb motion (2026-10-15)

NEW inventory all192thumb-active bank poses:0native-valid,192environment,
118contact,106unintended-depression,12self,56facing failures(overlap).
Bounded restoration3unique facing-safe seeds,each max_nfev250/status0;
residual calls4183/4206/4344.2native-valid:layer6/state1,layer3/state2;
layer9/state0still environment.517725mm>.5mm;NOT rounded/pass.
No threshold,source,clock,roles,oldcandidate or productiondefault changes.

NEW opt-in interval_bundle.py conjuncts ALL97nominal hard obligations:
contact1,strictownership1,thumb1,upper5,bed5,depression5,self78,kinematic1.
Fixedroot/rest-to-rest/whole-held roles only;reject incomplete source set,
policy changes and movingwrist.97certified0unresolved;247cells/172leaves.
Source15/pitch69/thumb original3->4clock1.578944..1.6563119999999998;
restoredq0then nativecoord6-.001rad,17.189394um actualthumbpad movement.
NOT useful amplitude/phrase admission;restoredstart differs up to.165400rad
fromoldseed,no exterior splice. Peakjoint.0242348rad/s,.964532rad/s2;
unnormalizedjerk259.73211rad2/s5,minimumforown endpoints/zerojets only.
Held interval lowerreserve.147116um;near-bound unused joints;NOT robust.
Native independentpowerfit/Horner1025poses0failures;actual strict/posture
emitter minhelddepth.80055378;nativefacingmin.26341415,self-.0517919mm.
Native binary64roundoff NOT interval-certified;fullskin/interhand/force/audio/
perceptualgrace unproved.122source/input/results archived+hashchecked;
4925local assertions,not hostacceptance. Finalchain + explicit artifactcheck OK.
1existing plannedattitude unittest passed;earlier singularclasslookupfailed,
not a testpass;existing ResourceWarnings. Externalreview fileaccessblocked.
Jev used2real jev-1.13.0 advisorycalls after operatorasked;guided inventory
and independentreplay,not treated as correctness/probability evidence.

Report reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-21.md;
API rig_realism/lab/HAND_THUMB_BUNDLE_API.md. Evidence under
rig_realism/artifacts/realism/piano_thumb_feasibility_20261015_iteration21_final,
piano_thumb_bundle_20261015_iteration21_final and
piano_thumb_bundle_20261015_iteration21_audit_final. Preliminaryv1retained.
Manifest21reportedonly;no hostcheckpoint/receipt-sync/deposit invoked.
Next connected entry/hold/exit with meaningfultravel and uncertaintyreserve,
retainingallhardgates;not another favorable subgrade or tolerance relaxation.


## Iteration 22 — 2026-10-15 — C2 held-path smoothing, reported only

New `rig_realism/blockout/rig/interval_path.py` certifies complete fixed-wrist held-role piecewise quintics using exact shared position/velocity/acceleration knot inputs. Two-piece flowing gesture: 194/194 nominal-proxy obligations certified, 5752 interval cells, 2973 leaves. Source15/MIDI69/thumb, original outer 77.368ms clock, new internal smoothing knot, 89.24668 micrometres thumb travel. Same-knots forced-middle-stop comparator also certified194/194. Independent native/emitter power replay: 2050 poses each / 4100 total, zero failures; minimum emitted depth .801095999759. Squared joint jerk 51743.073266 vs827889.172256 =>16x stop/flow ratio. Native sampled hold reserve9.72745micrometres, but certified lower bound only5.4183nm; no uncertainty robustness claim. Larger356.973micrometre proposal remains unresolved192certified+2contactbudget, not passed or disproved. Too-fast middle jet witnessed interval kinematic violation; zero-depth/one-cell budget unresolved; four unsupported-input cases refused. Audit fixes: exact candidate reclassification prevents stale certificate; content-addressed snapshots prevent absolute-path overwrite.115 source/input references independently rehashed current+archive. Preliminary proposal source separately recovered to exact recordedSHA256 and archived. One existing kinematic regression passed. Two actual Jev advisory calls used, not measurements.

Report: `reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-22.md`
API/reproduction: `rig_realism/lab/HAND_C2_HELD_PATH_API.md`
Canonical local artifacts: `rig_realism/artifacts/realism/piano_thumb_path_20261015_iteration22_{final,audit}/`; larger unresolved proposal `_v1/`, exact historical source `_v1_provenance/`. No source clocks/roles, production defaults, limits or tolerances relaxed. Still no exterior entry/exit, note transition, full phrase, full skin/interhand/physical/audio/perceptual acceptance. Next: useful connected entry/hold/exit with stronger reserve. No bound loop acceptance; not complete.


## Iteration 23 — mean-value contact bounds, unchanged larger C² gesture

Added opt-in analytic interval path-derivative thumb contact enclosure (`blockout/rig/interval_contact_mean.py`), a default-preserving natural enclosure hook, and `certify_path(..., contact_method="mean_value")`. Outward FK and normalized-softmin derivative bound intersects midpoint mean-value and natural pad bounds; local derivative scaling, fail-closed disjoint intersections and existing midpoint witnesses preserved. No production default, source clock/role, limits, tolerance or candidate coordinates/jets changed.

Exact saved iteration22_v1 larger candidate is now **194/194 continuous nominal-proxy obligations certified**, zero unresolved (old saved result192certified+2contact unresolved). All192noncontact grade objects equal old result. Contact evaluated cells165+209 vs8191+8191 exhausted; complete1416certified terminal leaves; total2638cells vs18646historical. Thumb endpoint travel0.3569734277mm, ~3.99985x prior contracted certified0.0892466802mm; original77.368ms window. Weakest continuous contact reserve41.08nm, not uncertainty robustness. Classification ~98.33s single run, no paired runtime claim.

Independent power/native/strictly gated production-emitter replay4098poses, no failures; minimum emitted depth0.8005986723(required0.8), native reserve5.30858micrometres. Self proxy minimum-0.05179mm remains within existing-0.5mm tolerance, not positive physical separation.544enclosure consistency diagnostics,22native finite-difference derivative checks(max error3.07846e-12). Raised1mm contact witnessed violations; excessive middle jet witnessed kinematic violation; zero-depth one-cell budget unresolved. Existing pre-existing kinematic regression1testOK; no new stop comparison or full-phrase claim.

116current+archive source/input refs independently rehashed. Three supplemental snapshots cover two transitive lab helpers+API;115prior audit archives rehashed and exact historical proposal-generator snapshot confirmed. All earlier artifacts unchanged. One actual Jev advisory call, one supplied-equation review; repository subagent timed out and is not counted as completed review. Initial integrity command had wrong cwd; corrected explicit run succeeded. Report includes limitations.

Report: `reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-23.md`
API/reproduction: `rig_realism/lab/HAND_MEAN_CONTACT_API.md`
Artifacts: `rig_realism/artifacts/realism/piano_thumb_mean_20261015_iteration23_v1/` (RESULT, AUDIT, INTEGRITY, PROVENANCE_SUPPLEMENT, REPLAY, controls, snapshots).
Next: useful entry/hold/exit with explicit role-permission partitions/exterior jets, not more claimed full-performance passes. No bound overall acceptance; not complete.


## Iteration 24 — 2026-10-15: continuous thumb entry + actual operator video

New opt-in `blockout/rig/interval_entry.py` partitions approach/attack/held trajectories at exact native permissions and duty edges; conservative closed-cell policies + singleton boundary checks, exact shared knot C2, all existing nominal gates and original kinematics. Fixed wrist and globally distinct source/digit/pitch scope. Frozen timing/limits/tolerances unchanged. A first 81-proposal independent-IK family failed; coordinated thumb lift/braking then passed **1,146/1,146 continuous grades**, 5,286 evaluated cells. Canonical complete artifact `rig_realism/artifacts/realism/piano_thumb_entry_20261015_iteration24_v4/`. Independent native/power/emitter replay:4,104 poses,0 geometry/emitter failures. Prior held tail bit-identical. Controls early depression/fast jet violate; budget unresolved; omitted exact-edge next source rejected. Explicit integrity verifier printed ENTRY_EXPLICIT_VERIFIER_OK,122 current+archive hashes;14 supplemental snapshots.

IMPORTANT remaining onset gap: native lead permission allows .801382655 key depth before onset; half-travel diagnostic crosses18.5691ms early. Physical note/hammer timing NOT certified. Horizon ends1.656312,21.316ms before source15 duty end/source16 handoff. No full duty/phrase/exterior/full-skin/uncertainty/performance acceptance. Same -.5mm native self tolerance;-.05179mm replay minimum not positive physical separation.

User requested video; actual native poses + gated emitter rendered at19.388x slower,7s960x820 silent close-up with source clock/depth overlays: `rig_realism/artifacts/realism/piano_thumb_entry_video_20261015_iteration24_v2/thumb_entry_review_final.mp4`.120 distinct frame hashes;candidate hash matches v4. Video presented in Stage. Two actual Jev advisory calls; reviewer timeout not counted; supplied-design review confirms bounded scope only. Report:`reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-24.md`;API:`rig_realism/lab/HAND_ENTRY_PATH_API.md`.Next:add no-early-strike/action timing hard classifier,then source15→16 multi-digit handoff.No bound overall acceptance;not complete.


## Iteration 25 — 2026-10-15 — all-time threshold timing, no musical admission

New opt-in `blockout/rig/interval_key_threshold.py` uses native exposed-key
footprint (not QA expanded footprint), strict threshold sign, mean-value pad
intervals and outward restriction of complete fixed-wrist quintics. Complete
prefix below / bracket engaged / suffix above confines ALL crossings to each
2us bracket; at least one crossing, NOT unique-root/hammer claim. Source15,
MIDI69,thumb; iteration24v4 motion, score, roles, tolerances, limits unchanged.
20% crossing24.887215..24.889215ms early;50%18.568083..18.570083ms early;
80%2.605955..2.607955ms early.1232cells/625certifiedleaves/18closedparts,
0unresolved in3eventlocalizations. Independent native/power/actualstrictposture
emitter4243evaluations(not unique times),0threshold/emitterfailures;99primary+
11supplemental current+archive source references rehashed.

No-early-half check definite midpoint violation:1.563944s,depth.62387471,
15ms early. Shiftedbracket rejected;1cell/depth0eventbudget unresolved. Front
accepted/openrear+blackocclusion refused;offkey unresolved;7invalidinputcases
refused. Existing no-unsampled-note-boundaries unittest ran1 OK,not interval
soundness proof. v1summary failed nonexistent Limits.minimum_depth;v2fixed
uses spec.minimum_hold_depth,preliminary preserved. No production change.

Important obstruction: continuously engaged depth>.5 at onset necessarily
implies pre-onset>.5 by continuity. Existing .8-at-onset hold gate,even1nm
allowance here (~.7999998875),cannot coexist with exact no-early-.5 timing.
Do not waste quintic optimization on this incompatible conjunction,or silently
move clock/weaken hold/rename threshold as hammer. Need calibrated physical or
explicitly synthetic action event before musical timing admission. Current
horizon still ends before full duty/source15->16handoff.

Jev2actualadvisorycalls;second supplied incorrect hypothetical leverfloor and
agreed;actual contact.py disproved it(noleverfloor),no patch applied. Reviewer
timeout notcredited. Rejected multifilepatch preflight wrote nothing;measured
hashesunchanged. Report `reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-25.md`;
API `rig_realism/lab/HAND_KEY_THRESHOLD_API.md`; canonical evidence
`rig_realism/artifacts/realism/piano_key_threshold_20261015_iteration25_v2/`.
Nominalproxyonly;native rounding/fullskin/interhand/force/acoustic/perceptual
claims unproved. No overall acceptance bound;loop not complete. Manifest25 is
reported-only;no hostcheckpoint/receipt-sync/deposit invoked by worker.


## Iteration 26 — all-box rest-start handoff obstruction (reported)

New opt-in `blockout/rig/interval_reach.py`: nonthumb fixed-root/fixed-wrist,
other coordinates locked, EXACT zero initial velocity. Endpoint radius is
integral min(A*t,V) dt, intersected with position bounds. No terminal rest
assumed. Outward 30dps FK elliptical-support-point coordinate hull encloses
native positive normalized softmin pad without loose weight divisions.
Whole-box negative necessary contact margin excludes; otherwise bisect widest
joint coordinate with overlapping outward midpoint. All excluded ->
`certified_infeasible` (NEGATIVE result, never admission); any budget unknown
->`unresolved`. Caller must establish rest/lock assumptions. No roundoff,
physical uncertainty/fullskin/performance claim.

Saved iteration24 candidate SHA16081626a4c51e6f8a9fecf89ca9cd8da557ed32a6ffe8ee46e6fc0860db47b7
unchanged. Index constant/zero jets across all saved knots. Saved endpoint
1.656312 -> source16 MIDI71 index1 onset1.677628 =21.316ms,12rad/s200rad/s2:
complete rest-start endpoint box excluded in1cell, hitpad_rear upper -6.247291mm,
hold_upper upper -10.015610mm. Same saved rest posture reanchored30ms:3cells
2excludedleaves;40ms:35cells18leaves;50ms:325cells163leaves, all infeasible.
60ms:1023cells506excluded12unresolved. NOT proof 60ms sufficient; NOT a path.
Thus append-only late fixed-wrist index splice is impossible under scope;
prepare earlier (or explicitly re-certify a different family).

Index-only optimized static two-finger endpoint exists, all other coordinates
bit-identical. Existing interval_entry boundary+1ms stationary certificate
291/291checks,0unresolved. Boundary checks departing source15+arriving source16
closed contact. Actual emitter depths69=.8005986723261941,71=.8662402030998727.
NOT handoff! Rushed rest-rest quintic to chosen target definitely speedviolates;
independent power peak82.409736rad/s11904.49325rad/s2.164.455ms diagnostic
minimum only THIS selected rest-rest quintic,not global pathminimum.

Canonical `artifacts/realism/piano_handoff_20261015_iteration26_v3/`:
REACH,LEAD_SWEEP,BUDGET,ENDPOINT_SEARCH,ENDPOINT_CERTIFICATE,
RUSHED_SPLICE_KINEMATICS,SUMMARY,ENVIRONMENT,SOURCES,sources/,INDEPENDENT.
Trial `lab/piano_handoff_trial.py`; replay `lab/piano_handoff_replay.py`.
Independent native+actual strict/posture emitter5697poseevaluations0contract
failures:4112actualbox,528each30/40/50ms,1statictarget. All sampled index depths
in excludedboxes0, necessarycontactsurvivors0. Sampling NOT allboxproof.
80digitDecimal radius confirms displayed outward boxes;122current/archive
filepairs rehashed. Replay sourcehash and primary manifesthash bound separately.
Deliberate150ms1cell/depth0 unresolved; rushed splice witnessed_violation.

Reviewer coremath no defect found; fixed receipt rounding (explicit outward
nextafter), doubled proposal thumb allowance (native_margin already adjusted,
compare0), and source closure omissions before v3. v1endpoint-only and v2
pre-review retained. v3 records environment/packages; refuses RIG_*,PIANO_OVR,
HAND_MODEL overrides; loaded local imports + blockoutPython/JSON archived.
Jev1actual advisory call favored bounded index-only diagnostic,not measurement.
Smallest pre-existing test
`tests.test_hand_potential.HandPotentialTests.test_duty_ending_at_right_boundary_is_checked_before_release`
ran1 OK exit0 after changes;not interval proof. No broadsuite claimed.

API `rig_realism/lab/HAND_REST_START_REACH_API.md`; report
`reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-26.md`.
Full thumb duty/coupled earlier preparation/handoff remains open. Physical
key-to-note action timing conflict from25 unchanged; do not relax times/depth,
or equate synthetic threshold to hammer. No new playable video/wholephrase
claim. No overall acceptance bound;loop not complete. Manifest26 reported-only;
worker does not run host checkpoint/receipt-sync/deposit.


## Iteration 27 — rest-arrival endpoint obstruction (reported; not performance acceptance)

New opt-in `ReachIntervals.terminal_rest_forbidden` reverses the rest-start rate
envelope. With fixed wrist/root and EXACTLY zero index velocity at the saved
stationary source15/source16 endpoint, every possible pose 30.001 ms and 35 ms
earlier has an unpermitted native upper-key section collision. Canonical:
`artifacts/realism/piano_terminal_rest_20261015_iteration27_v4/`.
83+425 processed cells, 42+213 excluded leaves, zero unresolved leaves.
This excludes that exact rest endpoint, NOT moving arrivals, other endpoints or
wrist motion, and grants no actuation permission. Other digits may move; all
possible other depressed keys must be declared and are freely enclosed in [0,1].

Independent Decimal covering/envelope checks + native/gated-emitter replay:
5,361 evaluations, zero diagnostic-contract failures, 124 source/result references
checked current+archive. The static endpoint still emits valid .8005986723/.8662402031
depths when both keys ARE permitted. Budget and hover counter-target unresolved;
six invalid-input controls refused. Reviewer identified consumed generator keys
(false-infeasibility risk), fixed by frozenset materialization; final tuple/generator
receipts equal. Existing closed-duty-boundary regression passed (1 test).

A separate 125-candidate earlier-index-preparation screen had no survivor: all
collided and depressed a forbidden key, even though 13 cleared sampled rates and
positions. This finite search is NOT the impossibility proof. Original saved
thumb file unchanged; altered piece reconstruction requires full reclassification.
One actual Jev call supplied advisory prioritization only.

Next: moving terminal index jets or a different endpoint (or explicitly classify
wrist motion); do not keep interpolating to this exact stationary endpoint with
forced rest arrival. Musical onset/action calibration, exterior splice/full score,
uncertainty/full skin/interhand/audio/perceptual grace remain open.
API: `lab/HAND_TERMINAL_REST_API.md`.
Report: `../reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-27.md`.


## Iteration 28 — signed moving-arrival velocity exclusion

New classifier: `blockout/rig/interval_arrival.py` (`ArrivalIntervals`). Generalizes
rest-only reverse reach to signed digit-local terminal velocity intervals using
qT-F(v_upper,h) <= q(time) <= qT+F(-v_lower,h), acceleration/speed capped, outward
interval arithmetic; empty position intersection explicit, budget stays unresolved.
No actuation, physical-onset, continuation or full-performance admission.

For the unchanged iteration26 first-survivor two-finger endpoint, fixed root/wrist,
source16 onset and snapshot .030001s earlier, original .5mm environment tolerance:
- all four index terminal velocities in [-2,2] rad/s: 808 leaves excluded, zero unresolved;
- [-2.5,2.5]^4: initial4095 cells left4 unresolved; budget-only refinement to8191
  used4641 cells,2321 excluded leaves,zero unresolved. Weakest upper margin
  -5.823263247417147e-08m. Thus at least ONE index joint must arrive faster than
  2.5rad/s in magnitude for an admissible fixed-wrist approach to THIS endpoint.
- v7=0 with remaining velocities in[0,12] or[-2,12] stayed unresolved, NOT feasible.
  v7=0 is supplied as a conditional query, never inferred from nearly-active limit.

Precision finding: q7=.48527128513749895, upper=.485271285137499; gap
5.551115123125783e-17rad (one ULP), NOT exact equality. Initial assertion stopped;
corrected driver preserved target and made no zero-velocity inference. Exact-bound
interior-continuation reasoning does not apply by rounding this endpoint.

Independent90-digit Decimal signed-envelope/covering and source-archive audits,
plus native distal-section/gated-emitter replay:141447 EVALUATIONS (not unique
poses),zero diagnostic-contract failures. Refined min sampled residual
.0010110943288127734m vs unchanged .0005m tolerance. Dense samples are diagnostic,
not continuous proof; native hardware roundoff remains outside the certificate.
Broad full-speed box includes distal-section counterpose with zero residual;
no blanket impossibility claim. Rest-tree equality,empty-box,5 invalid velocities,
hover and budget controls checked. Existing closed-duty regression passed1 test.
Original replay tuple-indexing failure preserved; completed replay is
`lab/piano_arrival_replay_v2.py`, records its actual hash separately. One actual Jev
advisory request and a read-only mathematical review; neither is measured evidence.

Bundles: `artifacts/realism/piano_arrival_20261015_iteration28_v2` and
`artifacts/realism/piano_arrival_20261015_iteration28_refined_v1`.
API:`lab/HAND_SIGNED_ARRIVAL_API.md`.
Report:`../reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-28.md`.
Next: synthesize moving arrival AND valid continuation jointly,or move endpoint /
classify wrist motion; do not continue smoothing uniformly slow arrival at this
same fixed-wrist endpoint. Full handoff,splice,physical onset,uncertainty/full skin,
interhand,audio and perceptual grace remain unresolved. No loop completion claimed.


## Iteration 28 follow-up — constructive moving entry, release, smoothing, onset blocker

New fixed-wrist coupled index q/v/a synthesis MOVES the onset endpoint; no
stationary-target impossibility is misapplied. Original timing,roles,speed12rad/s,
acceleration200rad/s²,environment.5mm and all classifier tolerances unchanged.

Three distinct completed candidates,not one composed motion:
- moving entry [1.45,1.742628]:2306 subgrades certified,15292 evaluated cells,
  8799 terminal leaves; independent Bernstein/native/emitter8208 evaluations0fail.
- release extension [1.45,1.776311]:3173 subgrades certified,18355 cells,10764
  leaves;11285 independent evaluations0fail. Clears thumb permission closing at
  1.7576280000000002. Stops1us BEFORE source17 onset,so source16 closed end and
  source17 are NOT certified. Extending horizon further needs complete roles.
- separately smoothed entry [1.45,1.742628]:2306 subgrades certified,14986 cells,
  8646 leaves;8208 independent evaluations0fail. Same-horizon joint ISJ10.5556%
  lower,peakjerk15.2491% lower,largest join jerkjump24.5884% lower vs baseline.
Total27701 native/emitter EVALUATIONS,not unique poses;0 original-contract failures.
All continuous results use unchanged `blockout/rig/interval_entry.py`; C2 shared
jets,not C3. Safety and smoothing are nominal exact-real native PROXIES,not full
skin,hardware rounding,exterior splice,physical onset,perceptual grace or score.

Important newly measured blocker: permitted preparation is NOT note-on timing.
Actual emitter half-depth crossing baseline sampled ~18.55ms early(thumb),13.79ms
(index). Not acoustic calibration or continuous crossing brackets. Added explicit
OPTIONAL no-half-depth-in-preparation-through1ms-before-onset guard returns
witnessed_violation for BOTH roles in BOTH baseline/smoothed candidates. Existing
outward interval depression predicate supplies witnesses; independent native QA +
actual emitter confirms thumb at1.563444 (15.5ms early,depth.60857349),index at
1.66647 (11.158ms early,depth.57640089 baseline/.57661406 smoothed). Four intentional
violation-witness evaluations are SEPARATE from27701 zero-failure safety replays.
Original safety contract/result unchanged; cannot use this uncalibrated proxy to
claim acoustic error,or smoothness to excuse its witnessed violation.

New gradecards keep nominal safety=certified,optional onsetproxy=witnessed_violation,
combined declared contract=witnessed_violation,physical/grace/fullperformance=
unresolved; no averaged pass/perfection score. Saved earlier thumb already crosses
the proxy early,so index-only or jerk-only changes cannot fix both proxy onsets.

Reviewer caught early thumb-only emitter screen (not final evidence),nonconservative
smooth-give objective incorrectly described as conservative (proposal only),and
incomplete horizon. Final native gates/independent audits enforce actual ownership.
One-sided opening penalty fixed proposal boundary blind spot; classifier always
checked closed interiors+exact singleton policies. Independent audit v1 omitted
join singletons;v2 spurious14 position failures were constant-coordinate floating
weighted-sum artifacts;v3 uses constant-preserving affine deCasteljau,NO tolerance
or motion change. Prior failed sources/results preserved. Existing real quintic
acceleration/wrist regression passed1 test after a nonexistent-name invocation failed.
One Deli consult,one read-only review,and one actual Jev request were advisory only.

Bundles under artifacts/realism: `piano_moving_arrival_20261015_iteration28_followup_v5`,
`piano_moving_release_20261015_iteration28_followup_v1`,
`piano_moving_arrival_20261015_iteration28_smoothed_v1`; independent audit suffixes
`piano_moving_arrival_20261015_iteration28_audit_v3`,
`piano_moving_release_20261015_iteration28_audit_v1`,
`piano_moving_arrival_20261015_iteration28_smoothed_audit_v1`.
Sources:lab/piano_moving_arrival_boundary.py,piano_moving_release_trial.py,
piano_moving_arrival_jerk.py,piano_moving_arrival_audit_v3.py,piano_motion_grades.py,
piano_motion_gradecard_v2.py,piano_onset_proxy_guard.py,piano_onset_proxy_witness_audit.py.
API:lab/HAND_MOVING_ARRIVAL_API.md.
Report:../reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-28-followup.md.
Next:calibrate action/acoustic onset or explicitly choose proxy; jointly synthesize
thumb+index onset timing with continued holds/releases; include source16 closed end
and next role; reclassify any smoothed-prefix/release composition. Grace unresolved.


### Iteration28 follow-up addendum — endpoint/timing guard obstruction; paired no-gain

Full-speed terminal-velocity[-12,12]^4 necessary reverse query at exact smoothed
index onset pose,fixed wrist,1ms earlier:original8191-cell budget unresolved6.
Centered-pad mean experiment at32767 budget returned16781 cells8391excluded0
unresolved; equal-budget ORIGINAL natural pad returned IDENTICAL COMPLETE RESULT.
No measured centered benefit;do not promote. Budget resolves this endpoint-specific
proxy obstruction without changing limits/tolerances. Retained original baseline:
artifacts/realism/piano_moving_arrival_20261015_iteration28_onset_reach_baseline_v1.
Paired:artifacts/realism/piano_pad_enclosure_20261015_iteration28_comparison_v1.
Experimental copy independent Decimal/tree/native/emitter audit142647 evaluations0
fail,min QA half-depth excess.002179340744398236m,min emitteddepth.77615466336.
Separate baseline audit repeats all checks; keep repeated counts distinct.
Thus route-only or jerk-only changes to SAME onset pose cannot satisfy selected
1ms halfdepth guard; move endpoint/classify wrist or calibrate actual action/onset.
Not a universal endpoint impossibility or real acoustic threshold. Original native
safety certificate and additional guard violation still separate.
Centered opt-in source:blockout/rig/interval_pad_mean.py,not default. Diagnostic1632
poses0 nonzero-box containmentfail,derivative finite-diff discrepancy1.3285e-11.
Singleton exact-real/native difference1.0408340855860843e-17m reported,NOT tolerance
relaxed or hardware roundoff proof. Equal-budget zero gain is an explicit negative
finding. Existing native skin-pad regression1test passed with old ResourceWarnings.
Report28-followup/API updated; earlier report28 and immutable exhibit28 untouched.

Baseline endpoint-guard independent audit completed:122source references,142647
native/emitter repeated evaluations0diagnosticfail,minhalfdepth excess.00217934m,
mingateddepth.77615466336. Natural/centered/baseline resultSHA256 all identical:
cc4733944a067e121e83ac70a173b49b656596fb4449249eb1b4910245f8f750.
These repetitions are separate from experimental142647 and constructive27701.


## Iteration 29 — endpoint-region timing incompatibility, not a single frozen target

New opt-in `blockout/rig/interval_timing_compatibility.py` covers a declared BOX of
onset poses. With fixed root/rotation and original index speed12rad/s, a speed-only
backward necessary tube is checked with a separate universal owned-half-depth
subdivision. Onset-contact exclusion also allowed; any resource/precision survivor
is unresolved. Exact dyadic domains/cuts; strict subdivision progress. No production
promotion, note/role/physics/tolerance change or new motion.

At source16 onset1.6776280000000001 and earlier1.6766280000000002, entire saved
index-center+/-.005rad per-joint box excluded:1 endpoint root,56085 earlier-tube
cells,28043 excluded leaves,0 unresolved. Smaller+/-.001rad box:24583 cells,
12292 excluded leaves,0 unresolved. Thus tiny endpoint/jerk/route tweaks within
wider box cannot fix optional1ms early-depth guard under these fixed-wrist
assumptions. NOT a universal endpoint/wrist/acoustic impossibility.

Independent v2 audit (no interval classifier imports) checks exact-rational covers,
original speed-tube containment,121 source references plus imported dependencies;
native ownership/hinged surface and actual gated emitter replay476731 evaluations
for wide box,208964 for small box,0 diagnostic failures. Min wide half-depth excess
.002035011883893596m;min emitteddepth.7577486377430299. Repeated v1 audit counts
are separate,NOT unique poses/new coverage. Native replay is sampled diagnostic,
not independent continuous geometry proof or hardware rounding guarantee.
V2 refuses optimized Python (rejection checked),validates dimensions,float64 and
finite replay; original v1 source/receipts retained. Logical classifier review
conditional on inherited enclosures found no confirmed issue. Two actual Jev calls
were advisory only; timed-out/unavailable reviewers were not validation.

Full-domain pilot8191 endpoint cells:3384 contact-excluded720 unresolved; NOT global
impossibility. Local pilot32767 endpoint cells with unsplit tube:0 exclusions,
16402 unresolved; nested tube refinement solved missing dependency. Original
sources archived; initial bare-system-Python starts failed scipy import before
creating outputs. Controls:budget unresolved,long20ms lead unresolved with earlier
ownership escape sample (NOT trajectory),wrong-key contact excluded,5 invalid
inputs rejected,sub-binary64 strict split checked. Existing empty-duty regression
passed1 test. New source snapshots current-byte hash replay also passed.

Bundles:`artifacts/realism/piano_timing_region_20261015_iteration29_` followed by
`wide_nested_v1`,`local_nested_v1`,`wide_nested_audit_v2`,`local_nested_audit_v2`,
`controls_v1`,`full_v1`,`local_v1`. API:`lab/HAND_TIMING_COMPATIBILITY_API.md`.
Report:`../reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-29.md`.
Next:larger endpoint/wrist change OR calibrate action/acoustic model; any replacement
requires whole original safety/hold/release/next-role/exterior-splice verification.
Acoustic timing,uncertainty/fullskin,interhand,grace,error-free full playing remain
unresolved. No loop completion claimed.


## Iteration 30 — mandatory evidence audit and fail-closed grade admission

Reconciled iteration16–29 active claims against 86 explicit primary JSON files,
zero missing in final index, and all eight supplied background logs. No costly
optimizer/native replay/deploy was launched. Distinctions preserved: exact-real
local certificate vs native samples; optional1ms early-depth vs native permission;
separate candidates/overlapping exclusions cannot donate coverage to one another.
Search checkpoints25/50/75/100/125 are cumulative: dedup gives125 unique proposals,
13 sampled-kinematic survivors,zero native-screen survivors,not375/31. Release
branch ends1.776311 vs source16 duty end1.776312; smoothed branch ends1.742628 and
is a different motion. Final full-domain timing pilot remains unresolved.

Added stdlib `blockout/rig/entry_evidence.py`; existing motion gradecard invokes it
and checks current+archived source bytes and audit inventories. Reconstructs closed
schedules from original duties; requires every segment/boundary/kinematic/geometry
check and nonempty exact-rational leaf partition; rejects status/count/scope/identity
mismatches. Structural consistency ONLY,not geometric reproving or attestation.
Real saved smoothed receipt accepted:2306 subgrades,8646 leaves,14986 cells.
25/25 real-receipt structural mutations rejected,zero unexpected accepts.
11 focused unittest cases OK using mv_tools environment,including8 pre-existing
closed-duty tests. First combined test attempt failed missing mpmath in blockout
venv; corrected environment only,no install. CLI initially missed HAND_SCALE then
output parent; both stopped output until corrected. Guessed release and controls
filenames corrected; first incomplete index preserved; final86-file index complete.
Existing v2 gradecard still reports early-depth witnessed_violation and rejects
smoothness eligibility for that declared proxy. No note/role/limit/tolerance/motion
change; no new jerk/acoustic/grace gain. Whole performance remains unresolved.

Bundle:`artifacts/realism/piano_evidence_gate_20261016_iteration30_v1`.
API:`lab/HAND_ENTRY_EVIDENCE_API.md`.
Report:`../reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-30.md`.
Next: endpoint outside excluded local region or rigorously classified wrist model;
calibrate proxy to actual key action; certify same smoothed+extended candidate,
preceding/following joins,complete source16 release,robust skin/interhand and grace.
No loop completion claimed; no acceptance command is bound.


## Iteration 31 — unique transverse nominal key-depth attacks

Added opt-in `blockout/rig/interval_key_transversality.py`: whole-window threshold
confinement AND positive physical-time threshold-surface rate on every bracket
piece certify exactly one upward geometric crossing. Analytic native pad
Jacobians include normalized soft-min derivatives. Restricted degree5 controls
are differentiated with their actual duration; recursive children halve duration.
No sampled or acoustic admission; no policy, score, motion or tolerance changes.
Read-only review found a float32 timestamp normalization mismatch between the two
passes; corrected before measurement. Existing empty-duty unittest:1 OK (narrow
regression only); actual saved-motion experiments verify new measurement paths.

Baseline + unchanged jerk-smoothed candidate:12/12 event contracts certified,
11,112 cells/5,622 leaves across roles15/thumb69 and16/index71 at .2/.5/.8 depth.
Each candidate's reversed-direction control:witnessed_violation; exhausted budget:
unresolved. Root uniqueness is new; old brackets alone only confined crossings.
Smoothing shifts index20% crossing later2.526–6.526us,50% earlier2.205–6.205us,
80% earlier21.333–25.333us (outward original values in COMPARISON.json). Thumb
brackets overlap; no exact unchanged timing inferred. This is not perceptual gain.

Four wider half-depth SURFACE-rate queries over outer20%-to80% intervals certified:
2,166 cells/1,086 leaves total; native central finite differences at1,086 leaf
midpoints had zero containment mismatches. Source16 includes original-knot split.
NOT a certificate of actual normalized-depth monotonicity away from F=0; lever
rate correction still required. No new gated-emitter evaluations were counted.
1,566 archived source-map entries checked (duplicates across two783-entry maps).
Initial stroke processes1134/1135 failed NumPy-bool JSON serialization, preserved
v1 outputs; explicit bool conversion and new v2 outputs1136/1137 completed with
certificates+diagnostics. Final stroke-header scope correction is docstring-only;
exact source hashes/text transformation retained in FINAL_SOURCE_NOTE.json.

Bundles:`artifacts/realism/piano_key_transversality_20261016_iteration31_` followed
by`baseline_v1`,`smoothed_v1`; stroke bundles:`piano_key_stroke_20261016_iteration31_`
followed by`baseline_v2`,`smoothed_v2`; comparison:`piano_key_attack_comparison_20261016_iteration31_v1`.
API:`lab/HAND_KEY_TRANSVERSALITY_API.md`.
Report:`../reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-31.md`.
Next:classify actual full-stroke depth derivative with lever correction; calibrate
action/hammer and tolerable event changes; then same-candidate smoothing under
all existing mandatory safety/early-depth requirements. Optional early-depth
still witnessed violation; whole release,exterior splice,uncertainty,interhand,
acoustics,grace,error-free playing unresolved. No loop completion claimed.


## Iteration 32 — continuous actual key-depth speed, including changing lever

Added opt-in `blockout/rig/interval_key_depth_rate.py`: active nominal depth
D=(top-z)/(.010*ell), ell=(y0+L-y)/L, so
D'=(-z'*ell+(top-z)*y'/L)/(.010*ell**2). Not fixed-threshold F' away
from roots. Every certified closed cell proves native engagement, 0<D<1 and
strict desired actual-depth-rate sign. Analytic FK/support/softmin derivatives,
outward original-net restriction, physical-time derivative scaling, halved
controls+duration on split. Fixed wrist/finite complete binary64-normalized knot
arrays/nonempty windows required. Opposite midpoint is a witness; zero/uncertain,
clipping/pole/ownership and resource issues unresolved. Budget per segment part.
No new motion, safety promotion, threshold/action calibration or tolerance change.

Unchanged iteration28 baseline SHA96b03aa3... and smoothed SHA152b5422...:
4/4 source15 thumb69/source16 index71 outer20%-to80% strokes certified;2,186
evaluated cells,1,096 leaves. Index covers2closed parts at1.6563119999999998s.
Thumb window1.5540547851948434..1.5763380454551414s:actual D' enclosure
[.02109057451,97.96726554]/s;412leaves each. Baseline index window
1.6549681895820647..1.6764502230294605s:[.94532584781,65.12064976210]/s;
smoothed index1.6549727155108058..1.6764268903081583s:
[.87210057580,65.06900362242]/s;136leaves each. Conservative bounds NOT measured
extrema or grace ranking. Thumb correction strictly negative throughout both
windows:[-1.37555206764,-.03217764290]/s. Index correction sign unresolved despite
positive native samples. Smoothed vertical-only lower enclosure negative does
NOT witness vertical reversal;actual-depth lower enclosure positive.

Trial1138/1139:1,096 native finite-difference sites0diagnosticfail. Separate audit
1140/1141 (does not invoke new classifier):3,288 sites0fail,complete Fraction
segment/leaf coverage,source/candidate/protocol/parent binding. Counts overlap
midpoint sites;do not add as unique evidence. 794source-map entries each,1,588
including repeats;0blob/current mismatch. Auditor added later,its exact source
text+SHA saved inside each audit receipt. Shares native FK;not independent formal
Jacobian proof. Reverse controls witnessed_violation;one-cell/depthzero controls
unresolved;emptywindow+zeroduration rejected. 1smallest preexisting empty-duty
regression passed;not proof of new theorem. External review timed out;Jev advisory
weakly favored algebra,not acceptance. No broader test/build sweep.

Bundles:`artifacts/realism/piano_key_depth_rate_20261016_iteration32_` followed by
`baseline_v1`,`smoothed_v1`,`comparison_v1`. API:`lab/HAND_KEY_DEPTH_RATE_API.md`.
Report:`../reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-32.md`.
Next:hybrid acquisition/clipping/keybed/release boundary classification and
calibrated action,then admissible onset/wrist optimization without erasing old
early-depth witness. Full release/exterior/uncertainty/interhand/scorewide/grace
and error-free playing unresolved. No loop completion claim.


## Iteration 33 — acquisition clip-boundary C1 witness, not joint-jerk improvement

Added opt-in blockout/rig/interval_key_boundary.py with raw F_b=top-z-b*.010*ell,
boundary0/1 strict sign/rate AND all-cell native engagement. Whole saved horizon
prefix/below + strict increasing bracket + suffix/above proves one root; all
original segments/closed knots covered, original-net restriction, physical-time
rate scaling, exact dyadic leaves, budgets unresolved. Fixed-wrist finite complete
knot jets; empty queries/nonpositive durations rejected. Boundary1/below over
whole horizon excludes raw saturation, NOT stricter mechanical keybed safety.
No motion/native contact/travel/tolerance/controller/default-policy changes.

Unchanged baseline/smoothed candidates:8/8 contracts certified(4rest events and
4saturation exclusions),6736evaluated cells/3404leaves. Each root bracket lies
strictly inside one original segment. At F=0,R'=F'/(.010*ell)>0; native D=clip(R,0,1)
therefore C0 but NOT C1 at acquisition. Certified event witnesses separate C1
smoothness violation,NOT error-free/perceptual rejection or physical-action jump.
Thumb both brackets[1.5507059088901982,1.550707908890198]s,one-sided normalized
velocity[61.67273613081961,66.67007925630196]/s. Index baseline bracket
[1.6495364805327732,1.649538480532773],smoothed
[1.64954195944893,1.6495439594489298]s;delay[3.478916156929301,
7.478916156600236]us. Index jump bounds baseline[36.543972184685494,
37.11179006780301]/s,smoothed[36.53997757621827,37.105423203124865]/s overlap:
NO strict jump-reduction certificate. Thumb overlapping brackets not timing equality.

Native diagnostics deliberately NOT zero containmentfail:trial3404sites8mismatch,
0predicatefail;separate audit10212sites24mismatch,0predicatefail. Max native
surface distance outside interval4.336808689942018e-18m at stationary thumb
originalsegments6/7(rest+unsat). Frozen exact-real singleton-width bounds are
NOT native hardware-roundoff envelopes; no widening/tolerance change. Initial
v1process1142/1143 stopped after partial thumb receipts on strict containment;
preserved unchanged. V2instrumentation separates containment vs sign diagnostics;
classifier unchanged. Processes1144/1145 trial,1146/1147 audit completed with actual
saved receipts. Do NOT add repeated trial/audit sites as unique poses/proof.

Separate audit invokes no new classifier;checks Fraction coverage,expected segment/
range intersections,strict saved bounds/root aggregation and source binding;
1580source entries including repeats,0blob/current/coveragefail. Shared native FK,
NOT second formal Jacobian or hardened malicious-receipt validator. Reverse/wrong
saturation controls witnessed_violation,budget exhausted unresolved;emptywindow,
zeroduration,interiorboundary,endpointbracket rejected. One smallest preexisting
empty-duty regression passed once;not theorem test;no broad test/build sweep.
Jev logical advisory used,not acceptance.

Bundles:artifacts/realism/piano_key_boundary_20261016_iteration33_ then
baseline_v2,smoothed_v2,comparison_v1. API:lab/HAND_KEY_BOUNDARY_API.md.
Report:../reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-33.md.
Next:separate nontransverse root certificate for necessary zero normal-velocity
acquisition,or calibrated compliant action;new motion must retain all mandatory
safety/duty checks and address existing optional early-depth witness. Full release,
uncertainty/interhand/scorewide/acoustics/grace unresolved. No loop completion.


## Iteration 34 — necessary contact-stop window obstruction (reported)

Added opt-in blockout/rig/contact_stop.py (Fraction arithmetic),
lab/piano_contact_stop_trial.py and separate piano_contact_stop_audit.py. No
planner/candidate/geometry changed. For velocity Lipschitz with bound A_j, zero
selected coordinate velocities at common r and preserved endpoint velocities/times
require a+|vL_j|/A_j <= r <= b-|vR_j|/A_j. Intersect all and imposed event bracket.
Empty => certified_infeasible under assumptions; nonempty/equality ALWAYS unresolved.
Old root bracket is repaired-event requirement only in fixed_event rows. Separate
whole_hand/contact_finger and fixed_event/event_anywhere_in_support policies.
NOT obstruction to all zero-normal-pad-velocity joint-space repairs.

Actual sweep: 256 overlapping support/mode/policy rows,97excluded159unresolved,not
independent performances. Both candidates: local whole-hand stop excluded even if
event moves; fixed-event finger-only stop excluded. Thumb30ms local segment single
coordinate stop+restart lower bound baseline48.464/smoothed48.594ms; index8.684ms
local baseline93.384/smoothed93.430ms. Thumb-only unrestricted event unresolved;fixed
contact is ~1.763ms after left knot but braking from4.5rad/s needs22.5ms. Local
index finger-only event anywhere excluded too.
Shortest enumerated fixed-event supports not excluded (NOT feasible),both motions/
modes:thumb knots[0,2]1.45-1.578944s128.944ms;index[4,8]1.617628-1.742628s125ms.
Index support ends65ms into source16duty;cannot reuse held-duty grades.

Conditional exact-root C2 warp f=3x^3-3x^5+x^7,identity endpoint jets,isolated
zero f'=f''atcontact. f'=x^2[7(x^2-15/14)^2+27/28]>0 except0. With exact root
and h>0, transverse raw depth becomes cubic,clamped proxy C2 not C3;jerk jumps
at patch joins. Rounded bracket midpoint NOT exact root certificate. Two native
midpoint-warp diagnostic sites/contact show54.76-70.12x acceleration utilization;
diagnostics not interval witnesses. No warp exported/refit,new motion NOT synthesized.

One focused unittest run:15testsOK (7new+8preexisting duty-coverage). Separate exact
receipt audit:256rows806sourcebindings,0arithmismatch,0missing/duplicate. Prior790
bindings/bundlechecked,current+blob;root classifier NOT rerun. Source blobs retained.
Jev advisory and static review used;not acceptance. Derived output out of finite
binary64 display range fails closed;absolute continuity/event bracket assumptions
explicit. Native hardware-roundoff NOT certified.

Bundle:artifacts/realism/piano_contact_stop_20261016_iteration34_v1/
API:lab/HAND_CONTACT_STOP_API.md
Report:../reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-34.md
Next:normal-velocity-constrained joint path allowing tangential joint movement,
nontransverse root grade and all safety/duty regrades;or earlier approach on
unresolved supports. Optional early-depth violation,full release/duty,roundoff,
uncertainty,interhand,acoustic action and calibrated grace remain open. No completion.


## Iteration 35 — normal-only contact jet overlays; all saved proposals rejected

Research-only actual digit overlays, not scalar stops: analytic pad-z gradient,
least-Euclidean-change normal-velocity projection; curvature from fixed-direction
analytic-derivative finite differences, NOT Hessian enclosure. Only contact digit
refitted; all untouched coordinates evaluate original base curves exactly under
existing frozen-duration convention. Shared middle jet and copied outer knot jets.
No production motion installed; no old certificate transferred to changed curve.

64 base/overlay proposals (14thumb+18index per base), 50 distinct serialized digit
overlays, 2 base hashes. Complete two-part digit kinematic grade:56 witnessed
violations,8 certified,0 unresolved. All index candidates fail, despite contact
knot acceleration utilization only.5091 baseline/.4639 smooth. Thumb projection
retains3.33946rad/s joint-speed norm; index3.69606/3.70999. 8thumb survivors require
wide support and all lose source15 held-contact at1.578944s: outward composed-curve
hold_upper margins -4.3964/-5.8220/-6.0261/-6.3475mm (both bases). Therefore all64
SAVED candidates rejected, not global impossibility of normal-constrained repairs.

2228 native geometry diagnostic sites;6 sampled-clear candidates all fail kin.
Every frozen proposed-contact point has F interval excluding0 (magnitude1.33e-17
to7.35e-17m); normal-rate intervals also exclude0. Tiny residual NOT exact contact
or C2 clamped-depth certificate. Cubic crossing direction/unique-root unproved.

Separate audit:806sourcebindings0mismatch;228contiguous leaves,108certified checked
by exact Fraction convex hulls,120violation leaves exact negative witnesses and
containment checked;0arithmismatch/coveragegap;8/8survivors interval-held rejected
on actual composed polynomial,not rounded sample pose. Trial proc1148/audit1149
completed; explicit rejected-family report saved,exit alone not acceptance.
One pre-existing focused contact-jet unittest:1testOK,not new implementation proof.
Jev risk advisory + reviewer used,not acceptance. New audit source/evidence bound
separately since added after trial snapshot. No native-roundoff/grace/full safety
or physical note-on certificate;no new render. Prior errors/blockers remain.

Bundle:rig_realism/artifacts/realism/piano_normal_contact_20261016_iteration35_v1/
API:rig_realism/lab/HAND_NORMAL_CONTACT_API.md
Report:reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-35.md
Next:hard held-duty anchors and earlier approach, optimize free tangential jets;
nontransverse exact-root classifier,not more blind support widening. Not complete.


## Iteration 36 — held anchors expose a fixed-pose timing obstruction

Research-only anchored approach: fixed original left knot and held-onset complete
jets, copied unmodified suffix without refit; earlier numerical event and optimized
4digit velocity+4acceleration entries, frozen old rounded contact pose. Baseline/
smoothed thumb+index:44 proposals,16solver successes;8continuous digit-kinematic
certifications,36violations. 8solver successes still fail continuous grade. No
Cartesian tangency/unique root/C2 clipped-depth/performance certificate.

Independent Fraction replay:811source-map bindings+138audit evidence bindings,
44exact endpoint identities,275leaves(214certified/61violation),0arithmismatch,
0coveragegap. 8survivors:1048native replay sites,0held-contact failures(sampled,
NOT all-time proof),364instrument-gate failures ALL before unchanged30ms attack
permission;per-curve max native residual2.556–5.088mm vs .5mm gate. 8/8actual
composed-polynomial interval owned-key early pad penetrations1.768–3.668mm;
NOT section-collision/physical audible-onset proofs. Earlier onset deficit removed
at checked sites,NOT playable success. 2992trial diagnostic sites,not unique poses.

New anchored_contact.anchor_window necessary fixed-affine family grader:
D=|J(qr-qc)|,B=sum|J_i|A_i,V=|Jvr|,|Jv_event|<=eps. Necessary
D<=min(eps*T+B*T^2/2,(eps+V)*T/2+B*T^2/4). Exact Fraction,strict negative slack
only certified_infeasible;otherwise unresolved,NEVER feasible. Fixed q_c/J/anchor
cases excluded throughout allowed final30ms:thumb slack-1.354057801mm(both),index
-4.314145885/-4.319899462mm. J frozen numerical coefficients NOT exact Cartesian
Jacobian;theorem NOT all true tangencies/poses/piano impossibility. 8survivors exact
same frozen event pose and |Jv_event|<=5.218e-15m/s<1e-10cap,events too early.
Wide-window/large-speed controls unresolved;4invalid controls rejected.

One preexisting focused native-joint repair regression passed(1testOK),not new
implementation proof. Trial1150/audit1151 actual saved receipts inspected;exit
alone not acceptance. Jev twice used+math advisory review,not acceptance. Attempted
read-only review subagent timed out,no verdict counted. No broad overlapping tests.
No production motion/default/contact/travel/tolerance changes,no new video.

Trial:rig_realism/artifacts/realism/piano_anchored_contact_20261016_iteration36_v1/
Audit:rig_realism/artifacts/realism/piano_anchored_contact_20261016_iteration36_audit_v1/
API:rig_realism/lab/HAND_ANCHORED_CONTACT_API.md
Report:reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-36.md
Next:change contact pose/wrist jointly with anchored trajectory and exact-root
construction;retain early environment gates,not more fixed-pose event tuning.
Loop incomplete;no acceptance command bound.


## Iteration 37 — free contact poses obtain local on-window crossings, not grace

Distinct from fixed-pose event/jet tuning: 12 unknown contact q/v/a variables,
external preparation+held jets copied, wrist/fingering/attack window unchanged.
Completed v2/v3/v6 runs each16proposals(two bases,thumb/index,25/30ms,height-only
or order2stop);48rows with repeats,not48unique motions. v2:0kinvalid16violations,
including between-grid acceleration breach .013171rad/s2 despite solver success.
Inward proposal buffers only,hard limits unchanged. Canonical v6:8thumb kinvalid,
8index witnessed violations(incl4.97e-9rad upper-position breach kept explicit).
Six kinvalid thumb outputs fail contact construction;two height-only30ms outputs
converge but each has2native instrument-envelope collision diagnostic sites.

New positive: moved thumb contact pose yields2source-bound local zero-depth
crossings inside allowed approach. Same thumb overlay across baseline/smooth,
not independent discoveries. Bracket[1.548944,1.5489449999999998]s,begin permission
1.5489439999999999. F0endpoints -7.08185e-15m,+4.70928e-7m;engaged strict F0rate
proves unique LOCAL root. Normalized raw depth-rate at root[53.80038,55.56084]/s:
clamped depth NOT C1. No whole-horizon uniqueness/early-root exclusion claimed.
Native envelope collisions at1.5475139/1.5483198 while pad +.6783/+.29495mm high.
All16 SAVED proposals rejected;no new motion installed,no limits relaxed.

Independent Fraction replay:150leaves140cert10witness,0arithmismatch/coveragegaps;
96point/first-order overlap checks;2600composedcurve diagnostic sites;8held-onset
checks0negative failures,NOTall-time contact proof. Separate local crossing replay
checks4endpoint signs2rateleaves2reversedcontrols,0mismatch.817source snapshot
checks0mismatch;888explicit closure bindings separately checked against live+blobs.
Actual jobs1161/1162 receipts inspected.1preexisting focused nativejoint regression
OK(not newimplementationproof);earlier identical check not distinct extra gate.

New nominal second pad jets use analytic Jet2chain rules;first-order crosschecks
only,no independent Hessian/all-box theorem. Large backward reachable boxes
explode/supportpole,NOall-pose obstruction. Numerical optimization failures are
not global impossibility. Jev twice advisory used;architectsubagent timeout,no
review credited. Failed partialv1/v4/v5+firstaudit retained,not completed results.

Canonical:rig_realism/artifacts/realism/piano_contact_pose_20261016_iteration37_v6/
Audit:same prefix iteration37_audit_v3/;localroot:iteration37_crossing_v2/;
independentrootreplay:iteration37_replay_v1/. API:lab/HAND_CONTACT_POSE_API.md
Report:reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-37.md
Next:couplecontactpose+heldconfiguration/jet,wristifneeded,enforcefull-envelope
throughapproach;rootaware nontransverse acquisition+fullregrade. Native roundoff,
uncertainty,duty/release,interhand,physicalaction,acoustics,calibratedgrace open.
No newvideo,no acceptance command bound,no completion claim.


## Iteration 38 — sampled-section entry precedes pad entry; permission allowance isolated

Research-only diagnosis of iteration37's two height-only/30ms thumb survivors.
No new motion/production change/video; both remain rejected. One edited thumb
curve on two distinct base motions (serialized overlay metadata differs).

Exact-Fraction original-piece restrictions, nominal interval ellipse/heightfield:
bone2,u1 surface event bracket[1.546037664391354,1.546037684391354]s,
2.906315609–2.906335609ms before permission1.5489439999999999s, pad above
1.385622098–1.386093902mm. Existing.5mm gate event bracket
[1.5470644209735935,1.5470644409735934]s,1.879559026–1.879579026ms early,
pad+.892910345–.893380059mm. Strict signs+rest-key/fixed-searchsorted continuity
establish LOCAL existence,NOT first/unique crossing.4row/event brackets,
4reversedcontrols rejected;only2distinctevents because same digit curve.
Two actual prepermission negative section witnesses/row at positive padheight.

Same boundary pose,exact0keydepth:old(no-key,counterfactual at closed edge)
margin-.903839449mm vs actualownkeypermission+.5mm due4mmthumbgive.
Left1usoldpolicyclosure sectionmargin[-.9041286895,-.9030744456]mm;
right1usactualpolicy all12thumbuppermargins+.5mm. All12thumbbedmargins positive
bothslabs(min>6.83mm).No physicalmotion/keydepression explains policychange.
Never call oldpolicyedge an actualboundaryfailure;never relaxthreshold/earlygive.

Added blockout/rig/interval_envelope_entry.py explicitpolicy states,
conditional signbrackets,singlepolicywindow guard. Trial preserves untouchedbase
coordinates and originaljoins. Logicalreview before one existing focused duty
coverage regression:1testOK(not newhelperproof).No synthetic newtests as proof.
Jobs1163/1164failed trialplumbing;1165completedmeasurement,1166completedreplay.
Independentpower/Bernstein/blossom restrictions:1078enclosure/branchchecks,
812live+blobbindings,0missing/mismatch. Sharednominalgeometry,NOT independent
physicalmodel. Initial812missednonPythonmodelinputs;separateimmutableprovenance
rechecked816priorbindings+10newbindings,effectivemodelsnapshot;retrospectivestate
identitynotindependentlyproven.No hardware-roundoff/fullskin theorem.
Jev2validadvisories+read-onlyreviewused,notacceptance.

Measurement:rig_realism/artifacts/realism/piano_envelope_entry_20261016_iteration38_v1/
Replay:sameprefix iteration38_replay_v1/;supplement:iteration38_provenance_v1/.
API:rig_realism/lab/HAND_ENVELOPE_ENTRY_API.md
Report:reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-38.md
Next:coupledapproach/contact+heldposejets constrainedby active sampledsection
penetration/normalvelocity,fullregrade;notpadzonly. Active-sectionswitches,
fullapproach/duty/release,self/interhand,uncertainty,physicalaction,acoustics,
calibratedgraceopen.No boundacceptancecommand,no completionclaim.


## Iteration 39 — posture counterexample; pinned held endpoint speed exclusion

New research library interval_thumb_gap retains native soft pad/ellipse sections,
frozen rotations (not exact unit-sphere simplification), no policy/limit changes.
An optimizer's apparent .786mm minimum missed a near-axis-down basin: a legal
thumb+translated-wrist STATIC counterexample has gap .484380745290065mm under
unchanged .5mm gate;12thumb sections over height bracket clear with minimum
15.6192539um margin,no permission/give. Root is wrist HEIGHT,not time/contact.
Native central whole-instrument/self diagnostics no reasons;self clearance
-.05179191mm under unchanged -.5mm allowance,NOTphysical nonintersection proof.
Other digits/full skin/trajectory NOTinterval-certified. Old small angle box
certifies unfavorable >.5mm gap;new box below .5mm,obstruction grade unresolved.

Specific candidate cannot splice to pinned held endpoint30ms later under current
speeds: wrist y/z and thumb3/4 require1.81978/1.32606m/s,14.8311/27.4096rad/s.
Exact Fraction replay4exclusions;minimum necessary duration68.5239014ms from
speed alone(not sufficient,and score/window were NOTchanged). Entry-only
smoothing cannot fix this splice;co-optimize held pose+wrist with entry next.
No global fixed-wrist infeasibility/global minimum claim survives.

Trial v3 explicitly reported/performance_accepted false. Audit158live/blob
bindings,2independently reconstructed interval point gaps,12shared-library
surface replays,2height signs1reversed control,4Fraction exclusions:0mismatches.
Native gap discrepancies -6.51e-19/-6.94e-18m retained;no tolerance widening.
1pre-existing focused held-duty regression passed(regression only). Jev used
for direction advisory,not proof. Read-only skeptic timed out,no verdict counted.
Initial v1wrong margins call failed;left partial. v2intermediate,v3canonical.
No production motion/geometry/permission/timing changes,no new claimed video.

Trial:rig_realism/artifacts/realism/piano_thumb_gap_20261016_iteration39_v3/
Audit:rig_realism/artifacts/realism/piano_thumb_gap_20261016_iteration39_audit_v1/
API:rig_realism/lab/HAND_THUMB_GAP_API.md
Report:reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-39.md
Loop remains open;no acceptance command bound.


## Iteration 40 — free held-pose reach exclusion and future-braking grade

New opt-in interval_stroke_reach frees wrist xyz and held thumb angles instead
of pinning old held pose. Fixed prior collision-clear entry pose/rotation;
ZERO entry velocity is explicit HYPOTHESIS, not an observed incoming trajectory.
Unchanged actual30ms window, rest/rest, all endpoint regions fail held depth:
1291evals,646excluded leaves,0unresolved;least-negative margin upper -1.223121857um.
36ms/40ms counterfactual and actual rest/free controls stay UNRESOLVED,not feasible.
Native positive pad sample hull + centered factored softmin enclosures; no
threshold/geometry/permission/score changes. No performance accepted.

Independent75digit Jet2 FK replay:650live/blobbindings,4988excludedleaves,
10540covernodes;0source/arithmeticmismatches/coveragegaps. NonPythonmodelinputs
included. Shared native constants,not independentphysicalmodel/roundofftheorem.
Saved rest/free static endpoint contact positive/nativegeometry[] but new exact
endpoint_braking future-viability grade excludes coordinates3and6 from ANY
rest-start bounded-acceleration transfer to THAT endpoint continuing through duty.
Coord3outward speed>=.09731751446rad/s at upperlimit -> limit excess>=.00002367675rad
by.4865875723ms;coord6speed>=3rad/s,room.00409575419rad -> excess>=.01840424581rad
by15ms.80digitDecimal stronger-bound replay confirmsboth. Not allrest/freeposes.
One existing focused jointpath regression1testOK after mainkerneledits;
subsequentbrakingmodule directlyexercisedbyrealendpointmeasurement. Jev2advisories,
read-onlyreviewtimeout,noreviewverdict. v1/v2stopped/intermediate;v3canonical.
No acceptednewvideo or productionmotion. Need incoming/contact+heldjets together
with brakingreserve,continuouspolicycollision/depth/rates/fullheldreleasegates.

Trial:rig_realism/artifacts/realism/piano_stroke_reach_20261016_iteration40_v3/
Replay:sameprefix iteration40_replay_v1/
Braking:rig_realism/artifacts/realism/piano_endpoint_braking_20261016_iteration40_v1/
APIs:rig_realism/lab/HAND_STROKE_REACH_API.md;HAND_ENDPOINT_BRAKING_API.md
Report:reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-40.md
Loop open,no acceptancecommandbound.


## Iteration 40 follow-up — moving tangent entry still cannot stop at held onset

Fresh Deli math review -> distinct endpoint theorem,not more reststarttuning.
New interval_tangent_landing allows arbitrary incoming wrist/thumb rates with
padverticalspeed<=1e-10m/s,terminalALLcoordinaterest,fixedpriorentrypose/rotation.
Linearizednormalstroke<=M*T²/4+eps*T/2=4.137224931mm plus nonlinearremainder.
Nativepositivepad>=min36samples;symbolicallycancelledsampleTaylorremainders,
endpointq±.09rad clippednativebounds. Requiredstroke>=6.719999mm fromunchanged
.8depth/.024hitpadrear/.15keylength. Actual30ms:93cells,47excludedcoverleaves,
0unresolved. Originalweakslack2.710596um;independentreplayweakslack8.184982um.
NOTallmovingheldpaths,norallentryposes/rotations. .1m/snormalcontroland40ms
counterfactual UNRESOLVED,notfeasible. Originalv1directboundbudgetexhausted;
v2measurementthenv3validationcanonical. No productionmotion/thresholdchanges.

Independent75digit analyticmatrixsamplejets:1336live/blobsourcebindings,
170excludedleaves,637covernodes,0source/sign/coveragefailures. BoundsNOTidentical:
actual23nonnesteduppers(maxdifference56.276um),control33;eachstrictsignreproved.
Initialreplayinvalidnestingrequirementfailed;kept,notcanonical. Samegeometry,
notphysicalindependence/roundofftheorem. Jev1advisory,notproof.

Constructivemovingheldcubicangularapproach+quadraticdwell,exactnativewristXYZ
padcompensation,quinticnormalstroke,C2onsetseam. 3canonicalseedproposalsALL
rejected:jointposition-.0326299rad,speed22.8155..22.8158>12,acc526.299>200;
wristdiagnostics1.2467>1m/s,39.4724>15m/s². OptimizationSUCCESSisnegative-slack
maxmintermination,NOTsuccessfulrepair. Independentpolyreconstruction3explicit
finalheldpositionwitnesses;117entry/mixedcandidateJet2pointcomparisons,maxdiff
6.4171e-14,NOTuniformproof. EarlierC1v1notcanonical;replayplumbingfailureskept.
No acceptedmotion/newvideo. Oneexistingfocusedjointpathregression1testOK after
mainclassifierfinalvalidation;newbehaviorrealmeasurement/replay. Notcompletion.

Measurement:rig_realism/artifacts/realism/piano_tangent_landing_20261016_iteration40_followup_v3/
Replay:sameprefix iteration40_followup_replay_v3/
Constructive:rig_realism/artifacts/realism/piano_thumb_compensation_20261016_iteration40_followup_v2/
Constructivereplay:sameprefix iteration40_followup_replay_v4/
API:rig_realism/lab/HAND_TANGENT_LANDING_API.md
Report:reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-40-followup.md
Next:freebothendpointjets,exactdepressedkeysurfacenormaltangency,brakingreserve,
heldcheckpoints;onlythenC2fit. Orjointlychangeentrypose/rotationandfullregrade.


## Iteration 41 — free-entry/tangential constructive progress; between-sample guard

13proposals,6nestedfamilies:freeentry+onsetjets/heldbraking;midapproach+short
ramp;freepadXYwithconstantwristXY;freeY/switchtime;whole-spanaccelerationhull.
ActualpadYkeylever+productderivatives;fixedrotation/otherdigits,no threshold,
score/window/permission changes. First8failposition/acc. Tangential removes
artificialXYZcompensation;free-switching2looksampledkinematicallysafeBUTexact
rationalreplayfindsbetween-sampleaccelerationfailures(one-200.4157255rad/s²).
Newtwo-levelBernsteinaccelerationsearchhull199.5underunchanged200limit cures
this for1finalproposal:96thumbspanposition/speed/accpredicatescertified,
134rationalcells,0unresolved. NOTwholemotionpass:serializedjoinroundoff max
acc~2.092e-12,notexactC2;wristalltime/contact/otherdigits/exteriorsplicesunproved.
Finalsampleddepth.80001-.93021,wrist14.99m/s²,entrygap.499mm;22nativecollision
sites. Independent75digitmechanicalbedthumbbone2:u1margins-.556153mm(midheld),
-.751292mm(endbrake),alreadyincluding.5mmenvironmentallowance. Uppermovingkey
pointchecksdoNOTfindthese:fixedbedmustbeseparateconstraint. FinalREJECTED.
Canonicalreplay13rows763live/blobbindings0source/arithmeticmismatches,
1032jointsubgrades2008rationalcells,all13independentlyrejected. 1existingfocused
jointpathregressionOKafterfirstedit;newbehaviormeasuredthroughactualreplay.
Jev3directionadvisories,notproof. Reviewseattimedout,noverdictcounted.
No promoted motion/new claimed video. Loop open. Next:bothupper+bedheldconstraints,
thenexactsharedjetserialization,nonlinearcontinuouswrist/contact/exteriorsplices.
Canonical:rig_realism/artifacts/realism/piano_free_entry_all_independent_20261016_iteration41_v1.json
Final:rig_realism/artifacts/realism/piano_enclosed_entry_20261016_iteration41_v1/
API:rig_realism/lab/HAND_FREE_ENTRY_API.md
Report:reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-41.md


## Iteration 42 — native envelope constraints; nonlinear wrist sample trap

Added opt-in thumb native section/upper/bed vector constraints and coupled
wrist/bed interval covering. Limits, geometry, timing and production unchanged.
Coarse native98sites clear +96alltime thumb joint subgrades still REJECTED:
75digit independent replay wrist15.00789194693044>15 between generation sites.
Dense continuation native386sites clear;96joint checks certified/128 rational
regions;41688scalar parity bindings max2.78e-17m. Selected wrist probe maximum
14.9910145048167m/s²; allowance-inclusive bed point margin5.565µm, not robustness.
New coupled nonlinear interval cover511cells/span: all4unresolved;1004certified
leaves/40unresolved, no covering point witness. Independent partition audit exact
coverage1 each span;60selected point replays,840containments,142bindings,0mismatch.
Serialized join acceleration defect1.06e-12 remains nonzero; no exactC2 claim.
14.85wristtarget ablation rejected (joint acceleration200.3617 and bed-4.21µm).
One pre-existing native_joint_path focused regression OK; no performance admitted.
Next: preserve section-minus-pad dependency and centered wrist bounds, not more
sampling/relaxed gates. Upper/ownership/interhand/fullscore remain ungraded.
Report: reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-42.md
API: rig_realism/lab/HAND_COMPOSITE_ENVELOPE_API.md
Primary dense bundle: rig_realism/artifacts/realism/piano_dense_envelope_20261016_iteration42_v1
Cover/audit: .../piano_dense_envelope_cover_20261016_iteration42_v1.json and
.../piano_dense_envelope_cover_audit_20261016_iteration42_v1.json.


## Iteration 43 — complete local continuous wrist/thumb-bed subgrades

Dependency-preserving shared FK cancels section-minus-pad distal origins, and
order-four physical-time outward Taylor jets intersect natural bounds with
centered second-order derivative enclosures. Saved motion/limits unchanged.
New research-only modules: `interval_taylor.py`, `interval_centered_thumb.py`;
runner `lab/piano_centered_cover_replay.py`; scope `lab/HAND_CENTERED_THUMB_API.md`.

Final dense-candidate cover `piano_centered_cover_20261016_iteration43_v2.json`:
all four spans certified for wrist speed/acceleration plus twelve mechanical-bed
section predicates, **426 evaluated regions / 215 certified leaves / 0 unresolved**.
Old natural cover on same coefficients: 2,044 regions and 40 unresolved leaves.
Certified minimum residual margins: wrist acceleration ~0.000422758 m/s²;
thumb mechanical-bed ~2.728190 µm with unchanged native allowances.
Independent 75-digit spot replay: four exact covering partitions, 60 sites,
840 margin containments, 169 source-binding checks, zero mismatches. Not a second
full continuous proof. Negative-control coarse proposal still fails spans 0/2;
independent rational point replay at 15/32 and 39/64 confirms absolute wrist
acceleration ~15.003681944 and ~15.002373365 m/s² > unchanged 15 m/s² limit.

Runner v2 rejects undeclared overrides, enforces full finite span correspondence,
binds current runtime dependencies/configuration and explicitly reports three
stale historical protocol hashes rather than treating them as passes. Current
runtime/protocol parameters are the scope, not historical code recreation.
Existing focused source-join/jerk regression: Ran 1 test; OK. Final result check
asserted complete covers, exact audited partitions, 840/zero audit counts, two
independent negative witnesses, and 74 current result-binding checks.

Result summary: `rig_realism/artifacts/realism/piano_centered_summary_20261016_iteration43_v1.json`.
Report: `reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-43.md`.
No production hook/admission or error-free playing claim. Next: continuous moving
upper-key/contact-permission boundary with explicit policy splits. Exact joins,
held ownership, other digits, full mesh/self/interhand, force, sound, and grace/jerk
remain separate missing gates. Jev advisory used; measurements above authoritative.


## Iteration 45 — mandatory evidence review; operator one-minute delivery

Mandatory reports29–43 evidence audit reconciled against31 primary artifacts;
new lab/piano_review_gate.py records exact saved-cover partitions, active hashes,
grade scopes and minute export, NOT fresh geometry recertification. Final
EVIDENCE_REVIEW_V2.json:32activecover+4audit+5result hashes match. Historical
inventory correction:86claimrows/85uniquefiles(all85match),1duplicate. Three
local historical protocol hashes drift; minute older-source binding11/12match,
blockout/piano.py changed. Saved minute animation/camera/notes/video/audit bind.

Literal target:43ms local total=30ms approach+13ms held; original98.684ms held
leaves85.684ms unconstructed/ungraded by this four-span result.96thumbpredicates
are NOT whole-hand kin. Dense joint rational cells128(vs134 earlier rejected
candidate); centered426eval/215leaves/0U remain restricted wrist+thumbbed proof.
Original60s baseline104/234physicalonsets=130misses; sourceholds1416/5539
=4123noncontactnote-frames;530incompatible same-fingerholdframes;386self-hand
and6interhandframes proxyoverlap>3mm. Separate1411/5435onset-startedhold
population is not contradiction. All older rejection/unknown results preserved.

Operator review:labelled existing continuous minute, NOT fresh solved motion or
localcertificateintegration. Full decode clean,60s1280x72024fps1440frames,
originalaudio packet hash unchanged; soundtrack not simulated-contact sound.
Clip/score/framecodes retained. Video presented;4frame source review supports
visibility only. Finalcopy visualreview403weeklyquota;contactsheetprovided,
finalbannerapprovalpending. Firstbackgroundexport1212failedshellpipefailbefore
encode;1213explicitbash actualexport. NoncanonicalEVIDENCE_REVIEW.json has
pre-correction duration arithmetic;V2canonical. Firstgate86unique-file assertion
failed,dedup correction explicit. One existing focusedjointpath regressionOK;
EVIDENCE_REVIEW_PASS+AUDIT_DELIVERY_CHECK_PASS recorded,notloopacceptance.

Canonical:rig_realism/artifacts/realism/piano_review_20261016_iteration45_v1/
Video:PIANO_REVIEW_60S.mp4; result:EVIDENCE_REVIEW_V2.json;
annex:AUDIT_PRIMARY_BINDINGS.json; visual:VISUAL_REVIEW.json.
API:rig_realism/lab/HAND_REVIEW_GATE_API.md
Report:reports/research-8a2a18da4e033b73b41ee5fe5d914f8b-45.md
No productionpromotion,threshold/window/geometrychange or errorfreeclaim.
Next:remaining85.684msheld+upperkey/contactpermissions+exactjoins;correct
holdownership before smoothing wholeminute;otherdigits/fullmesh/dynamics/sound
and calibratedgrace unresolved. No boundacceptance;loopopen.
