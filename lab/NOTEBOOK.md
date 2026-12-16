# Piano-hand lab notebook

## Coordinated contact follow-up — identical skin, different key replay (2026-10-13)

New report `references/coordinated_contact_20261014/RESULT.md`, primary-science
reading/excerpts alongside it. Artifacts `artifacts/realism/coordinated_free_20261014`.
Original bass1666/pitch44/little finger retained. Actual fixed-root/wrist static
repair48→0 left crossings, independent depth.939667; residual.000119mm instrument
roundoff remains under the original10µm gate. Right-hand47 crossings persist.

Seven native original-duty continuation poses clear, yet full native/quarter
replay passes17/25 because linearly blended key depths are not contact-compatible.
Recomputing only owned bass44 depth from the identical moving skin passes25/25;
independent Blender selected failure midpoints64.5/65.5/67.5 now3/3 pass,
maximum.000243mm roundoff and0 self crossings. No changed finger geometry or
ownership, note/time omission, contact-threshold relaxation or pedal substitution.
This is kinematic task fulfillment, not force or continuous/natural acceptance.

Distinct C2 serialized thumb–middle path: geometry0→32/57, zero paired key
penetration regressions, but2 self-pair regression sites; fixed bass0/57.
56/57 original commands cannot satisfy existing held-depth/agreement gate.
Same-eight-channel numerical speed+180.03%, jerk−94.99%; interpolation-only
control explains why jerk reduction is not naturalness. Distal-material speed
+9.83%, jerk−14.16% on declared separate grid. Source joins6/6 fail and direct
local insertion increases20-joint RMS speed29.332→118.867deg/s. Preferred
thumb-anchored inward turn still absent, not concealed by more wrist roll.

Review: actual matched mini-viz, silent4× mini-motion, same-skin measurement plot,
fresh4s calibrated Chopin diagnostic (96Hz contact sampling,24fps display,
original audio280–284s). Chopin/full-suite review edit explicitly retains saved
37.3%-larger archive after new measured prologue; not full-suite correction.
Movie full AV decode/site hash receipts distinguish publication from acceptance.
Existing `HAND_SCALE=.7284 python -m unittest tests.test_rig_motion`:3 tests OK,
pre-existing unclosed-file ResourceWarnings. Research physical gates above are
separate; no production or perfect-playing promotion. Earlier evidence unchanged.

## Iteration 15 — mandatory evidence audit and whole-path attribution (2026-10-13)

No new solve, repertoire redraw, render benchmark, submission or deployment in
this checkpoint. Existing results reconciled before further solver investment.
Earlier iteration reports/artifacts remain unchanged.

Primary new report: `lab/references/evidence_checkpoint_15_20261013/RESULT.md`.
Replay tool: `lab/evidence_checkpoint_15.py --check` (evidence consistency ONLY).
Final primary checkpoint:
`artifacts/realism/evidence_checkpoint_15_20261013/final_v4/CHECKPOINT.json`.
47 scoped claim assertions, zero mismatch; 505 pinned immutable-artifact pairs
match, zero changed/missing; 46 source-hash pairs changed across 16 live paths
(explicit source-version limitation, not corrupted observations). Pair counts
are not independent biomechanical samples; unpinned historical files not certified.

New verifiable diagnosis from unchanged exported native poses, 84 frames/24Hz:
prior +2.5% jerk increase differentiated ONE left-middle abduction DOF, not all
joints. All 40 angular channels now measured: peak joint jerk remains
24479.653532 rad/s^3; RMS 1397.921744 -> 1397.944251 (+0.001610%). Dominant
unchanged right middle abduction, frames80..83, reverses +12 to -12 rad/s in
one step. Velocity-only chronological bounds cannot certify acceleration/jerk;
this observation does NOT prove the speed limiter caused the reversal.

Left corrected native and independent-midpoint action reports each include two
samples without eligible duties, plus one failed eligible C48 thumb hold.
Therefore action denominator is 0/1 with 2 ineligible, not 3 failed actuations.
Clearance gain 3/3 native and 18/18 interior remains genuine, not actuation.
Czerny33 verifies both LEFT transfer arms failing; right parity != right action.

Literal remaining debt: right C2 projected16/41 sites fail; left C2 loses two
holds and5/25 sites fail; original release path has9/15 failed internal sites
and6/6 failed boundary sites. Frozen transfer failures retained, no easy redraw.
Pending interior-window result reconciled: 17/21 total clear but native3/6,
lost holds and12 self pairs; cannot trade native support for smoother interior.

Photographs: corrected Brée Fig1(print2/PDF14), Fig3(print4/PDF16) beside prior
matched-camera normal-scale statics; scale/crop/figure hashes pinned. New
annotated panel and finite-key schematic are audit graphics, NOT new playing:
`artifacts/realism/evidence_checkpoint_15_20261013/final_v4/visual_v2/reference_and_diagnosis_panel.png`.
Static photographs/manuscript prose are qualitative; numerical 2deg offset,
engineering thresholds, force and comfort are not inferred from them. Uniform
.7284 is retained recorded calibration; palm/finger ratios not separately fit.

Existing entry-point check: `python -m unittest tests.test_rig_motion`, 3 tests
OK, existing unclosed-file ResourceWarnings disclosed. Does not certify motion
acceptance. Final audit replay is separate evidence-integrity checking, no
physical performance benchmark. No controller defaults promoted.

Next scientific intervention: restore finite-key approach + original source
ownership/hold/release, jointly solve all necessary idle/active DOFs over full
both-hand context with source joins; eliminate dominant native reversal under
matched effort before any new smoothing claim. Keep failed Clementi/Czerny as
regressions; then freeze a next validation draw without tune/redraw. None of
full-score, continuous/interhand safety or human comfort is accepted.

## 2026-10-12: carried working formation, not return-to-rest — matched Debussy loop

Operator observation: middle fingers reset to a generic home/centre posture
between notes and lift/extend too far; compact Debussy figures sometimes recruit
both hands and crowd. Trace confirmed `finger_tip()` releases to `home_tip`, the
idle planner fans out `EXT_OUT/EXT_FWD/EXT_UP`, and a thumb/rest comfort prior can
undo the current working formation. Ordered ownership also prioritizes staff
labels even for compact keys.

New controls remain **opt-in**, not promoted: `FINGER_CONTINUITY` caps the planned
pre-strike lift at 4 mm, releases over the current key to 3 mm clearance, carries
last working pads in the moving hand frame, disables idle fan-out/thumb docking,
and references previous free/releasing joint posture instead of the rest prior.
Those are engineering target bounds, not physiological calibration, force/action
validation or a guarantee on the solved skin. `COMPACT_HANDS` is a soft one-hand
recruitment preference for <=5 keys within 115 mm; it never changes held ownership
or source note fields and does not establish anatomical/physical playability.

Three regressions in the existing composure/hand-order suites were confirmed red
before implementation. **54 current targeted tests passed** (33 piano*, 21
hand-order/key-action), with recorded code/log hashes. The prior complete 195-test
gate applies to the earlier checkpoint, not a newly rerun full gate here.

Three matched full-score-prepared 48.9–52.4 s Debussy solves, scale 1, 24 Hz,
original music/audio and unchanged per-frame solver budgets:

| Condition | Onsets | Original-gate proxy coverage | R middle local vertical travel | L middle local vertical travel | Proxy interhand overlap frames | Sampled actual skin depth |
|---|---:|---:|---:|---:|---:|---:|
| Baseline reset | 9/9 | 72.27% | 130.23 mm | 42.22 mm | 55 | 4.24 mm |
| Carry formation | 9/9 | 87.85% | 93.30 mm | 56.38 mm | 18 | 2.75 mm |
| Carry + compact ownership | 8/9 | 62.31% | 158.16 mm | 99.32 mm | 6 | 4.83 mm |

Carry-only retains identical events, fingering and hand ownership. Right middle
local vertical travel falls 28.35%; left middle local travel and the finger-crossing
proxy regress. **Compact ownership is rejected:** fewer overlap-proxy frames do
not excuse a lost attack, lower hold coverage, larger digit travel, or visibly
raised/splayed/folded fingers. Sparse rendered inspection favours carry-only but
cannot certify naturalness. Every treatment fails actual production skin versus
instrument at both selected frames (0, 28). This audit excludes actual self/
interhand/body and continuous paths. No mechanical energy was measured.

Frozen evidence: `lab/realism_results/finger_formation_20261012.json`;
`artifacts/realism/formation_comparison.mp4` (42 unchanged actual poses, 12 Hz,
original 3.5 s soundtrack excerpt, complete decode verified);
`artifacts/realism/finger_continuity_tests.log` and test receipt. The same existing
lab chart/table and whole-suite rough cut now consume this evidence; no new chart
IDs or fabricated experiment rows. Blender review is a Video Sequencer timeline;
`latest_start_pose.blend` is a separate editable **static** 3D pose, not a complete
keyed performance. Other full-suite sections remain archived failures.

**Next loop:** carry-only is a candidate baseline, not production adoption.
Constrain solved wrist-local travel/contact/self surfaces jointly, with bounded
release and feasible initial skin. Replace local compact-group penalty with
phrase/hold-aware ownership plus a feasible idle-hand parking/transport path;
accept only when all original attacks and holds survive, actual geometry improves,
and the unused hand does not remain in the working hand's way. Preserve the two
unison-voice source-accounting uncertainty and never shorten music to fit.


## 2026-10-11: explicit physical key holds, source unisons and rejected releases

The two lost performed records are exact original pitch61 unisons across the
two score tracks, with independently jittered performed onsets 15–18 ms apart.
Parser evidence verifies all 2,046 suite note-ons are channel0. Experimental
groups retain both source voices under one physical action; every timing,
velocity and endpoint difference remains visible. Two shared-strike hypotheses
yield 2,044 physical proposals representing all 2,046 source voices. This is
many-to-one accounting, not proof that the jittered soundtrack's two impulses
were physically played. Original notes and synthesized audio stay unchanged.

The optional key-plan API separates source gates from proposed holds. Strict
slicing preserves nearby repeats; repair/reuse/reach stages retain requested
ends; long holds remain targets after eight seconds. Overlapping requests are
reported rather than silently shortened. Conditional proposals require ideal
uninterrupted recovered binary sustain and a nearby estimated up for every
voice. They remain hypotheses, not observed key releases or checkpoint offset
ground truth. Defaults remain legacy. Eight new tests pass; all184 pass in
39.452s. Default prepared motion inputs match f544969 in four passages.

Three full-score conditions solve performed318.9–322.9s,24Hz,size1,seed0,
96visible+48physical warmup poses and unchanged E36 per-frame budgets. Original
gate support is77/1114 (6.91%) current,229/1114 (20.56%) conservative,
246/1114 (22.08%) conditional. Key-depth onset checks are18/27,13/27,13/27;
each has one censored observation window. Proposed assigned holds use different
denominators:67/101,229/1114,246/840. Whole-score same-finger interval conflicts
are177/1510/1312; this passage has0/108/53. All144 sampled anatomical/joint-speed,
root order and exact arm checks remain diagnostic, not nonlinear clearance.

The conditional hypothesis cuts104 requests. Including two unison extensions,
its106 changed source endpoints keep the old sampler damping parameter for17
and change it for89. No waveform equivalence or soundtrack replacement occurs.
Legacy-to-conservative bundles unison grouping, strict slicing/hold persistence
and long-held selection. Conservative-to-conditional changes release-policy
input; full-score ownership/fingering recompute. Equal per-frame budgets do
not imply equal work.

Native graph `piano-physical-key-plan` fails after two verifier rejections,
654s, four answered attempts, episode `d38aaf9085b5ee3b119e1c7901d5a8a976d89039b625678ba16ce23857ae6f8c`.
The driver reports unverified performed-offset meaning/clock alignment as its
objection. Numerical mapping reproduces source bytes/notes; that does not
establish physical or acoustic offset semantics. Retain the failed graph and
its substantive response; no rerun or research approval is claimed. The
conditional arm remains a diagnostic unsupported-offset hypothesis and is
blocked for adoption, with zero physically validated releases.

Nine independent production Blender level2 surfaces include first warmup and
visible90/91 in each condition, both quad diagonals, instrument/self/interhand
checks and finite assigned distal support. Every initial state fails. New
holds worsen folding/support/penetration; the conditional visible91 reaches
9.8523mm left-hand key penetration. No full geometry or controller adoption.
Wider matched grayscale framing retains the unchanged numerical poses and
original soundtrack in a four-second comparison. Initial cropped-camera
video/source/metadata and the initial metadata-only control mismatch remain
archived. The complete6:34 preview stays first on the band site.

Next: feasible actual-skin initialization, playable source-preserving action
and wrist/contact trajectories, restrained idle form, verified key/foot/force
mechanics and nonlinear full-body/costume clearance. Drummer is unchanged;
all twelve stress patterns remain rejected. The complete realism goal is active.

## 2026-10-11: recovered pedal estimates and explicit source/action lineage

**Progress audit.** The previous turn sealed/published the orientation study
and pushed `e260fc4`. The present turn recovers new authoritative source
evidence and implements musical-state provenance. Keep the entire natural
piano/drummer/body/costume, music, geometry, forces and continuous-time goal.

The cached raw model transcription contains 947 notes and 282 CC64 events.
Archived fit data keeps 940 notes; all match the raw file. The note-only
export lost the controllers. Rebuilding Chopin and full suite reproduces
both original MIDI byte hashes exactly. The source recording/model and old
scripts are hashed; small source MIDI/fit/scripts are copied before relying
on temporary paths. No new inference or model download was needed.

**Recovered domain:** performed 166.9051358508–389.6952746902 seconds. All
282 events remain accounted: 280 mapped inside, the preceding event carries
initial value127, and the final up event remains outside. End state is still
down; no artificial release is inserted. Mapping records crop, fitted bar
ticks, excerpt offset, suite ticks and shared performance time map. The new
timing receipt explicitly records per-note jitter/clamping separately.
Estimated controls are not measured feet, half pedal, or unique key releases.
Primary target-processing code supports pedal extension by default; exact
checkpoint training settings remain unverified.

**Lineage implemented.** Every performed attack has one immutable source ID.
Ownership/slicing/fingering repair/finger reuse/reach release are traced.
The original 2,046 events produce 2,044 proposals: IDs828 and943, both pitch61
at120.562371s/128.519255s, disappear in onset slicing. They are explicitly
missing, not assumed played. The source/physical-action distinction does not
reschedule these attacks or relax their score acceptance. Rolls now copy
source IDs/touch/lift instead of losing those attributes.

1,478 unique proposed holds are shortened. Stages cut523 in fingering repair,
1,083 in finger reuse and572 in reach release; some notes are cut at multiple
stages. Estimated pedal covers391 uninterrupted, fails394, leaves693 unknown
outside its domain. Native review recommended separate mechanisms; a joint
classification of estimated pedal coverage and audio damping is retained.
The previous synthesized soundtrack uses the old automatic bass-reset sampler
without downbeats, verified from its archived render command. Of proposed
cuts,475 keep its damping parameter and1,003 change it. No waveform/real-piano
equivalence is claimed and no soundtrack is replaced.

**Controls/tests.** All legacy full-score fingering, events, ownership and body
centre reproduce the frozen baseline. All preexisting prepared fields/body
spring states match the prior committed controller in three windows (144,
144,96 internal frames). An initial comparison loader failed because archive
location changed its relative asset context; preserve failure and restore the
original module context without editing its source bytes. This is prepared
input equivalence, not a fresh skin/continuous-motion acceptance. Eleven new
tests pass; all176 rig tests pass in39.248s. No core changes during recovery.
Default motion/scoring/holds/pedals are unchanged.

**Native method graph.** Preserve sandbox DNS failure. Escalated native graph
`piano-key-action-semantics` completes2/2 in696s, four traces including retry,
episode `ca346188adbe9bc612fa033132ff6cbca2cea0d4c5f95ddc2bd18a489ee2f09a`.
Only completion metadata and an undisclosed output handle were returned; the
CLI final proposal independently reviews the supplied brief. No inspected
reviewer consensus or empirical rig pass is claimed. Graph receipt, final
answer and the complete source/action records are retained.

**Next physical work.** Repair attack omission, then use explicitly justified
key-release/pedal intervals to plan complete wrist/finger contact. Neither
original long gates nor currently shortened proposals are physical ground
truth. Two omitted attacks still fail, pitch20 remains outside the keyboard,
all prior sampled skin folds/clipping remain, and initialization is infeasible.
Actual foot/key action, forces and positive/continuous skin/body/costume
clearance must precede any realistic performance acceptance. Drummer remains
unchanged and its twelve stress patterns remain rejected.

The band site retains the complete6:34 preview first, followed by new source/
action chart and failures. It explains that the preserved soundtrack is the
original synthesized suite audio rather than the reference Levy recording.

## 2026-10-11: absolute wrist history, physical initialization and score semantics

**Authoritative continuation.** The preceding turn verified the published
whole-suite preview and pushed checkpoint `9efb221`; it did not establish
realism. Continue from the actual worktree and retain the full piano/drummer,
music, body/costume, force/action and continuous geometry objective.

**Implemented experimental factors.** Record actual wrist rotations as
chronological history and transport them into each changing solver reference.
Keep same-frame reconciliation seeds separate. Fit absolute rotations using
geodesic data error and differences of spatial angular increments; replace
the forearm asin alias with a forward/backward-aware direction chart. Both
flags remain off. The SO(3) factor bundles transport and filtering, so no
primitive attribution is claimed. There is no new hard wrist speed limit.

Strict initial checks exposed the exported rest matrix's fixed ~1e-6 stretch.
Three variants terminated; only the unmatched legacy worker was cancelled.
All failures, initial source/protocol hashes and passing tests are preserved.
Explicit polar representation now retains the original right stretch in FK/
skin matrices, validates a shared metric and rejects larger/variable affine
deformation. Eight new tests pass; all 165 tests pass in 39.477 seconds.

**Frozen four-treatment result.** Same original 2,046-note ledger, full-score
plan, 48 physical prelude +96 visible poses, performed 282.9–286.9 s, 24 Hz,
size1, seed0, maximum E36 budgets, unchanged notched solids/production LBS.
Free-control/wrist-carry off. The legacy visible/prelude frames reproduce the
previous warm source exactly; every current controller input hash still matches.

| Treatment | Onsets /20 | Original-gate coverage | Max proper wrist rad/s R / L | Runtime seconds |
|---|---:|---:|---:|---:|
| Legacy |15|19.2453%|4.883 / 7.381|800.5|
| Absolute history + SO(3) |16|19.2453%|3.284 / 2.912|801.1|
| Forearm direction |16|19.2453%|5.302 / 5.509|817.3|
| Both |15|18.8679%|4.585 / 3.186|829.2|

All internal joint samples retain the12rad/s bound and anatomy; arms remain
exact and roots/MCP centres ordered. No backward-facing samples occur in any
144-pose history, so synthetic reversal tests do not explain these folds.
Visible angular-acceleration RMS R/L falls14.969/31.728→6.549/15.526 with
the bundled SO(3) treatment. Inactive-middle composure does not improve in
the common observation set; visibly raised/flared/clawed digits persist.

**Twelve independent actual skins.** Production Blender level2, CPU parity,
both quad diagonals, actual instrument/self/interhand and assigned-distal
support: first physical warmup pose and matched visible47/48 for every cell.
No sampled interhand crossings. L depths at playing instants: legacy
2.967/4.388mm, SO(3)1.882/.761mm, forearm1.200/2.283mm, both.643/0mm.
Combined L self pairs fall449/435→17/19 at47, but first-pose L penetration
worsens1.419→5.928mm; R also penetrates1.123mm and has160/171 self pairs.
SO(3) adds1.872mm R initial clipping and loses the strongly active L-thumb58
finite support at47. Every treatment starts infeasible and retains folds.
All new cells fail musical/actual-surface nonregression. None adopted.

**Math/work limits.** Exact lateral-direction flexion chart handling remains
pending; no exported pose enters it (minimum denominator.926). Axial twist,
principal-log tie domains, full warmup/skin trajectories and nonlinear CCD
remain unresolved. Fit receipt nfev counts exclude uninstrumented numerical
Jacobian probes; no equal-computation efficiency claim. Four offline fits
report30 total nfev for SO(3),31 for combined; all report convergence.

**Source interpretation changes the next action.** Raw and performed MIDI
reach22 distinct simultaneous pitches; performed gates exceed ten for42.398s.
There are no CC64 or other controller events. Repository README identifies
Chopin as an audio transcription with no pedal data. These offsets are not
verified physical key-release times. Preserve the entire gate ledger/audio
and every attack while recovering/authored physical key actions and damper
sustain separately. Do not silently shorten notes or score only surviving
assignments. Original theme pitch20 still lacks a key. Full detail is in
`SCORE_SEMANTICS_FINDING.md` and the raw/performed transition evidence.

**Native research and review media.** The first five-role graph failed after
review rejection and synthesis-retry deadline905s (3/5 done), episode
`afe71322a6a338fb50a2bee5d803e084156ffe16988bfe82fb505b8c647b63eb`.
Retain it and the sandbox DNS failure. A standalone synthesis/reviewer
recovery completed2/2 (four traces including retry),894s, episode
`76be11a8e88d06e059fbb0acb5db4801fb72c130ab4ae80bc972ca3a02454bfa`.
Only completion metadata is exposed; the final CLI answer independently
reviews the supplied brief. It is not an exposed reviewer approval, 5/5
original success or empirical approval. Fresh grayscale4s 2×2 comparison,
1024×576/12Hz, original audio,
SHA256`48640c808f2fdeab2c8e6636f2d27f38856f145330452b5e851dd11b5df7e6af`;
four fixed-view witnesses and standalone six-second internal traces reviewed.
The whole6:34 preview remains mixed archived/current-minute motion. Drummer
stress, body/costume, original physical music, forces and all geometry remain
unfinished. Next priority: feasible initialization and actual contact/skin
coupled with a verified key-action/damper interpretation, then whole-piece
continuous solving and conservative full-scene validation.

## 2026-10-11: coherent score, physical prelude and whole-suite review

**Actual controller change.** Add compile/preparation/solve APIs. Complete-score
fingering and fixed body placement are optional; the chronological solver and
arm track can execute 48 prelude frames before exposing the requested passage.
All warmup poses are retained. Render windows select already solved frames;
checked rejoining recovers identical poses, keys, body and original timestamps.
Legacy compilation and no physical warmup remain experimental controls.
Original touch/lift survive time scaling. Empty order audits have no verdict;
nonfinite root-x positions cannot pass. All 157 tests pass in 39.922 seconds.

**Frozen full-budget 282.9–286.9 s trial.** Same original ledger, size 1, seed 0,
24 Hz, maximum E36 per-frame budgets and notched geometry. Four CPU runs have
unchanged fingerprints. Warmup adds work; per-frame maximum budgets are equal,
not total computation. Full-score preparation also changes fingering, body
placement and context, so the legacy→coherent comparison has combined causes.

| Treatment | Onsets /20 | Original held coverage | Max joint rad/s | Runtime seconds |
|---|---:|---:|---:|---:|
| Independent 2 s windows |16|20.75%|34.773|544.5|
| One 4 s full-score plan |16|18.87%|12.000|542.4|
| Plan + actual 2 s prelude |15|19.25%|12.000|804.1|
| Prelude + quiet digits/wrist carry |15|50.19%|12.000|929.6|

The old join's right-wrist jump drops 94.932→1.255 mm with a single plan.
One-plan visible and warmup-plus-visible samples retain the 12 rad/s joint
bound; all treatments retain root/MCP centre order and exact arm lengths.
At the identical common inactive-middle observations (R96, L59), prelude→
composed rest-PIP RMS errors fall R11.62→6.04°, L30.86→25.27°. These are soft
reference descriptors, not naturalness or muscle-force validation. Scheduling
still shortens/misses original held events: 21 changes versus 14 composed.

**Independent actual skin.** Eight production Blender level-2 LBS snapshots,
frames 47/48, both quad diagonals and CPU parity. No interhand crossings at
those instants. Left instrument depth: independent 5.642/5.994 mm, coherent
2.813/2.542 mm, prelude 2.967/4.388 mm, composed 5.809/5.840 mm. All have self
folds; composed frame47 has 497/453 left-hand triangle crossings. Its right
hand also penetrates 0.333 mm. Thus better held-key diagnostics trade against
actual surface failures. No treatment is accepted or adopted by default.
Every actual warmup surface remains unverified, with no initialization claim.

**Native research.** Five-node graph completed, episode
`e085d72d3a37db6ce0f96f39477b8a15ea4495c39b2ac99789d6579273fe42b7`.
Its methodological PASS requires additional same-plan midpoint reset and
controller-without-warmup controls for attribution; both are pending. SO(3)
transport/filtering and explicit wrist velocity bounds remain outstanding.
Original ledger pitch20 at 37.196–39.941 s is outside the present 88-key
instrument; retained and reported, not silently omitted from compilation.

**Whole-suite view requested.** The old v19 “full” cut omits 0–39.9 s. Restore
an archived opening whose 128 notes match pitches, times, releases and tracks;
93 velocity values differ (maximum 6), so its motion is not a matched current
controller run. Render that opening at 512×288/12 Hz on CPU. Use the existing
v19 main performance and full original 393.680 s audio, with final posture
held during audio decay. Insert the completed wrist-order minute at its
original 239.9–299.9 s position. The 6:34 review cut labels updated versus
archived sections and retains controller/camera cuts and all seven internal
minute join failures. It is not a full continuous physical solve. A first
opening view was rejected because the mannequin head obscured one hand;
the rerender hides the body. Sources and rejected view are preserved.

**Remaining full objective.** Actual positive-distance/containment, articulated
nonlinear CCD, original physical music/pedal semantics, stable contacts and
forces/action, natural form, complete body/costume and all drummer failures.
Continuation and quiet digits help locally but do not meet that objective.

## 2026-10-11: no-crossing ownership and wrist planning

**Requirement and hypothesis.** The user's minute contains unwanted hand
crossing. Its saved roots invert in five intervals at playback 47.917–52.917 s:
40/720 samples, 3.333 seconds, worst R−L gap −251.803 mm. Original v19 part 17
has a lone right-hand bass note at 293.193 s; the learned reference attracts
that otherwise idle hand throughout the earlier rest. Window-dependent staff
splitting is a second instability. Persistent held-note ownership, restrained
first-note anticipation and hard bimanual root bounds should remove these
inversions while retaining all original events, dimensions and budgets.

**Change.** `NO_HAND_CROSS` is on by default in this isolated test branch.
Allocate the full performed score before extracting a window. An event keeps
its hand until its original release; new notes use an ordered register cut.
Retain all 2,046 events and report 318 redistributions and 610 conservative
capacity/span conflicts; zero held-register inversions over every score
transition. The initial learned approach begins 350 ms before the first note,
rather than several seconds early. Whole-hand solves have hard root-x bounds.
After smoothing, project both wrist roots into their ordered halfspace and
exact physical arm workspaces before solving fingers. Minimum root gap is
60 mm. This is a style/planning constraint, not a skin or force certificate.
Other curl/wrist-carry switches remain off in this matched experiment.

**Matched result.** Complete-budget 287–295-second stress runs, size 1, 24 Hz,
same E36 settings, original note ledger and frozen input/code hashes:

| Policy | Crossed samples | Minimum root gap | Onsets | Original held-key coverage |
|---|---:|---:|---:|---:|
| Legacy |72/192|−31.526 mm|21/31|18.55%|
| Ordered |0/192|166.605 mm|27/31|45.70%|

Both retain exact arm lengths and the 12 rad/s joint-speed bound. Matched
ordered maximum wrist speed falls 1.310→0.711 m/s. This is a measured speed,
not a newly enforced wrist-velocity cap. No onset windows are censored.

**Fresh minute and limitation.** Eight independently solved 7.5-second chunks,
239.9–299.9 s, unaltered poses, original size 1 and audio: zero inversions in
1,440 samples; minimum wrist gap 97.897 mm. Mean long-finger MCP heads also
remain ordered, minimum gap 59.516 mm; these are skeleton landmarks. Exact
arm-length error is floating-point noise, 1.11e−13 mm. However all seven
chunk joins exceed the joint-speed gate, maximum 40.366 rad/s; one wrist
jumps 111.643 mm at a join. Onsets 250/283, held-key coverage 45.67%. The older
minute reports 263/283 and 50.83%, but differs in controller/bounds/chunking
and is not a causal matched baseline. Full rendered motion is not accepted.

**Actual skin.** Five independent production Blender level-2 snapshots,
both quad diagonals and CPU parity below 0.0012 mm. Ordered stress and closest
minute samples have no interhand surface intersections. Legacy stress frame
72 has 238/229 interhand pairs across the two quad diagonals. Self folds and
instrument/key-support failures remain. Ordered stress frame 36 has 117 self pairs and R penetration 0.186 mm;
frame 72 has 61 self pairs and R/L penetration 0.285/0.340 mm. The fresh
minute's closest-hands frame 1079 has 392 L self pairs and L penetration
6.533 mm (1,831 instrument triangle intersections). No complete geometry,
positive-clearance, body/costume, force or continuous-time acceptance.

**Reviewable artifacts.** Fresh grayscale minute, 768×432/12 fps/720 frames,
and matched eight-second comparison, 1536×432/12 fps/96 frames, original audio,
full decode checks and manual fixed-view samples. `hand_order_20261011.json`
retains every controller outcome, original ledger metrics, join failures,
actual surfaces, visual notes and input hashes. 150 tests pass. A report-only
NumPy boolean serialization failure was fixed without changing any solved
pose; its failed protocol log is retained. Next: one persistent whole-piece
plan/state to eliminate chunk resets, with full skin/contact constraints and
restrained free posture. The no-crossing gate is not full rig realism.

## 2026-10-11: wrist-carried curl and isolated reach, all four outcomes retained

**Hypothesis.** Unused digits should stay gently curled and controlled near
the keys; a solo stretch should be carried by the wrist before lateral finger
bending. The old controller deliberately lifted, lengthened and fanned idle
digits on an under-damped spring, and considered the first chord release to
free the hand. Implemented two independent opt-in factors in the actual
controller: FK rest targets with critically damped preparation and phase-faded
free posture gain; isolated lateral wrist alignment with all-slice held-note
tracking and removal of reach-based early release. Original score, dimensions,
joint bounds, arm lengths and 12 rad/s joint speed cap retained.

**Experiment.** Four complete-controller runs on the same performed Knights
Suite 247–253-second passage, 24 Hz, hand scale 0.7284, unchanged E36 budgets.
Identical input/code fingerprints verified after all runs. Every original
note is retained in a separate ledger; existing fingering/event truncations
are exposed rather than counted against the modified schedule.

| Controller | Onsets (key ≥50% within 250 ms) | Original held-key sample coverage | Shortened/missing scheduled holds | R unused-middle rest deviation RMS |
|---|---:|---:|---:|---:|
| Baseline |32/38|42.52%|28|63.00°|
| Free control |33/38|40.13%|28|8.17°|
| Wrist carry |28/38|48.73%|20|15.58°|
| Both |29/38|50.00%|20|8.04°|

The unused-middle comparison uses the same 98 R/109 L inactive frames in all
four runs. L deviation is 9.70→5.49° for baseline→both. On identical strongly
active isolated-note frames (18 R, 8 L), mean horizontal pad excursion from
the relaxed pad at the achieved wrist falls 17.28→4.20 mm R and 12.21→8.65 mm L.
These are limited kinematic measurements, not muscle/force validation.
No joint-bound or speed-cap violations; maximum arm-length error is floating
point noise (1.11e-13 mm). The velocity cap is an engineering bound and does
not by itself establish natural movement. Pad control-point spacing is also
reported separately from actual skin clearance.

**Independent surface result.** Eight actual Blender level 2 snapshots,
unchanged LBS weights/deformation, verified CPU/topology parity, both quad
diagonals at identical frames 48/108. Self-crossing pairs: baseline 212/456,
free 68/477, wrist 135/568, both 69/526. Both introduces L instrument penetration
3.427 mm at frame 48 and retains R 4.110 mm/L 1.283 mm at 108. None accepted.
Improved free posture can coexist with worse playing-pose folds and note
onset regression. Complete trajectory/body/costume, positive clearance,
containment and continuous collision checks remain open.

**Conclusion.** The user's composure correction has a measurable effect on
achieved digits and isolated reach. It does not yet produce acceptable
playing. Keep both switches off by default; next work must couple held-note
support and wrist planning with the actual-surface constraints. Do not
promote the better curl as a complete rig fix.

141 tests pass (38.923 s). Native research graph completed all five roles,
episode 39148ff9245c48bc6f6163abb5db398e44caa098622ecb837c933f05ff1f4db8,
methodology-only PASS. Retained sandbox DNS failure and successful approved
rerun. Full results: `lab/realism_results/composure_20261011.json`; protocol:
`lab/COMPOSURE_PROTOCOL.md`. Fresh six-second grayscale side-by-side render,
1536×432 at 12 fps, audio matched to identical performed notes, 72 frames,
complete decode validated, SHA256
deb8b3f95b5ee37ed2d43669dd4f3018c70bc9e60c2f6a039f416f0c9c2f4ac6.
Three visual checkpoints per controller reviewed. Existing band site now
contains this comparison, all outcomes, the older 60-second performance and
the unchanged drummer diagnostics. Busy drummer stress patterns remain 0/12
within their proxy scope; no new drummer fix is claimed in this experiment.

**Question.** Can a rigged pianist's hand, driven only by a score (MIDI), play every note of a real piano suite
(Clair de Lune -> Rachmaninoff Op. 3/2 bars 35-61 -> Chopin Nocturne in C# minor, complete; 350 s, ~1,900 notes)
with every key going down under the finger that plays it (100% key sync), while moving like a pianist: straight-ish
wrists, no shake, no finger tremor, joints inside human range, a real-size hand?

**Why it matters.** The animation is the motion plate for MiniMax-H3 (ControlNet + plate lock): whatever the plate's
fingers do, the rendered knight does. A missed key or a twitching finger is visible in the final film.

## Overnight summary (2026-10-10, 00:30-08:15)

**Hands (whole suite, 1,918 notes, key at least half down within 0.25 s):** 82.2% (E05) -> **95.5% (E29)**, motion
unchanged (wrist deviation ~11.5 deg, shake ~1.55 mm, finger tremor 0.31 -> 0.35).
- Contact (H4): press height weighted like position (E20 87.5), a verify-and-repair finger pass (E24 93.2), 3 mm
  press overshoot (E23 93.0); together E26 94.7. Shallow presses 226 -> 25.
- Reach (H5): an over-wide chord gives its inner note to the other hand when it can take it (E29 95.5). Roll
  staggering adds nothing (E31). Remaining: ~57 sideways (four-octave chords, fast leaps), 25 shallow, 5 short.
- Real-size hand (H2): 74.6 -> 90.5% (E30) with the same fixes; Debussy at **100%**; its gap is Rachmaninoff octaves
  (84%) -> E32/E33 (anatomical thumb/pinky spread, open-hand planning) running.
- Ragdoll-first (H1) refuted early (E10): loosening constraints made the hand wander off its keys.

**H3 (leg K, single shot kh111 + one check on ov125):** the render follows the Blender hands only when the ControlNet
input carries per-finger geometry. Chrome plates, pinned frames, plate strength, lockstep anchors and attention (KV)
pulls on the 32 identified reference-reading heads all left the hands drifting (hand_r 0.12-0.19). ref2va ignores the
ControlNet entirely. **Recipe that works (K22, confirmed on ov125 as K23):** grey plate + gauntlet/vambrace geometry
added to the Blender hand (joint rings, cuff, forearm bands) + canny of its normal pass as the control + the
chrome-knight prompt: steel gauntlets that move with the plate (motion agreement vs the armour geometry 0.95 / 0.92).
Videos: band site, lab section.

## Metrics (blockout/eval_suite.py, lab/run.py)

| metric | definition |
|---|---|
| key sync | % of notes whose key goes >= 50% down within 0.25 s of its onset (key depth follows the solved fingertip pad) |
| miss kinds | *unfingered*: no finger assigned (e.g. > 5 notes for one hand); *sideways*: pad off the key across it; *short*: pad off the key along it (in front of a black key); *shallow*: on the key, pressed < 50% |
| wrist deviation | angle between the forearm (elbow -> wrist) and the hand (wrist -> knuckle centre), median and p95, degrees |
| wrist shake | rms of the wrist path minus its Savitzky-Golay (9 frames) smoothing, mm |
| finger tremor | joint reversals > 2 deg on consecutive frames, per joint-second |
| anatomy | joint-frames outside the anatomical range table, per minute |

Protocol: the suite is cut into 10 s windows (39.9-390.5 s), each solved independently with 2 s of pre-roll, notes
counted by onset in [start, start+10); windows run in parallel on toymaker (12 slots), sparky (18), turbo (28).
Every experiment = one row in `results.csv`, its windows in `runs/<id>/`, its definition in `experiments.json`.

## Hypothesis legs

- **H0 baseline**: the current rig, oversized MPFB hand (24.3 cm).
- **H1 ragdoll-first**: loosen every motion constraint until key sync is ~100% (a ragdoll wrist that goes wherever the
  fingers need it), then *reverse into it*: re-introduce smoothness, the wrist joint, the hand size, one at a time,
  keeping 100%. Finds the frontier between accuracy and natural motion and which constraint costs what.
- **H2 data-driven hand**: a real-size hand (FürElise median 17.7 cm) driven by models learned from 15 concert pianists
  (wrist placement per finger/black key, ballistic travel, later fingering).
- **H3 constraint ablations**: remove one component at a time from the best rig to measure its contribution.

## Pre-lab history (2026-10-09, 10 s test windows, not whole-suite; for context)

| step | Rach bars 35-61 | Rach agitato | wrist dev median | note |
|---|---|---|---|---|
| v16 (whole-hand per-frame solve) | 98.4 | 82.8 | 17-32 deg | wrist shake 7.6-21 mm, finger stalls ~400 per 10 s |
| v17 wrist-led (smoothed wrist, split finger solve) | 96.7 | 81.0 | 3-6 | shake 1-2 mm, stalls < 10 |
| v17C (FürElise calibration, ragdoll ease, torso lean/turn) | 95.1 | 75.9 | 31-47 | elbow lift bent the wrist |
| elbow aligned to hand, capsule torso | 80.3 | 71.6 | 15-16 | |
| torso hitbox fix (shoulders were inside it) | 88.5 | 73.3 | 7-8 | big hand |
| same, real-size hand + FürElise wrist model | 82.0 | 64.7 | 8-13 | |

Calibration source: FürElise (Wang et al., SIGGRAPH Asia 2024; CC BY-NC 4.0), 151 pieces / 15 pianists, 420k
hand-frames, 329k fingered strikes; held out: Clair de Lune (81), Chopin Nocturne Op. 27/2 (32).

## Experiments

(Each entry: hypothesis -> change -> result -> conclusion. Numbers are whole-suite unless stated.)

### E00 (H0 baseline): 81.9% whole suite
Big hand, all fixes as of 23:00, strike bands 12 mm toward the key fronts. Debussy 74.5, Rach 74.4, Chopin 90.7.
Misses 330: shallow 206 (finger on the key, pressed < 50%), sideways 99, unfingered 24 (> 5 notes per hand), short 1.
Wrist deviation 11.9 deg median, shake 1.6 mm, tremor 0.34. The whole-suite Debussy is much harder than the one
10 s window used during development (100% there). **Conclusion:** shallow presses are the largest error class.

### E01 (H2): real-size hand: 75.0%
Debussy 90.8 (+16 vs E00), Rach 57.8 (-17), Chopin 89.8. Sideways misses 99 -> 175, shallow 206 -> 260.
**Conclusion:** a pianist-sized hand helps the lyrical music and hurts the octave/chord-heavy Rachmaninoff: the
planner/fingering does not yet use a small hand the way pianists do (they reach octaves; ours land 13-21 mm short).

### E10 (H1): ragdoll ceiling: 76.4% -- hypothesis refuted
Every motion constraint loosened (no wrist smoothing, no wrist joint term, 10 cm ease on a weak spring, no finger
smoothing). Sideways misses 175 -> 291, shake 9.8 mm, tremor 1.67 (5-7x). **Conclusion:** the misses are not caused
by the motion constraints holding the hand back; loosening makes the hand wander off its keys. The error sits in
where the fingers are aimed (targets, fingering) and in the per-finger solve. The H1 "reverse" ladder (E11-E15) is
still run to map the frontier, but the route to 100% is the targets/fingering (H4) and the real-size reach (H2).

### Knuckle depth (side test, 3 windows, not whole-suite)
Our knuckles sat 3.8-4.7 cm into the keys vs the pianists' 0.7 cm (FürElise playing median): the wrist model's
depth offsets were not scaled to the hand's size. Scaled: Chopin window knuckles 4.3 -> 0.8 cm; key sync per window
-4 / +2 / -12 (2 of 16 notes) points. Whole-suite measurement: E04.

### Protocol incident (00:16-00:55): E02 and E20 discarded
Two queue chains ran concurrently and a code change (fingering every note) landed mid-run: local windows used the
new code, remote windows the old. Both runs were stopped and deleted. Rule from here: one queue chain; code changes
only between runs (remotes sync at run start, local windows import per window).

### Code changes before E05
- Every note fingered: `playable()` used to drop notes of chords wider than a hand or with more than five keys
  (they sounded in the audio, no finger pressed them); now such chords are played as rolled sub-chords in onset
  order, doubled keys (both staves on one key) are struck once, and a chord too wide for any block fingering still
  gets the least-bad stretch. All 2,046 suite notes now have a finger (was 2,021).
- Wrist model depth offsets scale with the hand (knuckles ~0.7 cm into the keys like the pianists).

## Leg K: H3 internals (making the render match the Blender plate)

**Problem.** Structure lock (Fun ControlNet Union 2.0 on plate edges + plate in the video stream) fixed the camera
and the hand placement, but the look went generic and the hands are not the Blender hands. Effort per frame is not
the lever: 60 steps vs 20 (same seed) and a 0.5-strength refinement pass changed nothing measurable.

**Metric (h3_tools/motionmatch.py).** Blender renders an exact hand mask (`--pass mask`); inside it: edge-structure
correlation plate vs render (hand_r) and dense optical-flow agreement (flow_cos, flow_err). The earlier whole-frame
plate correlation (0.7+) was carried by the keyboard: inside the hands the renders score hand_r 0.05-0.27.

| render (shot kh111, 124 f, 1280x704) | hand_r | flow_cos | flow_err |
|---|---|---|---|
| r1: fl2va + canny + plate 0.88 (candy-cane sleeves) | 0.27 | 0.82 | 0.69 |
| jazz3: + chrome/jazz prompt | 0.09 | 0.75 | 0.74 |
| q60: jazz3 at 60 steps | 0.09 | 0.76 | 0.73 |
| refine: q60 re-run at strength 0.5 | 0.05 | 0.73 | 0.76 |
| r2/r3: ref2va bass-knight reference (+ plate) | 0.09 / 0.17 | 0.62 / 0.67 | 0.85 / 0.79 |

**Hypotheses.** K-a: the control lacks finger information (grey fingers on grey: few edges inside the hand) ->
controls that resolve each finger (normal-shaded pass edges, depth). K-b: appearance and geometry live in different
heads; a KV pull toward the reference look on the appearance heads gives the look without moving the geometry
(custom_nodes ks_h3_attn.py: KSH3AttnProbe, KSH3RefPull). K-c: plates in target materials need less strength.

### E05 (H0, new baseline): 82.2% (+0.3 vs E00)
Every note fingered + knuckle-depth scaling, big hand. Unfingered 24 -> 0, but those notes now mostly miss as
sideways (99 -> 113) or shallow (206 -> 226): fingering a rolled tenth does not by itself put a finger on its key in
time. Debussy 74.5, Rach 74.2, Chopin 90.6; wrist dev 11.5 deg, shake 1.5 mm, tremor 0.31. **Conclusion:** the
structural class is gone; the remaining errors are contact (shallow) and reach (sideways), the targets of H4 and H2.

### K1 (K-a): control from the normal-shaded pass: hand_r 0.09 -> 0.42, look lost
Same prompt/seed/plate as q60; the canny control is taken from Blender's normal-shaded pass (every finger has its own
shading, so its own edges) instead of the grey beauty pass. Inside the hand mask: hand_r 0.42 (q60 0.09, best before
0.27), flow_cos 0.85 (0.76), flow_err 0.67 (0.73); whole frame r 0.83, no shifts. But the gauntlets became bare human
hands (lab/plots/k1cmp.jpg: plate | q60 | K1). **Conclusion:** K-a supported: the plate geometry reaches the render only
when the control resolves the fingers. The dense per-finger edges now pin a *hand*, and the model fills it with its
prior (skin); the chrome look must be pulled in separately (K-b: KV pull toward a chrome reference on the
appearance heads, K-c: chrome-material plates) while keeping this control.

### E06 (H2): real-size hand on the E05 code: 74.6% (E05 82.2)
Debussy 91.8 (+17.3 vs E05), Rach 58.1 (-16.1), Chopin 88.6 (-2.0); sideways 201, shallow 271, short 15. Wrist dev
10.6 deg, shake 1.5 mm, tremor 0.26 (smoother than the big hand). **Conclusion:** replicates E01 on the new code: the
small hand is the better pianist in the lyrical music and fails the chords/octaves. The Rachmaninoff losses are reach
(sideways) and contact (shallow) under stretch; H2 needs reach (a wider span model / wrist that rotates into octaves)
before it can pass the big hand. Note: E06's local windows ran after the default-off PRESS_OVERSHOOT/REPAIR_ITERS
switches landed (identical code path at their defaults; checked).

### K2 (K-a): depth-pass control: chrome kept, hands lost (hand_r -0.01)
Depth control instead of edges: the gauntlets stay chrome (lab/plots/k2cmp.jpg: plate | K1 | K2) but the hands do not
follow the plate (hand_r -0.01, flow_cos 0.66, frame r 0.65, first second r 0.49). **Conclusion:** depth is too coarse to
pin fingers and leaves the model free (look kept); dense finger edges pin the hand and take the look. Geometry and
appearance trade against each other through the control; K6 (normal edges 0.6 + depth) and K7 (normal edges + chrome
references) test whether both can be held at once.

### Pilot (one window, Rach 119.9-129.9 s, big hand, E05 code): contact switches
| variant | key sync | sideways | shallow | short | finger tremor (L,R) |
|---|---|---|---|---|---|
| E05 settings | 120/146 (82.2%) | 18 | 8 | 0 | 0.99, 1.13 |
| REPAIR_ITERS 2 | 129/146 (88.4%) | 12 | 4 | 1 | 1.28, 1.25 |
| PRESS_OVERSHOOT 3 mm | 125/146 (85.6%) | 16 | 4 | 1 | 1.00, 1.11 |
| hard press mask [20,1,20] | 128/146 (87.7%) | 14 | 0 | 4 | 2.13, 1.97 |
Shallow misses in E05 are mostly late arrivals (half have the key not moving at all, pad a median 2 mm above it), so
repair (boost the finger's press around the onset) fits the failure. The hard mask fixes depth but doubles tremor.
Whole-suite runs queued ahead of the ablation ladder: E25 (repair + overshoot), E24, E23, E22.

### K3: attention probe (ref2va, bass-knight reference, canny + plate; 13 blocks x 56 heads x steps 0/4/8/12)
Video queries put on average 0.3-5% of their attention on the reference image, but a few heads specialise:
block 12 head 8 0.79 (stable over steps), block 8 head 32 0.40, block 4 head 13 0.49 -> 0.13 (early steps only), block
16 head 55 0.46 -> 0.23, block 24 head 35 0.35. Reference reading lives in blocks 4-24; from block 28 on it is < 0.13
everywhere, while text reading peaks late (block 44: 0.83 on one head). lab/plots/k3_probe.png, raw lab/k3_probe.json.
**Conclusion (K-b):** appearance transfer from the reference runs through ~25 identifiable heads in the first half of
the network, so a pull can be targeted at them only (rather than all heads, which would also drag the geometry).
Queued: K8/K9 = K7 (chrome refs + normal-pass control) + KV pull x4 / x8 on the heads with reference mass >= 0.12 in
blocks 4-36 (24 heads).

### E20 (H4 contact): press height weighted like position: 87.5% (+5.3 vs E05)
Hypothesis: shallow misses come from the press target weighting height (1.5) half as much as across-key position (3).
Change: PRESS_AXES [3,1,1.5] -> [3,1,3] (black [3,3,3]). Result: Debussy 84.7 (+10.2), Rach 82.0 (+7.8), Chopin 93.0
(+2.4); shallow 226 -> 127, sideways 113 -> 107, short 6; wrist dev 11.6 deg, shake 1.56 mm, tremor 0.33 (E05 0.31).
**Conclusion:** supported, and nearly free in motion quality: the finger solve was trading depth for comfort.
(Clean re-run of the E20 discarded in the protocol incident.) E23/E24 re-based on E20 before they started; E25 (repair +
overshoot) was already running on E05 weights and stays as defined.

### K4 (lit review: control weight 0.8): hand_r 0.07
Beauty-pass canny at strength 0.8 instead of 1.0 (q60 settings otherwise): hand_r 0.07 (q60 0.09), flow_cos 0.69, frame
r 0.71. **Conclusion:** lowering the weight of a control that carries no finger detail loosens everything and gains
nothing; the lever is what the control contains (K1), not its weight.

### E25 (H4 contact): repair loop + 3 mm overshoot (E05 weights): 92.3% (+10.2 vs E05)
Hypothesis: shallow misses are late arrivals and stops at the key bed; verify-and-repair (re-solve the fingers with a
missed note's press x4 around its onset, 2 passes) plus aiming 3 mm below the bed recovers them. Result: Debussy 82.7,
Rach 90.5 (+16.3), Chopin 95.2; shallow 226 -> 65, sideways 113 -> 77; wrist dev 11.5 deg, shake 1.55 mm, tremor 0.35
(+0.04); 33 min vs 29. **Conclusion:** supported; the largest single gain so far, at almost no motion cost. Queued
next (after E24 = E20 + repair): E26 = E20 weights + repair + overshoot (stack), E27 = 4 repair passes, E28 = E26
with the real-size hand; then the remaining contact singles and the ablation ladder.

### K5 (K-c/lit review: role refs): chrome references + beauty canny: chrome yes, hands no (hand_r 0.07)
ref2va with three chrome-gauntlet reference images at ref_image_size=max, beauty-pass canny, plate 0.88. The gauntlets
are chrome (lab/plots/k5cmp.jpg: plate | K1 | K5) but the hands do not follow the plate (hand_r 0.07, flow_cos 0.72,
frame r 0.69; one reframe at f6). **Conclusion:** the references deliver the look, the beauty canny cannot deliver the
fingers: same split as K2. K7 (these references + the normal-pass control of K1) is the direct test of both at once.

### K6 (K-a): normal-pass canny 0.6 + depth (two ControlNet patches): hand_r 0.41, still skin
hand_r 0.41, flow_cos 0.80, frame r 0.83: geometry as good as K1 at 60% edge weight, but the hands are still bare skin
(lab/plots/k6cmp.jpg: plate | K1 | K6). **Conclusion:** depth adds nothing to the look; the per-finger edges alone decide
both the match and the "human hand" reading. The look has to come from the reference side (K7-K9).

### K7: chrome references + normal-pass control: identical to K5 -> ref2va ignores the ControlNet
K7 differs from K5 only in the control video (normal-pass vs beauty canny) and scores the same to two decimals
(hand_r 0.07, frame r 0.69, the same worst frame). The two videos differ by 1.4/255 mean luma (max 7). The Fun
ControlNet patch is wired correctly for the ref2va layout (control rows go to the target video tokens, reference rows
get zero), so with the ref2va checkpoint the control's residual is effectively drowned out: **in ref2va mode there is no
structure lock at all**; every ref2va hand result so far (r2, r3, K3, K5, K7) was the model's own hands.
**Consequence:** K8/K9 (KV pull on ref2va) cancelled (K8 interrupted on the GPU). The look must come in through the
fl2va (t2v/i2v) model, where the control works (K1: hand_r 0.42):
- K-c "pixel setup": Blender renders the plate in the target materials (`--pass chrome`: Cycles, mirror-chrome hands
  and forearms, glossy black piano, warm low light; lab/plots/kh111_chrome_f0.png), same camera and poses as the plate
  and control.
- K10 = K1 with the chrome plate in the video stream; K11 = K10 + the chrome frame 0 pinned as first frame;
  K12 = K11 with the attention probe (which heads read the pinned frame -> targets for a KV pull in fl2va).

### E24 (H4 contact): E20 weights + repair loop: 93.2% (new best)
Debussy 88.8, Rach 92.3, Chopin 94.6; shallow 41 (E20 127), sideways 83, short 6; wrist dev 11.6 deg, shake 1.56 mm,
tremor 0.37 (E20 0.33). 60 min (the toymaker share ran beside the chrome-plate Cycles render). **Conclusion:** repair
is the main lever (E20 -> E24 +5.7); with shallow nearly solved, **sideways (83) is now the largest class**: the pad is
beside its key, which repair (a stronger pull on the same target) cannot fix when the target or the reach is wrong.
Next (after E26-E28): a sideways study -- per-miss geometry (finger, interval to the neighbouring notes, hand span at
the onset) to separate fingering errors from reach limits.

### K10 (K-c pixel setup): K1 + the chrome-material plate: chrome gauntlets, hands drift (hand_r 0.09)
Same as K1 except the plate in the video stream is Blender's chrome pass. The render is armoured chrome gauntlets
(lab/plots/k10cmp.jpg: chrome plate | K1 | K10) but hand_r falls 0.42 -> 0.09 (flow_cos 0.81, frame r 0.75): with the
same control, the plate's pixels decide whether H3 reads "hand" (skin, follows the edges) or "gauntlet" (its own
armour prior, shape not held). **Conclusion:** the plate at 0.8% weight sets the *category*, the control sets the
*shape* only when the category is a hand. Next: K11 (chrome first frame pinned), K12 (probe: which heads read it).

### Sideways study, part 1 (E24): what the 83 sideways misses are
66/83 on black keys; |dx| median 35 mm (25% under 20 mm, 30 over 60 mm); Chopin 47, Rach 30, Debussy 6; the error points
inward (R pinky lands toward the thumb, R index/thumb toward the pinky): the fingers fall short of the span the
fingering asks for, often in fast wide figures (e.g. 190.22 s R4 on G#5 then 190.27 s R1 on D#4: 17 semitones in 50 ms).
Pilot (2 Chopin windows): easing the wrist smoothing for leaps (LEAP_V 1.2 m/s) gains 1 note of 71 and adds shake
(+0.1-0.8 mm): not the lever. A per-miss diagnosis (impossible as fingered / fingering choice / hand assignment /
held-note conflict / black-key aim) is running as an agent; report -> lab/lit/sideways_diagnosis.md.

### K11: K10 + the chrome frame 0 pinned as first frame: chrome and half the geometry back (hand_r 0.18)
hand_r 0.09 -> 0.18, flow_cos 0.83, flow_err 0.67 (= K1), frame r 0.72; warm amber cafe light. The hands read as
liquid-chrome hands shaped like the plate's (lab/plots/k11cmp.jpg: chrome plate | K10 | K11) rather than K10's
armour of its own shape. **Conclusion:** a pinned frame in the target look is the first input that moves both axes at
once (look kept, geometry up). Still well under K1's 0.42; next, holding the chrome plate harder (K13 strength 0.70,
K14 lockstep anchors) and the K12 probe for the heads that read the pinned frame.

### E26 (H4 contact): E20 weights + repair + overshoot: 94.7% (new best)
Debussy 92.9, Rach 94.3, Chopin 95.4; misses 101: sideways 71, shallow 24, short 6; wrist dev 11.4 deg, shake 1.56
mm, tremor 0.35. **Conclusion:** the three contact changes stack (E05 82.2 -> E20 87.5 -> E24 93.2 -> E26 94.7) with
no motion cost; shallow is nearly gone (226 -> 24). The remaining 5% is 70% sideways: reach/fingering, not contact.
E27 (4 repair passes) and E28 (real-size hand) run next; the sideways diagnosis decides the following leg.

### K12: probe of the fl2va model with the pinned chrome frame
The heads that read the pinned first frame ("cond") sit where ref2va's reference heads sit: blocks 4-24 (block 4 h4
0.38, h12 0.24, h13 0.21; block 8 h2/h44/h35/h46 ~0.2; block 24 h27/h35 0.2), several the same head indices as in
ref2va (shared base model). Text reading is late again (block 16 h17 0.92, block 44 h38 0.90). lab/plots/k12_probe.png.
Queued: K15 = K11 + KV pull x4 toward the pinned frame on the 32 heads with cond mass >= 0.10; K16 = x6 only on
steps 6-19 (the early steps that set geometry left alone).

### K13: chrome plate held harder (video strength 0.88 -> 0.70): hand_r 0.19, flow_cos 0.85
Articulated chrome gauntlets (plates, knuckle joints) shaped like the plate's hands; hand_r 0.19 (K10 0.09, K11 0.18),
flow_cos 0.85 (= K1), frame r 0.73. But the plate's environment now comes through: the Blender chrome pass lit a beige
studio, not a dark cafe (lab/plots/k13cmp.jpg: chrome plate | K11 | K13). **Conclusion:** plate strength is a usable
geometry lever once the plate is in the target look; the plate must then be the *whole* target look (dark smoky
room, amber practicals), not only the hands. Next: darker cafe environment in `--pass chrome`, then K13 + K11's pinned
frame.

### K14: K10 + lockstep anchors (every 3rd latent frame held at 0.6, others 0.88): hand_r 0.15
Articulated gauntlets, frame r 0.77 (best of the chrome runs), hand_r 0.15, flow_cos 0.83 (lab/plots/k14cmp.jpg:
chrome plate | K13 | K14). **Conclusion:** anchors hold the scene (frame r) better than a uniform 0.70 but the hands
slightly less (0.15 vs 0.19); uniform plate strength is the better hand lever. Both inherit the bright plate backdrop:
the v2 dark-cafe plate (K17/K18) is the fix.

### E27 (H4 contact): E26 with 4 repair passes: 94.9% (+0.2), 50 min (+50%)
Debussy 92.9, Rach 94.7, Chopin 95.4; sideways 70, shallow 22, short 5; motion unchanged. **Conclusion:** repair
saturates at 2 passes; the remainder is not a contact problem. E26's 2 passes stay the default for the stack.

### Sideways study, part 2: agent diagnosis (lab/lit/sideways_diagnosis.md) and a spread pilot
Of E24's 83 sideways misses (rules in order): 32 physically impossible as planned (sub-chords of an over-wide chord
start at the same instant, or leaps > 1.5 m/s; 14 of them with the other hand within reach), 13 octave chords that the
rig's finger layout (HOME spread 120 mm vs 165 mm octave) cannot open to, 9 fingering choice, 4 hand assignment, 4
held key pinning the hand, 13 black-key aim (mostly octave voicings again), 8 unexplained (likely hand-hand avoidance).
New switches (branch ks-wrist-dev, default off): ROLL_STAGGER (a rolled sub-chord starts when the hand can get there,
travel / 1.5 m/s, at most 0.20 s late; note copies, scoring keeps the score's onsets) and REACH_SPLIT (an over-wide
chord gives its inner-edge note to the other hand when that hand can take it; moves 11 suite notes, several of them
known misses).
Spread pilot (4 Rach windows, E26 settings, RIG_LIMITS pinky 35 deg / thumb CMC 45 deg vs 25/30): 408 -> 414 of 432
(94.4 -> 95.8%), sideways 18 -> 14, but joint-frames outside the QA anatomy table 2663 -> 4177 (+57%; the table caps
finger 2-5 abduction at 25 deg). **Conclusion:** reach helps but the pinky part is not free; next pilot opens the thumb
only (not in the 2-5 check; CMC abduction ~45 deg is anatomical) plus pinky 30.

### K15: K11 + KV pull x4 toward the pinned chrome frame on its 32 reading heads: no effect (hand_r 0.17)
Visually and by every metric K15 = K11 (hand_r 0.17 vs 0.18, flow_cos 0.82, frame r 0.72; lab/plots/k15cmp.jpg).
**Conclusion:** the pinned frame already delivers its look in full through those heads; boosting them changes nothing,
neither the look nor the geometry. The binding constraint is the plate (category + backdrop), not how strongly the
model reads its conditioning. K16 (x6, late steps) will confirm; the v2 dark-cafe plate (K17/K18) is the main bet.

### K16: K11 + KV pull x6 on steps 6-19 only: confirms K15 (hand_r 0.19, mean pixel change 3.3/255 vs K11)
**Conclusion (leg K-b closed for now):** attention re-weighting toward conditioning is not the lever on this shot:
the model already uses the conditioning it gets; what it gets (plate content, control content) decides the result.

### E28 (H2): contact stack (E26) on the real-size hand: 89.7% (E06 74.6, +15.1); Debussy 100%
Debussy **100.0** (first section at 100%), Rach 84.2, Chopin 93.9; sideways 152, shallow 28, short 18; wrist dev
10.4 deg (big hand 11.4), shake 1.55 mm, tremor 0.33. **Conclusion:** the contact fixes lift the pianist-sized hand by
15 points and make it the better hand for lyrical music; it now fails only on reach (sideways is 76% of its misses,
concentrated in the Rachmaninoff chords/octaves): exactly the classes the sideways switches target (REACH_SPLIT,
ROLL_STAGGER, thumb-led spread). The real-size hand is the one to take to 100%.

### K17: dark-cafe chrome plate (v2) at 0.70 + its frame 0 pinned: the plate's look, hand_r 0.13
The render takes on the v2 plate's look (dark room, black piano, liquid-chrome hands; lab/plots/k17cmp.jpg: v2 plate |
K13 | K17), flow_cos 0.86 (best so far), but hand_r 0.13 (K13 0.19) and frame r 0.70. **Conclusion:** across K10-K17
the chrome runs sit at hand_r 0.13-0.19 whatever the plate strength, anchors, pinned frame or attention pull; only a
skin-hand reading (K1/K6) follows the finger edges (0.41-0.42). A smooth chrome hand is read as a single blob whose
fingers H3 re-draws. Hypothesis K-d: give the plate *gauntlet geometry* (segmented finger plates, knuckle rings, a
cuff) so that the control edges describe a gauntlet's fingers, not a hand's, and the "gauntlet" reading inherits the
edges the way the "hand" reading does.
K-d setup: `blender_piano.py --gauntlet` adds a ring at every finger joint and a wrist cuff, bone-parented (they follow
the solved pose exactly), radius from the skinned mesh around each bone (lab/plots/gauntlet_pass.jpg). Queued: K20 =
K1 (grey plate, the only setup that pins fingers) with the canny of the *gauntlet* normal pass; K19 = K17 with the
gauntlet chrome plate, its frame 0 pinned and the gauntlet canny.

### K18: K17 at video strength 0.60: hand_r 0.12, flow_cos 0.89
Holding the v2 plate harder (0.70 -> 0.60) gives the best motion agreement so far (flow_cos 0.86 -> 0.89, flow_err
0.73 -> 0.65) but hand_r 0.13 -> 0.12 and frame r 0.70 -> 0.69: the hands move with the plate but their edge structure
is not the plate's. Still inside the chrome band; the K-d gauntlet-geometry runs (K20, K19) are next.
(Corrected entry: a first version of this entry carried wrong numbers typed before the score was read.)

### Sideways study, part 3: reach pilots (4 windows: 119.9 Rach, 189.9 and 269.9 Chopin, 379.9 ending; 247 notes; E26 settings)
| variant | key sync | sideways | other misses | shake mm | tremor | anatomy-out frames |
|---|---|---|---|---|---|---|
| E26 | 220 (89.1%) | 24 | 3 | 1.81 | 0.44 | 1125 |
| REACH_SPLIT | 226 (91.5%) | 17 | 4 | 1.73 | 0.44 | 1156 |
| REACH_SPLIT + thumb 45 / pinky 30 deg | 227 (91.9%) | 18 | 2 | 1.74 | 0.46 | 2204 |
| ROLL_STAGGER | 224 (90.7%) | 11 | 12 | 2.03 | 0.49 | 1177 |
| both | 223 (90.3%) | 11 | 13 | 1.90 | 0.49 | 1191 |
ROLL_STAGGER's 11 "unfingered" are the two four-octave Rachmaninoff chords (120.55 s: C#2-C#6, 128.5 s), missed
either way; only their label changes (the scorer looks fingers up by onset and the staggered copies have new onsets).
Capping each sub-chord's lag at its note's length changed nothing (identical per window). **Conclusion:** REACH_SPLIT is
a clean gain (+6, no motion cost); the spread mostly costs anatomy; the stagger trades reach for shake and does not add
to REACH_SPLIT. Whole-suite queue after E23 (dev branch merged between runs): E29 = E26 + REACH_SPLIT, E30 = E28 (real
hand) + REACH_SPLIT, E31 = E29 + ROLL_STAGGER; then the remaining ablations (E21, E07, E02, E22, E11-E14).

### E23 (H4 contact): E20 + 3 mm overshoot (no repair): 93.0% (+5.5 vs E20)
Debussy 92.9, Rach 91.1, Chopin 94.7; shallow 127 -> 45, sideways 82; tremor 0.32 (lower than any repair run).
**Conclusion:** overshoot alone is worth almost as much as repair alone (E24 93.2) and costs no tremor; the two
overlap (E26 = both: 94.7, +1.5 over either). Contact ladder complete: E05 82.2 -> E20 87.5 -> E23 93.0 / E24 93.2 ->
E26 94.7. Dev branch merged (REACH_SPLIT, ROLL_STAGGER, default off); E29 running.

### K20 (K-d): K1 with the gauntlet geometry's canny: steel gauntlets on the plate's hands (hand_r 0.24, frame r 0.79)
Grey plate, chrome/jazz prompt, control = canny of the normal pass with joint rings and a wrist cuff. H3 now draws
**steel gauntlets** on the hands (lab/plots/k20cmp.jpg: gauntlet chrome plate | K1 | K20), following the plate
better than any chrome run (hand_r 0.24 vs 0.13-0.19), with the best whole-frame match so far (0.79) and flow_cos 0.84.
The forearms stay skin (no geometry there). **Conclusion:** K-d supported: the *control's geometry* sets the category
(gauntlet vs hand) while still pinning the shape; the look is carried by the edges, not the plate pixels. Next: K21 =
the same with vambrace bands along the forearm (lab/plots/gauntlet_pass.jpg), K19 = full gauntlet chrome plate.

### K19: gauntlet chrome plate (0.70) + its frame 0 pinned + gauntlet canny: back to hand_r 0.12
The render takes the chrome plate's look (polished liquid chrome, dark room) and drifts (hand_r 0.12, frame r 0.70,
flow_cos 0.88; lab/plots/k19cmp.jpg: gauntlet plate | K20 | K19). Same control as K20 (0.24). **Conclusion:** a chrome
plate in the video stream costs geometry whatever the control; K20's recipe (grey plate + gauntlet-geometry control +
prompt) is the one to build on. K21 (K20 + vambrace bands) running.

### E29 (H5 reach): E26 + REACH_SPLIT: 95.5% (new best, +0.7)
Debussy 92.9, Rach 94.4, Chopin 96.8 (+1.4); sideways 71 -> 57, shallow 25, short 5; motion unchanged (wrist dev
11.6 deg, shake 1.55 mm, tremor 0.35). **Conclusion:** redistributing over-wide chords between hands removes 14
sideways misses at no motion cost; it becomes part of the default stack. Remaining 87 misses: sideways 57 (the
four-octave chords and fast leaps), shallow 25, short 5. E30 (real-size hand + REACH_SPLIT) running.

### K21 (K-d): K20 + vambrace bands: full armour on the plate's arms; the edge metric stops being fair
Steel gauntlets and banded vambraces on both arms, in the plate's positions (lab/plots/k21cmp.jpg: plate | K20 | K21,
two moments). Against the grey plate: hand_r 0.13 (K20 0.24), flow_cos 0.79, frame r 0.74. Cross-scored against the
three Blender normal passes (plain / + gauntlet / + gauntlet and vambrace) as references:
| render | vs plain: hand_r / flow_cos / flow_err | vs gauntlet | vs gauntlet+vambrace |
|---|---|---|---|
| K1 (skin) | 0.26 / 0.68 / 0.71 | 0.24 / 0.80 / 0.68 | 0.14 / 0.90 / 0.68 |
| K20 | 0.13 / 0.80 / 0.68 | 0.19 / 0.88 / 0.66 | 0.04 / 0.92 / 0.67 |
| K21 | 0.01 / 0.79 / 0.72 | 0.07 / 0.85 / 0.66 | 0.04 / **0.94 / 0.54** |
**Conclusion:** the edge-structure score (hand_r) ranks the smooth skin hand first against *every* reference,
including the armoured ones: it rewards smooth outlines and cannot rank armour detail, so it is retired as the lead
metric for armoured renders. Motion agreement against the matching geometry is fair, and there K21 is the best
render of the whole leg (flow_cos 0.94, flow_err 0.54). Next metric: a geometry-matched score (render vs the
normal pass of the same armour, silhouette IoU of the hand mask, per-finger flow).

### K22: K21 with a grey plate of the armoured geometry (plate and control agree)
Visually = K21 (lab/plots/k22cmp.jpg: armoured grey plate | K21 | K22). Against the matching geometry (gauntlet +
vambrace normal pass) flow_cos 0.95, flow_err 0.51 (K21 0.94 / 0.54), the best motion match of leg K; against the bare
grey plate hand_r 0.10, flow_cos 0.75 (expected: the plate it is scored on lacks the armour). **Conclusion:** with a
grey plate, matching the plate's geometry to the control is a small gain; the recipe (grey plate + armour geometry in
the Blender hand + its normal-pass canny + prompt) is stable. Leg K recipe for the film: K22.

### E30 (H5 reach): real-size hand + REACH_SPLIT: 90.5% (+0.8 vs E28)
Debussy 100.0, Rach 84.2 (unchanged), Chopin 95.6 (+1.7); sideways 152 -> 135; motion unchanged. **Conclusion:** the
redistribution helps the small hand in the Chopin, but its Rachmaninoff losses are octaves it cannot open to (class a2),
not hand assignment. Queued ahead of the ablations: E32 = E30 + anatomical thumb/pinky spread (CMC 45, pinky 30 deg),
E33 = E32 + home spread x1.15.

### K23: the K22 recipe on a second shot (ov125, overhead): it transfers
Full knight gauntlets with chainmail over a candle-lit cafe, hands in the plate's positions (lab/plots/k23cmp.jpg and
k23_ov125.mp4: plate | armoured grey plate | K23). Against the matching geometry: flow_cos 0.92, flow_err 0.56
(kh111 K22: 0.95 / 0.51). Whole-frame r vs the grey plate 0.60 (the cafe background replaces the grey room).
**Conclusion:** the recipe generalises across camera angles. Geometry bug seen from above: the thumb's first ring sits
on the CMC bone inside the palm and shows as a stray arc; fix: no ring on finger1-1.

### E31 (H5 reach): E29 + ROLL_STAGGER: 95.4% (-0.1): no gain
Same per section (Chopin 96.6 vs 96.8); sideways 57 -> 48 but 13 "unfingered" appear (the staggered copies of the
four-octave chords, missed either way, relabelled because the scorer matches fingers by onset); motion unchanged.
**Conclusion:** ROLL_STAGGER does not add to REACH_SPLIT on the whole suite (as in the pilot); it stays off. The
remaining misses after E29: ~57 sideways (four-octave chords, fast leaps), 25 shallow, 5 short.

### E32 (H5 reach, real-size hand): + thumb CMC 45 / pinky 30 deg abduction: 92.5% (+2.0 vs E30)
Debussy 100.0, Rach 87.1 (+2.9), Chopin 96.9 (+1.3); sideways 135 -> 97; wrist dev 10.7 deg, shake 1.59 mm, tremor
0.33; joint-frames outside the QA anatomy table 1578 -> 2977 per minute (the table caps finger 2-5 abduction at 25
deg, so the pinky at up to 30 deg counts as out). **Conclusion:** reach is the small hand's limit; opening the thumb
and pinky toward their anatomical maximum buys 38 notes. Whether 30 deg pinky abduction is acceptable is a judgement
call for the animation (pianists stretch toward it in octaves); the thumb part alone is uncontroversial. E33 (+ home
spread x1.15) next.

### E33 (H5 reach, real-size hand): E32 + home spread x1.15: 91.9% (-0.6 vs E32)
Debussy 99.0 (-1.0), Rach 86.4 (-0.7), Chopin 96.3 (-0.6); sideways 97 -> 116, shallow 24, short 16; motion and
anatomy unchanged; 49 min. **Conclusion:** planning the hand wider than its rest spacing hurts slightly; the reach gain
comes from the joint limits, not from the plan. HOME_S stays 1.0. Best real-size hand: E32 (92.5%).
(Corrected entry: the first version carried numbers typed before the results were read.)

### E21 (H4 contact): E20 + pressing pad may sink 3 mm into its own key: 88.4% (+0.9 vs E20)
Debussy 86.7, Rach 83.5, Chopin 93.2; shallow 127 -> 117, sideways 102, short 4; tremor 0.32, shake 1.59 mm.
**Conclusion:** the own-key collision holds the pad up a little (10 shallow misses), a small effect next to overshoot
(E23, -82 shallow) and repair (E24, -86); OWN_KEY_GIVE 3 mm is a candidate addition to the E29 stack.
(Run paused 09:36 for the greyscale v18 render and re-run from scratch at 09:59.)

### E07 (ablation): E05 with SPLIT_WIDE off (old playable() note dropping): 82.7% (E05 82.2)
Debussy 74.5, Rach 74.4, Chopin 91.6; unfingered 25, sideways 83 (E05 113), shallow 219, short 4.
**Conclusion:** on the E05 rig, fingering every note was slightly *negative* (-0.6): of the 25 notes it newly
fingered, few were reached, and the rolled sub-chords pulled the hand off ~30 other notes (sideways 83 -> 113).
Fingering every note is still the right policy for the film (no key goes down without a finger), but its cost should
be re-measured on the current stack: queued idea E34 = E29 with SPLIT_WIDE off.

### E02 (ablation): E06 (real-size hand, E05 code) without the FürElise wrist model: 74.9% (E06 74.6)
Debussy 93.9 (+2.1), Rach 57.4 (-0.7), Chopin 89.7 (+1.1); sideways 201 -> 174, shallow 271 -> 289; wrist dev 11.3
deg (E06 10.6), tremor 0.23 (0.26). **Conclusion:** the learned wrist placement does not raise key sync (+-0.3, within
noise); it trades a few shallow presses for sideways ones and keeps the wrist ~0.7 deg straighter. It earns its place
as a motion-naturalness term, not an accuracy term. (Measured on E05-era code; not re-measured on the E29 stack.)

### E22 (H4 contact): E05 + hard press mask (across/depth weight 3,1.5 -> 20,20; black 20,20,20): 95.3%
Debussy 96.9 (best big-hand Debussy), Rach 94.7, Chopin 95.7; sideways 59, shallow 21, short 10. But finger tremor
0.31 -> 0.66 (x2.1) and shake 1.54 -> 1.75 mm. **Conclusion:** pinning the pad hard on its key during the press is,
alone, as strong as the whole E29 stack (95.5), and costs motion quality (as the one-window pilot predicted). Queued
next, ahead of the remaining ablations: E36 = E29 + hard mask, E37 = E29 + middle mask [8,1,8].

### E11 (H1 reverse ladder 1): ragdoll + finger smoothing back on: 75.6% (E10 76.4)
Real-size hand, every wrist constraint still off, finger joint smoothing restored (current code: every note fingered).
Finger tremor 1.67 -> 0.60 (x0.36), key sync -0.8, wrist shake unchanged (10.6 mm). **Conclusion:** finger smoothing
removes most of the ragdoll's finger tremor at almost no accuracy cost; the wrist still wanders (sideways 340). The
ladder continues with E12 (wrist smoothing) and E14 (wrist joint term) after the contact runs.

### E36 (H4 contact): E29 + hard press mask: 97.0% (new best, +1.5); Debussy 100%
Debussy **100.0**, Rach 96.5, Chopin 97.1; misses 58: sideways 41, shallow 11, short 6. Tremor 0.67 (E29 0.35, x1.9),
shake 1.76 mm (1.55), wrist dev 11.3 deg. **Conclusion:** the hard mask and the E29 stack add up (E22 95.3, E29 95.5
-> 97.0): the stack fixes misses the mask leaves and vice versa. The price is finger tremor (x1.9); E37 (middle mask
[8,1,8]) measures how much of the gain survives at lower tremor. The 100% target is now 58 notes away.

### Glitch at 248-252 s (v18/v19 cut): investigation 2026-10-10 evening — NOT _close_roles
Frame read of the v19 cut confirms the visual: L hand swings off the front of the keys fully splayed (~250.4 s),
arms crossed at the forearms, and open-ended tube segments with gaps on the forearms (sleeve/cuff artifacts).
But in the performed timeline at 247-253 s: gap (xhR-xhL) never below +0.20 m, `near` = 0 everywhere,
zero role swaps. **_close_roles is exonerated for this window** — the hands never layer, so its output is inert.
Measured in-window (E36 w_249.9): keysync 53/56, no misses at 248-252; but anatomy_out = 286 — the glitch is an
anatomy/pose violation, invisible to the key-sync metric. Arm IK is exact (upper 0.290, fore 0.313 m to 1e-16),
so the tube gaps are not IK overstretch; suspects: (a) `Seg.set` orientation flip when a segment vector passes
near vertical/degenerate in `edit` view, (b) `pose_mpfb` lowerarm chain aim — mpfb forearm ends short by design
(`wr - 0.05` swallow), so a wrist yaw that exposes the cut edge shows the sleeve. L-hand xh jumps -0.154 -> -0.024
(130 mm, hand_track slice boundary) with pad span to 195 mm — check slice assignment/split for L hand there.
Next: dump `frames[j]["hands"][*]["root"]["rot"]` for j in 250-252 s (rot discontinuity = flip), and check Seg.set
for a normals/roll flip; also re-check with `--hands capsule` to separate rig from renderer.

### Probe: no rotation/position discontinuity in the animation at 248-252 s
`lab/probe_glitch_248.py` (2026-10-10 20:34): max per-frame hand-root rotation 8.4 deg (L) / 3.7 deg (R),
no wrist jump > 50 mm in the window. So the animation data itself is smooth — the glitch (crossed arms,
splayed hand off the keys, open tube ends) is introduced at the RENDER side (blender_piano.py: Seg placement /
mpfb lowerarm aim) or is an accumulation of the L-hand wander (xh -0.154 -> -0.024 jumps, 195 mm pad span)
that reads as splay at camera. Next: render the window with `--hands capsule` and `--hands mpfb` from the same
frames JSON and diff; inspect `Seg.set` roll and the mpfb `lowerarm01/02` aim when the wrist yaw is extreme.

### E37 (H4): E29 + middle press mask [8,1,8]: 96.56% (E36 96.98)
Debussy 93.9, Rach 96.3, Chopin 97.1. The middle mask keeps 97% of the hard mask's gain; check tremor column
in results.csv — if it is back near E29's 0.35, E37 is the better trade (E36's cost was tremor x1.9).
E37 trade measured: tremor does NOT come back with the middle mask — jitter 1.70 mm / tremor 0.7 stays at E36's
level (1.76 / 0.67), while keysync drops 0.4 pt (96.98 -> 96.56; Debussy 100 -> 93.9). So E36 (hard mask) stays
best: its only cost, tremor x1.9 vs E29, is identical in E37. Anatomy_out is the same 11-12/min for both —
the tremor is not what causes the 248-252 s glitch either.

### Rendered-skin contact research (2026-10-11): poses improve, motion fails

**Hypothesis:** finger-tube and vertex-only checks miss the rendered skin and
triangle crossings. Keep anatomy and engineering speed bounds fixed, and
compare clipped-point witnesses with whole-triangle constraints on the same
three adjacent frames at hand scale 1.

**Result:** accepted hand poses improve from 4/6 to 6/6; independent Blender
surface/topology parity passes within 0.0012 mm. However, 18/21 interpolated
observations at 240 Hz collide, up to 5.5905 mm. The original saved overlap,
Debussy and wide-chord probes have actual-skin instrument intersections on
77/86, 86/86 and 80/86 frames, respectively. These are different geometry
metrics from the older key-sync/tube checks and are not directly comparable.
92 unit tests pass. Drummer tip-radius and antipodal-rotation regressions are
covered, but its complete rendered body/grip trajectory is not validated.

**Conclusion:** the diagnostic pose solver cannot yet produce an approved
performance. Key 45 starts returning while its scored note is still held;
requiring its actual sustained skin support exposes a rejected numerical
failure. Free fingers also look too straight and the posture looks strained.
Coupled contact/key/wrist planning, full self/interhand/body clearance,
continuous collision checking and human form review remain necessary.
The native research graph reviewed the experiment protocol, not the rig:
its proposed 258-input paired ablation has not yet run. Full CDL/KS musical
validation and the calibrated 0.728 hand scale have not been rerun for this
skin solver. Details and source/result fingerprints: `REALISM_20261011.md`
and `realism_results/skin_contact_motion_20261011.json`.

### Held skin contact (2026-10-11): finite contact improves support; motion still fails

**Hypothesis:** bounded feasibility initialization improves restoration, and a
contact must remain on the finite exposed top, not merely near its height.
In the controlled frozen L25 pair, only the initialization budget changes;
input/source/score hashes match. The first seeded attempt failed and is retained.

**Result:** the corrected conditioned pair accepts the bounded-start candidate
and rejects the original-start candidate (5.714 mm penetration). Independent
support checks reveal that the earlier six-pose window allowed contact points
to slide off key fronts. The new finite-top gate accepts six poses and all 14
requested anchors; all exported instants independently retain required holds.
Between those instants, 18/21 observations still collide (3.3281 mm maximum),
and 10/74 required held-note observations lack support (earlier loose window:
43/74). The six-pose comparisons include conditioning/retention changes and do
not isolate footprint constraints alone. Blender parity passes within
0.001238 mm. 97 tests pass.

**Conclusion:** contact validity is stronger, but the performance remains
unacceptable. The right hand looks overcurled near the key fronts and the left
free fingers remain too straight. Bounded joint/wrist speeds do not ensure a
clear path or stable held notes. Replan contact placement and connected motion
using the human calibration; complete geometry/CCD and full CDL/KS are pending.
See `REALISM_20261011.md` and `realism_results/held_contact_20261011.json`.
# 2026-10-11: mechanical/path and drummer-grip research checkpoint

Hypothesis: coupled neighboring contact solves improve sampled feasibility;
frozen original poses may still prevent a valid path. Separately, moving piano
solids and cross-hand drummer grip capsules need full accounting.

Exploratory path: 18/21 colliding observations become four, worst depth
1.263942 mm; four required held-pitch observations remain unsupported. 64/72
local corrections pass, but the complete path is rejected with no exported
candidate. Assigned held-key commands and neighboring poses both change in
this treatment, so no single-factor causal claim follows.

Mechanical ablation: identical key configurations show up to 6.25 mm key/key
and 8.952609 mm key/keybed interference in the old rectangular model. An opt-in
notched-key/bed prototype passes these sampled checks and 63 varied stroke
configurations, with Blender parity within 0.001237 mm. It retains the old
short hinge; calibrated action/forces are still open. Shape-only hand motion
is unchanged: 18/21 collisions and 10/74 unsupported held observations.

Drummer: complete cross-hand finger/stick proxy checks retain 10/10 demo and
16/16 roll acceptance. All twelve stress patterns remain rejected, including
eight with newly recorded interhand finger collisions and seven with fingers
against the opposite stick. Retained grip has 6 mm minimum within-hand spacing.
These remain kinematic proxies; full renderer/body/cloth/shell/feet/force and
continuous-time checks are pending.

Native graph `skin-contact-trajectory` completed all five nodes and approved
the proposed experiment method (episode `276a908d…`, complete receipt in
`lab/realism_results/skin_trajectory_review_episode.json`). A matched frozen
versus movable-interior-pose experiment is currently running. Additional
movable-node solves are accounted for; no result is asserted before completion.
Numeric solver checkpoints are unvalidated and cannot be exported as passing
animations. The path gate now includes support, spacing, rigid arms, root
consistency, key travel, mechanical interference and all engineering rates.

Measured scale 0.7284 is opt-in; the existing planner intentionally defaults
to scale 1. Earlier references to a calibrated production default were
incorrect. Fresh measured-size generation remains required. Visual right-hand
form still fails. 105 tests pass in 8.612 s. Code checkpoint `9a95cec`; complete
detail in `lab/REALISM_20261011.md` and the existing band site. Goal active.

# 2026-10-12: mixed quad-choice blind spot and one local right-hand repair

Production Blender exposed three thumb folds in a historically CPU-accepted
starting pose. Exact CPU reconstruction confirms crossings between different
faces using different diagonal choices, up to 1.434 mm long. The final audit
now includes those choices while excluding incompatible alternatives of the
same quad only. Full untrimmed geometry still controls acceptance.

Eight first-phase hand solves produce no independently accepted complete
starting state. All historical snapshots are retained and reaudited into new
files. Two matched cold right-hand repairs both reject; an exploratory staged
repair passes independent production-mesh geometry, thumb support and final
movement bounds. Right-hand crossing buckets are 0/0/0 with zero instrument
triangle contacts. Preparation plus refinement costs 364.319 seconds, so no
equal-total-work claim is made.

195 tests pass. Two native method graphs complete; their PASS does not accept
empirical rigs. The left hand still fails, held pitches 56/64 are unassigned,
and the next pose, continuous path, naturalness, key/foot/force relationships,
full-body clearance and drummer stress cases remain unvalidated. No default
adoption or new complete-performance claim. Static render comparisons and
complete evidence are published on the band site, with the 6:34 progress suite
still first. Full details: `REALISM_20261012.md` and
`realism_results/skin_initialization_20261012.json`.


# Normal-size photographic-reference and independent repertoire trial (2026-10-13)

New cause found: hand_scale read the absent hand_scale key, not stored
hand_scale_measured .7284, and returned 1. Fresh generation now uses a
176.753 mm wrist-middle chain, not 242.659 mm. Disabling motion priors no
longer enlarges geometry; tagged old animation sizes stay frozen, and
untagged MPFB rendering requires explicit original HAND_SCALE. License
notice distinguishes geometry calibration from the motion-prior switch.

Periodic seeded composition challenges now have an executable consumer.
Candidate3 chose Brahms Op118 No2, raw MIDI 134.625-138.125 s, scale .7284,
84 frames, complete-score prepared. Uncued raw MIDI exposed an empty head
schedule crash; performer.style_params now handles it without changing music.
The same draw was retained and retried in both treatments.

Fixed-wrist achieved idle carry vs planned formation: matching original notes,
schedule, fingering, ownership, activation and code; wrists/rotations exactly
identical and FK residual zero. Common-idle path falls 36.7% L / 51.4% R,
but held support worsens 123/189 to 122/189; uncensored onset checks improve
19/21 to 20/21. Pitch49 loses two held observations and pitch61 one because
assigned digits slide sideways off their finite black-key tops despite the
fixed wrist. Actual level2 skin penetrates instrument at both matched frames;
worst 5.091 vs 5.245 mm. Blender parity within .001018 mm. Actual self mesh
intersections 32/315 baseline vs 24/311 carry at frames0/32; no interhand
intersection at these instants only. Joint/rate/rigid-arm diagnostics do not
accept music, skin or comfort. Carry remains opt-in and rejected for adoption.

Added modern five-camera photographic panel from the published Furelise
reconstruction figure, explicitly separated from MANO meshes and annotated
panels; checked historical handbook photos and sequence-dependent modern
kinematics remain qualitative references, not numeric limits. The saved
84-frame silent comparison video is labeled failing. L thumb CMC abduction
hits its 30deg engineering bound 36/84 vs32/84 frames: a future form issue,
not an excuse to resize again.

Pre-existing pose_io entry: 3 OK; piano_plan entry after concrete crash fix:
7 OK. All failed commands retained. Detail/provenance/result:
lab/references/normal_hand_20261013/RESULT.md and
lab/realism_results/normal_hand_20261013.{motion,sealed}.json.
Next: finite held-contact hierarchy and actual skin constraints in the
fixed-wrist digit solve before idle smoothing; then next seeded composition.
No complete-performance or loop-completion claim.


# 2026-10-13: exact contact locks fail trajectory generalization

Nine normal-size .7284 trials (84 frames/24Hz) compare planned formation,
unlocked two-stage achieved carry, and assigned-digit-locked two-stage carry.
Brahms regression retained; next seeded validation candidate6 selected Mozart
K331 movement3 at41s, and independent development draw selected Debussy at
138.309351s. No filtering/redraw. Original notes/schedule/ownership/assignment,
activation/action ledger/source hashes match; saved wrists/rotations identical.
Code remains frozen through all generation; independent FK/pads residual zero.

New finding:777 assigned primary-to-secondary checks have exact zero pad change
when locked, yet Mozart original held E52 loses10 of11 samples. At frame62 the
primary pad is y=-8.423799mm beyond the white-key front, while planned/unlocked
are positive and supported. Primary already fails; chronological state and
coupled idle geometry are not cured by same-frame locking. Brahms holds123/189
planned,126 unlocked,122 locked; Mozart94/187,94,84; Debussy33/209 in all.
Keep contact-first opt-in and rejected for default adoption. Idle path reductions
35.78-56.85% across cases do not establish comfort or compensate lost notes.

Actual production level2 skin parity passes within .001034446mm at24 hand-pair
instants: planned+locked Brahms0/13/14/32/60/83, Mozart/Debussy0/42/83. Worst
instrument penetrations5.090539/4.948759mm Brahms,4.077331/4.078565 Mozart,
3.705208/3.573489 Debussy. All audited instants have self crossings; Brahms
frame83 counts692->777. Actual distal-vertex support disagrees with proxy key
depth (locked Mozart6/7 depth>=.5 observations fail existing support gate),
which is not proof no triangle-interior contact exists. No continuous clearance.

New Matthay1905 checked thumb/arm drawings discourage a universal permanently
tucked thumb and distinguish thumb at key level from hanging below its front.
Brée real photos freshly inspected. Modern white FurElise reconstruction-overlay
video is excluded as independent finger-anatomy evidence; small camera-layout
photos insufficient for numerical fitting. References remain qualitative.

Matched failing video displayed; saved Mozart E52 footprint plot explains the
trajectory failure. Pre-existing hand_constraints6 OK; piano_composure13 OK
after respective edits. Nine generations and independent motion/skin/support
measurements exercise final experimental code. Seal reports9 trials,777 exact
local checks,24 production-surface instants; performance_accepted=false and
hierarchy_promoted=false. Support-report missing filename failure retained.

Next:finite exposed actual distal triangle/patch support across neighboring
poses, coupled wrist/forearm feasibility, then sequence-conditioned free motion;
not permanent joint locks. Full report:lab/references/contact_priority_20261013/
RESULT.md; immutable details:lab/realism_results/contact_priority_20261013.
{motion,replay,support,sealed}.json. Goal active, no completion claim.

# 2026-10-13: exact distal skin and operator-directed hand-control curriculum

Triangle-interior support ruled out a measurement loophole:86 assigned actual
production mesh observations, both quad diagonals, same [-.01,+.11]mm band and
finite moving exposed tops, all classifications match previous vertex support.
No hidden triangle-only contacts rescued the floating failures. New library
checker returns barycentric witnesses; penetration elsewhere remains separate.
Existing test_skin_contacts entry7 OK.

New opt-in RenderedPadModel replaces target points with exact selected level2
rendered LBS vertices using contracted subdivision rows. Thumb/all mixed bone
weights intact; not geometry warping. Selection fixed outside finite differences.
Both HandRig residual paths covered. Existing test_skin entry7 OK after test
fixture root-weight/tuple diagnostic. Prior default path unchanged/unpromoted.
Four frozen cases:prior Brahms, Mozart6, Debussy development3, seeded candidate9
Brahms Op118 No2 at48.375s; no filtering/redraw. Thirty independent fixed-root
hand-pose solves with matched20-iteration proxy/rendered contrast. Source/proxy/
rendered supported9/3/16 of54 assigned;6/2/7 of28 original assigned holds.
Nine additional original held observations unassigned and visible. Static skin
clear0/4/3 of30; rendered worst penetration4.0773mm, outgoing Mozart16.014rad/s.
Static counterfactuals NOT corrected chronological trajectories. Eight actual
Blender parity receipts,30 twohand instants, max mismatch.00103216mm. Explicit
result seal verifies hashes/counts but rejects promotion/performance acceptance.
Static failing panel displayed. Pilot orchestration failures retained in logs.

Mid-run operator asked about technical manuals and pieces for hand control.
Changed development to14 original tasks (7 per hand):same-key press/release,
five-finger,low/high held neighbor,white/black,scale transfer,wrist relocation.
Independent hand/finger/held duty ledgers, strict physical source gates,MIDI
roundtrip exact. Not branded as Hanon/Czerny transcription. Actual Brée p5–8
photographs/one-finger exercise task and Matthay p112 drawings checked; IMSLP
Hanon and Op261 metadata fetched. Reject old forced high-lift/strength rules.
Automatic planner only13/14 hand,6/14 prescribed digit matches:source pitch
rendition cannot be claimed the intended control test. New compiler reports
wrong allocations, doesn't silently force them. test_piano_plan entry9 OK.

First preregistered physical R hold-low control:C4 thumb .5–3.5s plus index D4
five quarter-second presses,60bpm,.7284,96 frames. Source/assigned digits match.
Original thumb hold71 eligible frames:0 finite pad-proxy depressions. Index25/25
pad depressions but actual distal-skin support0/3;held thumb skin0/6. The thumb
pad is y~-12.2..-13.4mm in front of key edge0. Prepare-plan replay targety+10mm,
=>22.217–23.412mm longitudinal miss while x/z much nearer; white axes20:1:20.
Not a shortened gate:ledger retains all source holds,activation.8,ownership.
Seven actual production samples,.000941526mm max parity,9 actual contact replays
confirm numerical failure. Worst sampled instrument.308914mm;self crossing pair
counts0,128,0,133,104,102,172. No comfort/CCD/force proof. Raw index note-off/rest
checks19/33 retain>10% key travel, no mechanical-settling grace claim. Seal exits0
with performance_accepted=false. Genuine photographic comparison/still panel
shown; renderer looks plausible while hidden thumb/support numerically fails.

Details:lab/references/rendered_pad_20261013/RESULT.md and
lab/references/control_exercises_20261013/RESULT.md. Library/exercise code and
provenance retained; earlier frozen reports unchanged. Next:repair finite C4
thumb/actual skin with wrist/forearm reach and neighboring-frame constraints in
this simple strict exercise before idle smoothing. Then symmetric held tasks,
white/black,scale transfer; periodic random repertoire still mandatory. Goal
remains active, no performance or loop-completion declaration.

## 2026-10-13 — rolling distal envelope: verified mixed result, not promoted

Operator requested low-res progress and closing Chopin from latest full rough.
Presented960x340/96frames4s all-frame root-contact diagnostic, then extracted
closing Nocturne C#minorB49 from current full_suite_progress_preview.mp4. Bar53
shared-map boundary166.90513585s; extract starts frame-grid166.83333333s through
393.75s,768x432/12fps2723frames~3m47s, video copy/audioAAC only, no retiming.
Source full-rough hash matches receipt. It remains archive/unfinished controllers,
not newly solved normal hand. Provenance:rolling_contact_20261013/CHOPIN_EXTRACT.json.

New experimental code:blockout/rig/skin_envelope.py; optional HandRig whole/finger
residual hook; lab/root_contact_trial.py and root_contact_generalization.py
--envelope. Fixed anatomical distal-production stencils, min distance to exact
finite exposed top using existing shadow clip;50um optimizer offset (not tolerance),
conservative downward-column penalty, weak tangential proxy only. No scale, topology,
anatomy, source duties/gates/fingering alteration. Scale.7284. Historical checked
BréeFig5/6 photograph reexamined: supports differential held/moving exercises, NOT
rolling/contact point/force/comfort. Matthay112 drawings remain schematics. Frozen
experiment gains150/150/2,iters20. Default8 constraint tests pass1.272s.

Equal-effort full96-frame chronological R_hold_low_move trial: frozen-vertex control
43/71held,25/25index; rolling63/71held,21/25index. Median instrument vertex depth
1.3024->.1629mm,>1mmframes53->8, but peak2.906->3.0505mm. Wrist path312.23->340.20mm;
RMS component acceleration1.642->1.916m/s²; max discrete jerk272.11->335.88m/s³.
Still self-intersections and absent positive separation. Default not changed.
Eight failed thumb frames16,17,21,37-41 and index38-41. Seven customary Blender
instants would show9/9 support, conceal failures: added all8failed instants,13actual
contact replays confirm failure, paritymax.00103124mm. Both triangulations agree.
Original physical-key source ideal command substitution78frames separately disclosed;
NOT measured actuation or altered notes. Fully replayed duties71held+25index.

Isolated v1frames18,27,33,51,57,75(87rest):fixed4/6held2/3index;translate3/6+2/3.
Frames27/33 stuck at source/no wrist shift, yet chronological same-objective legal
poses reach actual contact. Same static objective drops .76458->.0000545 (f27),
.61196->.0007191(f33). Not intrinsic reach proof. Failure-region source-reset idea
blocked by actual history:joint violations .141-.422rad f38-41; resets at27/33 root
history violation8.28/9.18mm. Cannot splice valid stills and claim smoothness.

Frozen Mozartchallenge12 same203.5s reused rather than redraw:static source1/13
geometric supports,fixed9/13,translation8/13. Only2/8original held supports both;
one unassigned hold remains. Worst instrument source4.310,fixed4.447,translation
2.787mm;clear hand poses1/6,1/6,0/6. Stress-check failure. Seed challenge15 remains
due. Not connected repertoire or solved general rig.

Evidence seal:lab/realism_results/rolling_contact_20261013.complete_sealed.json,
command lab/rolling_contact_seal.py --complete --out <fresh.json>, exit0;
evidence_replayed=true,performance_accepted=false,rig_promoted=false. Some initial
helper schema/path attempts failed; corrected, final checks explicit. Render512x288,
96frames/24fps4s artifacts/realism/rolling_contact_20261013/rolling_contact_lowres_diagnostic.mp4;
review limits:topview partly crops left/wrist, visually similar poses mask changing
support, not comfort. Kept Chopin display open instead of unsolicited replacement.
Full results/provenance:lab/references/rolling_contact_20261013/RESULT.md. Next
contact-first feasible multi-frame continuation with complete surface clearance
and release constraints, then jerk/posture objective, symmetric technical tests
and periodic fixed random repertoire. Not loop complete.


# 2026-10-13: hard finite-skin feasibility, exact footprint and chronological contact

Opt-in restore_pose now accepts rolling digit/key duties plus second-difference
wrist acceleration. Actual skin contact has hard constraints instead of fighting
soft proxy targets. Independent complete instrument triangles, both/mixed skin
self-diagonals and final contact support remain fail-closed; default piano solver
unchanged, normal .7284 preserved. Existing test_skin_contact entry9 OK after
final library edit, log retained. Actual Blender parity for ten strict frames
max.000946026mm, full topology + bijective mapping checked.

Exactly paired right thumb/index transitionf33..42 (1.375..1.75s),24fps:
old held5/10,index1/5,jointclear1/10,penetration3.050692mm;
strict hard footprint held10/10,index5/5,jointclear10/10,0 penetration/instrument
triangles/self surface intersections on actual Blender mesh. All ten attempted
and accepted. Initial static seed; neither boundary joined, not full71-frame
hold, not full release (key62 still1 at1.75). Chronology retained; no skipped
rejections. Strict v4 reproducible evidence sealed, not musical acceptance.

New optimizer finite-front-edge loophole: left thumb point26.841um in front of
key55,normal20.343um,total39.99994um within old40um envelope. Independent contact
rejects correctly. support_slack now exact exposed footprint halfspaces + normal
band at same material point,2um inset, no enlarged acceptance tolerance. Strict
left restores support but56 actual selfcrossings persist; original key55 command0.
Entire original left gate independently audited:71/71 intended thumb/G3 matches,
0/71 key commands>=.8. Skin contact alone cannot fix source key action.

Static f38 threepass source rolling seed:both supported,0 penetrating vertices,
12 instrument triangles. Separately labeled sevenpass extension clears all on
sixth pass; strict geometry passes too. Other transport seed threepassf38 retains
119 selfcrossings. Budget/seed differences disclosed, not equal-effort win.

Smoothness not fixed:strict maxjoint10.027rad/s vs12;wristacc7.871892 vs7.871375,
jerk337.619 vs335.881m/s3;root angular.356831 vs.234647rad/s. No comfort claim.
Frozen challenge12Mozart actual audit still fails E52 command0,E76unassigned;
R80/83 contact improves but538 actual selfcrossings. Periodic candidate15 draw
frozen Mozart176.971354s (samecomposition,differentpassage),fresh source/strict
static challenge in flight. No result-based redraw. Final challenge addendum
will retain outcome separately. Source code v1/v2 snapshots immutable.

Bree actual Fig5/6 crop re-read, thumb contact partly visible/shadows elsewhere;
Matthayp112 thumb/arm alignment drawings used qualitatively,not numeric biomechanics.
960x43010-frame native diagnostic generated/displayed,0.416667s,not padded/repeated.
Oblique draft clearer;still thumb/wristocclusion,splay/curl issues. Engineering
finite-key schematic retained (not anatomy). Full result/API/protocol/visual
provenance:lab/references/hard_contact_20261013/RESULT.md.
Seal:lab/realism_results/hard_contact_20261013.complete_sealed.json,
EVIDENCE_REPLAY_OK;PERFORMANCE_NOT_ACCEPTED;RIG_NOT_PROMOTED.
Next left source-actuation+clearance,full release,boundary/subframe/interhand
checks,then feasibility-preserving jerk/posture optimization. Goal remains active.


## Same iteration, seeded candidate15 now completed

Draw retained Mozart176.9713541667s,not a newcomposition;84-frame freshsource.
Staticstrictf42bothhandsgeometryclear,0 instrument/selfcrossings. Blenderparity
.000883466mm. Still originalholdsincomplete:atabsolute178.721354s,leftA57 and
rightB71thumbsremainkeycommand0,noactualsupport. All incomingcommands<.8,
so both depressed-keyhardconstraintlistsEMPTY. This vacuousgeometric accept is
not playing. Source originalgate audit catches both failures withoutredraw.
Source timing usesabsolute=start+local;local1.75soriginalnote lookupinvalid.
CHALLENGE15_RESULT.md retained;final seal includes candidate15source/notes/draw/
actualmesh/audit hashes. EVIDENCE_REPLAY_OK;PERFORMANCE_NOT_ACCEPTED;RIG_NOT_PROMOTED.
Finalreceipt:lab/realism_results/hard_contact_20261013.final_sealed.json.
All launched processesfinished;Stage strict960x430ten-frame native diagnostic.
Contact-derivedkey action and originalheldobligation propagation now higher
priority than cosmetic smoothing. No loopcompletion claim.


# 2026-10-13: skin-derived key action, clipped triangles, strict-depth static wins

New opt-in restore_key_action_pose retains original ownership-ledger duties even
when source commands0. Normal scale.7284 unchanged. Proposed scene only seeds
geometry; fixed anatomical distal skin derives achieved hinge motion and the
changed complete scene is re-audited. Production piano default unchanged.
Actual limb lengths, key outline, source notes/digits and support band retained.

New measurable front-edge issue: vertex-only left13 yieldsdepth.8266978 with12
instrument-triangle crossings despite nearly clear vertices. Same pose with
exact clipped triangle patch rootdepth.8409704 has0 crossings. Both skin quad
diagonals and actual Blender geometry mandatory. Retained failure not erased.
Initialv2.85proposal/.8minimum is partial-depth evidence, NOT older.9 original-
retention gate. Explicit strictv3.95proposal/.9minimum passes actual sampled
left13thumb55depth.941074 and right38thumb60/index62depth.947543/.939575,
0 instrument/selfcrossings,maxparity.001016mm. Source/solverbudgets60/7/30
matched; geometry-only right38control is clear but sourcecommand1 mismatches
actualskinroot~.9874. Kinematic consistency result, not physical force proof.
Existing tests/test_skin_contact.py entry9OK final stopbracket library;log
lab/references/skin_action_20261013/library_tests_stopfix.log (42.543s).

Native partial-depth continuation left13..22 accepts10/10actualmesh original
thumbsupports,depth.840913..848747,0 instrument/selfcontacts. Jerk drastically
worsens15.501->183.115m/s³. Rightrequested33..45accepts33..43,44fails with24
instrumenttriangles into black61and99selfcrossings;45notattempted afterfailure.
Actual Blender confirms11/12action-clear. At43index62still.415876depressed,
41.7msafter original1.75send. Release<=.1fails. Rightjerk335.881->338.624,
rootangularspeed.443611->.769993rad/s. No comfort or fullplaying pass.

Periodiccandidate18seededdraw frozenbefore source: BrahmsOp118/2start234.375,
3.5s,24fps,f42bothhands samebudgets. Differentcomposition thanMozart15.No redraw.
Originalleft40/right68+73duties preserved,includingsource73command0. Bothfail:
actual Blenderleft52instrument/534self;right9instrument/39self. New repeated
validation is nowdevelopmentif tuned; keep fresh everythirdchallenge.

Newhandbookevidencevisuallychecked: Matthayprintedp4/PDF16contrastsrebound vs
retainedweightkeepingkeydown;printedp6/PDF18schematicsurface-rest vs impulse/
keybed. BréeFigs5/6genuine posedphotosdifferentcurvature,butkeydepth/forcehidden.
No numericphysics/clinicalangleinferred. REFERENCE_FINDING.mdpinsprovenance.
Lowresleft10nativeframes768x518/24fps.416667sdisplayed;right12frame.5sdiagnostic
retainsfailed44. No repetitions/interpolation/audio. Thumbstilloccluded/curl
visuallyambiguous;3sampleframesarenotwhole-motionvalidation.

Fullresults:lab/references/skin_action_20261013/{RESULT,CONTINUATION_RESULT}.md.
Finalseal:lab/realism_results/skin_action_20261013.sealed.json;replayexit0:
EVIDENCE_REPLAY_OK; STRICT_STATIC_ACTION_CLEAR; RELEASE_FAILED; JERK_WORSE;
BRAHMS18_FAILED; PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED. Rightactualaudit
exit2isgenuinefailed44;duplicateimmutablemotionreceiptwritealsofailedwithout
replacingearlierreceipt. All launched jobs finished; no productionpromotion.
Next solveheld+releasecoupledchronologicalduties atoriginal.9criterion, then
feasiblejerk/postureoptimization,boundary/subframe/interhandchecks. Goalactive.


# 2026-10-13: explicit ended duties, strict90 continuation and interframe falsification

New mechanism, not another point target: `restore_key_action_pose` accepts
explicit original released `(digit,pitch)` duties, puts their key solids at REST
for restoration, then independently derives the achieved finite-skin hinge
travel. Held duties remain >=.9, releases <=.1 at the original +40..150ms
checkpoints. Empty union fails; release-only is allowed; original assignment
loss fails closed. No retiming, source gating edits, enlarged hands/keys,
geometry-derived duties, or numerical-iterate promotion. Default controller
unchanged, anatomy .7284.

Pre-existing `tests.test_skin_contact`: **9 OK**, retained original log. New
opt-in native wrist third-difference bound + normalized objective matches the
physical accepted history. First three frames explicitly lack candidate jerk
history. Independent production Blender subdivision2 full bijections and
surface faces verified; max CPU/Blender error <.0011mm. Evidence seal:
`lab/release_jerk_seal.py --out lab/realism_results/release_jerk_20261013.sealed.json`
reported **EVIDENCE_REPLAY_OK**; that is provenance, NOT performance acceptance.
Native typed check was unavailable under YOLO; do not reinterpret as a source
failure or typed verification.

Matched strict right frames40..45, solver60x7/feasibility30 both arms: held-only
control D4 depth .490692 at +41.67ms and .119553 at +83.33ms (release failed).
Release treatment at same source/first3 identical hands: six sampled action-clear
frames, thumb depth .9405–.9490 through transition, ended D4 depth0 at
+41.67/+83.33/+125ms. Actual Blender-derived skin, command depth and ledger agree.
This is native sample improvement; motion whole-hand root angular speed rises
and boundary-aware jerk RMS is slightly worse. Not comfortable playing.

Left strict90 control frames13..22:10/10 actual sampled support/clearance,
G3 depth .94097–.94907. This newly extends the previous partial-depth ten-frame
run to original >=.9 retention. But jerk15.50145→112.36515m/s³ (local native
window). With engineering jerk15.501449616/weight2, first3 samples identical;
frame16 numerical jerk .362913 yet84 surface intersections. No later-frame
skip. Right release+jerk clears native40..43 including release43 with jerk1.45349;
frame44 fails jerk47.2845 and186 self crossings, never tries45. Bounds alone do
not jointly solve wrist/skin feasibility. No anatomical comfort inference.

Empirical connected-path falsification: using Slerp root, linear joint/root
position, continuous arm-circle elbow, finite key interpolation at interior
fractions1/4,1/2,3/4: **6/15** internal samples action-clear, up to .794186mm
instrument penetration; **0/6** source-boundary diagnostic samples clear,
up to44 self intersections. Holds and releases reconstructed from unchanged
ledger at each time; skin travel must match commanded depth. No trajectory
repair exported. Dense sampling can falsify but never certify continuous time.

Frozen periodic challenge21 draw seed20261012: Mozart K331/3 start221.25s,
3.5s at24Hz, normal hands. Left frame42 lies exactly at a source attack and
has no mature held duty, retained ineligible/failed not vacuous pass; declared
first post-onset43 (same passage, not a redraw) fails with1651 self intersections
and achieved skin depth .8437<.9. Right42 fails with1110 intersections. Max
independent parity error <.00086mm. Challenge not accepted or substituted.

New checked reference evidence: Brée Cornell1905 p6/PDF18 Fig4 photo and text
explicitly distinguish thumb key return while others hold; pp50/PDF62
Figs45–46 photos, p51/PDF63 support-finger/release-before-swing instructions.
Corrected librarian suggested p52: actual PDF64 is notation, NOT those photos
or instructions. Scans + rejected attribution retained. Historical teaching
text/poses motivate duties, not anthropometry, forces, medical comfort or
prescription of forceful high finger exercises.

Lowres native6-frame diagnostic and measurement plot shown, all failure labels
retained; no extra requested song render or synthetic slow motion. Source,
producer/current snapshots, actual Blender exports, reports, photograph scans,
plot/video receipts and original test log retained. Full report:
`lab/references/release_jerk_20261013/RESULT.md`; API/reference/visual limits there.
Next necessary step: joint multi-frame held/released path with interior skin
clearance and feasible initial history before smoothness/pose penalties, plus
persistent no-redraw repertoire checks. Do not promote this per-frame solve.


# 2026-10-13: held-first priority, historical release ownership, website/system cut

Frozen candidate24 seed20261012 BrahmsOp118/2 original68.25–71.75s,84native24fps,
normal scale.7284 retained without redraw. Strict source-duration scheduling
retains1677/1677gates vs ordinary768/1677, exposes2right-pinky overlaprequests
106.5–108.0/277.5–279.0. Separate newly found priority defect: originalE4end70.125
is intact in ledger but pinky switches toD4atframe44/70.083333(actualclock),
70.101333planningclock, because futurestrikepreparation sharespriority0 with
heldevent. Strict_event_candidates now held-first; defaultmodeunchanged.
Matched regenerated whole-score strict pair validates identicalledgers, native
clock,overrides,producerinputs exceptpiano.py. Matureheldassignment393/400→400/400;
stored>=.9+assignment205/400→216/400. ContactNOTsolved: actualE4frame43depth
.516567→.642710;frame44new.559265<.9. JerkRmax86.675→100.766/L33.620→35.181.

Releaseauditor wrongly demandedcurrentoldpitchassignmentafter end: legitimate
pinkyE4→D4mustnotfail. Newopt-in--release-source-ownership retainsknownhistorical
owner, measurescompleteactualhand/allvertices+bothdiagonals forendedkey,unchanged
<=.1+commandmatchwithin.001. Frame47absolute70.208333/+83.333msrightE4depth0/
stored0releasefulfilledboth treatments;leftC#2stored0butactualwholehandskin
.331767→.642899,worse hiddenincidentalactuation. No tolerance relaxed. Actual
priorityframes43,44,47bothhands0/3clear;Rself396/452/360;Lmaxpenetration3.371558mm.
Correctedownershippreconditions21timesbothhandspass,notcontact/pass. Existing
windowoptimizerstilllegacyreleaseassigment/assignedpitchslots;mustaddendedpitch
slotsandcompletehandinversionBEFORE generalization. Oldreports/source snapshots
retained;newcorrectionwrittenfresh.

NewContactWindow anatomical6nativejoint/wrist experiment fixedfirst2+last;
sourceheld+release,noenlargedhand/noindependentpadmovement. endpoint_v2configured
60SLSQP/4passes/30feasibility/4workers:6/6nativeclearbut6/15interior,maximum
.296313mminstrumentpenetration;actualBlenderconfirms6nativesclear/9selected
interiorsfail,max.296265mm. Nativejerk288.606782→288.661715worse. Explicitbaseline
isunchangedrestoredinitialhandpath+skin-derivedhinges,NOTuntouchedsource. v1
attemptsdiagnosticretainednotrelabeled. interior_v2job206STILLRUNNINGatcheckpoint;
pass0/1minimumslack-.804172→-.625807→-.617014mm,newwitness77/1,non-successSLSQP.
No fabricatedfinalresult. Keepcheckingreceipt/logthroughnextiteration,doNOT
claimcontinuouscollision/comfortableplaying.

PrimaryBrée1905CornellFig16printed20/PDF32photographedheldDthumb/indexC#↔D#;
printed21/PDF33quiet+loosequalitativewrist,Fig18printed23/PDF35differentexercise.
WrongFig16p23attributionrejected. Scan/reference/APIlimitsretained.

Operatorrequestedwebsiteupdate/link/newroughsystemsrender: completedadditive
existingtailnetsite https://toymaker.tail2d8af4.ts.net/band/#rig-realism . Newvideo
/band/media/rig_systems_20261013_rough.mp4 25.5s1280x720native24fps612framesH264
yuv420p/AAC:simultaneousfixedbody+handviews,matchednative3.5sBrahmspassage replay,
explicitstaticreleasewitness,authenticprimaryscan,dot/lineplots,failurelimits.
SyntheticoriginalMIDIguideaudioNOTactuationproof. Staticcardsdisclosed;nohidden
slowmotion/handscalechange. Rejectedblankfrontcameraattemptkeptnotpublished.
RGBpostererrorfixedwithoutchangingvalidencodedvideo/originalreceipt.
All53priorrigitems/allother27sectionsretained,olderfullsuite/ChopinNOTrelabeled
correctedperformance. RemoteHTTP200site/video/results/report/plotbodieshash-match
local;videoRange2061024bytes;all612framesdecode. VideoandlinkshowninStage.
Receiptwebsite_http_verification.json,website_publication.json,showcase_receipt
andposter_receipt in artifacts/realism/contact_window_20261013/showcase/.
Preexistingtests.test_physical_key_plan8OKpostpriorityedit;API/libraryonly.
FullREPORT lab/references/contact_window_20261013/RESULT.md;immutablecheckpoint
reportrecordsjob206pending,no rigpromotion orloopcompletion. Nextjointsolve must
carryownership+fullhandrelease+actualskin/offcollocationbeforecomfort;retain
failedfrozenchallengeandperiodicfreshno-redrawsongdraws.


# 2026-10-13: inactive-digit clearance, anatomical predictor/corrector, path discontinuity

Material-surface attribution finds ring distal F#66 intersections during41→42
and43→44, plus thumb C60 overtravel/index Eb63 collision42→43. Earlier
ContactWindow frees x[6:14] thumb/index but NOT middle/ring/pinky. Strong
fixed-boundary blockage hypothesis killed: fixed40→41clear; worst collision in
free42→43. New all-digit fixed-root projection at real midpoints41.5/42.5/43.5
uses .7284same anatomy, original gates/owners, same budget60/4/30 and half-dt1/48s.
Free3/3actualBlenderclear; matched exact inactive-lock0/3,tri29/47/13; free max
apparent penetration.000464mm,self0;locked.259685mm. All roots EXACTLY predictor;
lockedinactive corrections EXACTLY0. Maxjoint correction.932deg/inactive.386deg.
No skin/pad translation,no scale/gate/tolerance change; defaultcontrollerunchanged.

Authentic Brée Figs5/6 print7PDF19 rechecked (movingfinger/othersheld); newly
checked print11PDF23 cautions inactive lifting spasmodically; prose not photo.
Wrong print12/PDF24 Fig12 lookup rejected(actualFig9/thumb-under); earlier
Matthay rest/bed/alignment schematics qualitative only. Source/ref panels saved.

Joint-only endpoint-preserving reconnection: same15 interior linear6clear,
held18/20,max.294709mm;quadratic12clear,held20/20,max.037053mm;C2sextic10clear,
held20/20,max.103563mm. All6nativesclear/held8/8;releases9/9combined. Quadratic
fails41.25/42.75/43.25 (tri12/28/4). ActualBlender selected8 confirms5clear,
max.037107mm,self0,including3failures. Corrected eighth sitesUNMEASURED; linear
41dense samples21clear/5thumb-overtravel dutyfail. No continuous/interhandclaim.

Matched96Hzderivatives(joint rad/s,rad/s2,rad/s3):linear5.721/774.807/74381.46,
quadratic6.025/702.306/67564.79,sextic5.951/734.025/71475.69. Identicalwristjerk
2824.1855m/s3 vs24Hznative288.6068/192Hz11296.7421: inherited piecewise-linear
velocityjumps, maxwrist.306444m/s acrossnativeboundaries. C2correction≠C2totalpath.
No comfort claim. Pendingjob206 completed6757.9s:interior14/15/native3/6,
C60depth.882690/.897248heldlost, self8/12native+7at44.25;jerk36.39≠acceptance.

Periodiccandidate27seed20261012epoch4MozartK331III23.0–26.5s frozen,no-redraw,
84native24fps/.7284/sourceholds. Baseline42–47R0/6max4.602905mm/self388/held0/12;
L0/6max1.304182mm/noeligibleholdlogged. ActiveL1/2failmax1.859877mm/self492,
G3hold0/2/E4release2/2. Sameall-digit projection42.5/43.5/44.5R0/3actualmesh,
max.047435mm,self328/283/194,all originalholdsfail. KeptfailedBrahms24/Mozart21.
NewpassageNOTunseensong(two-songpoolalreadyinspected);expandpoolbeforeclaims.

Preexistingtests.skin_contact9OK,rig_motion3OK;finalguardrejectionregression1OK;
no inventedtests as proof. Paritychecks distinct topology/geometrystage passed;
negative actualaudits intentionallyexit2/fullreports. FailedCLI/boundsreader
errorsretainednotresults; recovered producer snapshots hash-match,guardedcurrent
separate. Finalguards computedinactiveoffset,explicitnoheld/pair/budgetrejection,
rootinvariantforalliterates,failedmidpointexit2,reconnectonlyfrozen41–43. No
fullrerunafterguardhardening/no newgreenperformanceclaim. Staticbefore/after+
actual handbook photos and real measurementplot shown. No extra requested song/
website action repeated. Fullreport lab/references/contact_projection_20261013/RESULT.md.
Nextall-digit jointC2totaltrajectory,feasibletwohands/fullreleaseownership,
actualskin/offcollocationbeforestyle;holdnativeconstraintsANDinteriors.


# 2026-10-13: total-path C2, preserved calibration and new Clementi challenge

Reference: checked Brée Figs14–15 printed18/PDF30 photographs and no-jerk
transport instruction; fluency paper PMC6369163 is not piano comfort calibration.
New bounded quintic total-path C2 model shares all-digit/root/arm knot v,a;
continuous coordinate and arm-regularity hulls are NOT skin collision certificates.
Shared raw calibration basis fixes tiny absolute-SO3 emitted native knot jumps;
rebased projected midpoints are new hypotheses with fresh audits, not old passes.
Native payload/time, normal .7284 size and fixed limb lengths remain unchanged.

Matched right192Hz: linear21/41clear,49/54holds; C2native19/41,50/54;
C2projected25/41,54/54holds,17/17releases, .069560mmmax penetration.
Matched joint/wrist finite-difference jerk falls68.15%/67.15%, NOT comfort proof.
Actual Blender six witnesses:3/6clear,.069584mmmax,8/8holds,3/3releases;
negative actual verdict exit2. Left96Hz linear23/25clear,25/25holds versus
C2native20/25clear,23/25holds; actual0/5clear,.878842mm/self12,3/5holds.
Fixed repeated knot hulls produce native wrist stops (3R/5L including endpoints),
so C2 alone does not certify coarticulation or natural relaxed playing.

V2 repertoire adds independently sourced Mutopia Czerny/Burgmüller/Clementi;
old pool unchanged, inspected songs development in v2. Index30 selected
Clementi Op36/1 mvt1,36.538425s/3.5s; same frozen draw after source-hash abort.
Actual R0/3clear,max2.438560mm,0/3holds,2/2releases; L0/3clear,0/1holds.
Both same-hand audits fail. No easier redraw; now inspected, not future holdout.
Preexisting rig_motion3OK; final snapshots/replay/native-payload/hash checks match.
No production default, comfort, two-hand C2 or full-performance promotion.
Full report lab/references/c2_contact_20261013/RESULT.md. Static reference panel,
measurement plot and engineering schematic saved under matching artifacts.
Next: joint contact-constrained two-hand planning; fix legacy opposite-hand
interpolation/context gap first, preserve full original hold/release ownership,
permit explicitly budgeted native pose changes, audit off-collocation and a
fresh untouched composition before any style claim. No loop-completion claim.

# 2026-10-13: native fold attribution, complete two-hand context, one-DOF clearance

New library opt-in interpolate_complete_frame: all emitted hand rigs required,
relative wrist SLERP preserves common raw calibration metric, exact endpoints,
both-hand FK/pads and hand/body elbows. No default path changed. Clementi6
midpoints legacy oppositehand elbow mismatch max6.575950mm→0; maxgeom3.579866mm.
Old right-release40–45 max.178156mm→0; exactendpoints/inputs unchanged; missing,
wrongside/differingmetric rejected. preexisting rig_motion3OK (ResourceWarnings).
Reviewer inverse/tolerance bug killed algebraically B=R1S,A=R0S=>B invA=R1R0T;
transpose/relaxed metric gate would violate intended calibration invariant.
Local sparse angle zero defaults remain documented legacy semantics, not new dense schema.

Full actual native Blender mixed-pair attribution: L30/42/54=344/352/354 entirely
index/middle; R405/1356/688 predominantly middle self-fold/palm. R42unassigned
middle MCP90/PIP100.2deg; R54held muststay. Differentfinger tubes cannot see many
within-digit folds. Consult stale-neighbor allegation killed: recomputedINSIDEloop.
Raw implicatedidle rest-reset removesLcollisions but piano3.800/1.772mm; R42
8.977mm,26pairs,39.84rad/s; R30speed26.84rad/s. Rejected, not default.

Lmiddle ABDonly+2deg: native3/3surfaceclear,heldgeometry/wrist exact. ActualBlender
3/3zero reportedpen/self; level2 bijectivefaces paritymax.000978291mm. Boundjoint
speeds .838/4.123/.838rad/s. Addedplateau/.25sC2 ramps; matchedcompletecontext
control0/18vs18/18LEFTsurface/solid offcollocationclear. Actual3centralmidpoints
3/3clear,maxparity.000909613mm. TotalpathNOTC2,joins/fullwindow/interhandUNMEASURED.
Native24HzABDjerk1983.742→2033.635rad/s3(+2.5%),thusNOTsmoothstyle.
LthumbC48originalheld54depth0>=.9fails: ALLdistalskiny -27.770..-4.196mm vs
keyfront0; proxyy-12.125mm. Finite-front reach distinct from idle lateral clearance.
Originalsourceledger/timestamps/keys/Rhands/Lroots/cropendpoints EXACTLYretained.
Actualcombinednative0/3 andmidpoint0/3 (emptyduty sites not positiveactuation).

Periodicv2seed20261012candidate33 selects NEW CzernyOp840/3,51.153795s/3.5s,
84frames/24Hz,fullscore sourceholds/.7284/fixedcarry; frozen no-redraw/nofit.
SameLidle+2deg30/42/54actualself204/876/0→204/892/0; maxpen5.515931mmunchanged,
alloriginalholdsfailed,bothLEFTtreatments0/3combined. Compositionnowinspected;
NOTfreshfutureholdout. Rightaction/interhandnotclaimed. Allparity gateschecked.

Brée1905print4/PDF16Fig3newlyimage/OCRchecked: roundedhandphoto and prose slow
wrist movement with fingersretainingposition. Historicalstructure,notclinical.
2deg mesh-derivedNOTphoto-derived. Matchedfixedcamera/normalhands staticpanelv2
crop/fullpage,metrics/schematic/compact42454Bhashsummary. No newperformancevideo
orwebsite deployment claimed. Report lab/references/two_hand_context_20261013/RESULT.md.
Actionverifiers explicitlyexit2 ACTUAL_SAMPLED_WINDOW_FAILED; findingsnotrigpromotion.
Next jointlyrestore finitekey approach/hold, idle separation+withindigitskin folds,
completebothhandcontext,totalpath derivatives,offcollocation/sourcejoins andnew
untouchedcompositions. No fullacceptance/comfort/loopcompletionclaim.


## 2026-10-13 — iteration16: all40 native-angle repair, unseen Burgmüller rejection, algebraic exit limit

New implementing source `blockout/rig/native_joint_path.py`: opt-in simultaneous
all40-channel convex native path QPs; ±6° engineering correction budget, exact
first/last3 pins, anatomy bounds, <=12rad/s, original 24fps clock. The matching
active-duty/assigned-finger-locked ablation is declared before solving. Source
wrists, roots, elbows, body, key commands, ledger and assignments remain exact;
FK fingers/pads track changed angles. Stale inherited QA is marked explicitly.
Production controller/default not changed.

Clementi all40 native jerk RMS 1397.922 ->717.100 (-48.70%); locked control
1376.001 (-1.568%). Peak 24479.654 ->23032.008; acceleration remains576rad/s².
A conservative all-row interval certificate proves the preserved exit imposes
23032.008rad/s³ minimum possible peak under the pins/budget; candidate attains
it. This is a native finite-difference limit, not a continuous-time derivative
or comfort threshold. More smoothing weight cannot fix this crop's exit.

Unseen draw candidate36, seed20261012, expanded manifest selected Burgmüller
Op100No2 at22.2039s/3.5s before source solve. Fixed protocol transferred without
retuning or redraw. RMS2245.357 ->799.555 (-64.39%), but instrument penetration
3.111260 ->6.432030mm. Both hands fail; hold duties0/44. That draw is now seen,
not a fresh future holdout. Candidate is rejected, not promoted.

Six native +six off-native sites times both hands =24 hand/sites per treatment.
Clementi geometry0/24; holds0/13; releases7/11 ->6/11 (new residual normalized
skin key depth .021824 vs command0 at frame54, original source215/pitch65).
Burgmüller geometry0/24, eligible combined0/22, holds0/44, release0/1.
Surface intersection pair counts include mesh folds, not unique finger crossings.
Actual independent Blender level2 vertices, Clementi frames30,80/both hands:
parity max.000924340mm; surface/action fail0/4 clear, holds0/2, releases1/2.
All five CPU action/geometry audits and actual Blender audit intentionally exit2.

References: Brée1905 corrected Fig1 and Figs14-15 photographic plates, new
matched oblique static renders, declared caption-preserving crop for v2.
Furuya/Flanders/Soechting2011 methods reread: five pianists,30 right-hand excerpts,
17 glove DOFs/15 analyzed joint velocity waveforms; sequence-dependent five-stroke
context supports multi-joint/neighboring duty analysis, not universal rest reset
or a clinical jerk bound. Static photo correspondence is qualitative only.

Disclosed run failures: CYCLES unavailable OpenImageDenoiser; unsupported initial
--camera flag fell back to POV; actual final camera uses --view side --eye/--look
identically source/candidate and completed WORKBENCH1024x576. Tight handcam
images retained but not final panel. Original certificate JSON failed on int64
and left empty original file, retained; valid _v2 exclusively created. Future
report publication fixed atomic stage/fsync/hardlink after serialization; archived
trial-time source snapshot unchanged. Verifier first failed different actual-
Blender hash schema, corrected explicit inputs lookup without touching reports.

Preexisting direct `PYTHONPATH=. ../mv_tools/.venv/bin/python tests/test_rig_motion.py`:
3 tests OK with preexisting unclosed-file ResourceWarnings. Test tools' import
selection failed twice; no new test suite run is used as acceptance. New unit
coverage is prospective only. Final evidence verifier reconstructs constraints,
all40 derivatives, pins, obligations/verdicts and conservative bound:2433checks,
104hash pairs,3764 exact pinned coords MATCH. Separately SAMPLED_PLAYING_FAIL,
whole-path performance NOT_ASSESSED, rig_promoted false.

Report `lab/references/native_joint_path_20261013/RESULT.md`; evidence
`artifacts/realism/native_joint_path_20261013/EVIDENCE_RESULT.json`; photo,
measurements and schematic `_v2.png` in same root. No full video/site deployment
claimed. Next: longer physical source-duty contact-constrained native solve,
then off-collocation actual skin and both/interhand/body audits, new unseen draw.

### 2026-10-13 — total-path duty spline, pinned feasibility and new Hanon source

Iteration17 research; normal .7284, 17.707cm wrist-middle-tip rest chain. Added
opt-in blockout/rig/duty_spline.py; not wired into production. Native anatomical
TOTAL cubic plus guarded rotation chart and exact nonsingular 2-bone elbow FK;
quintic native base remains only shoulder/elbow guide. Exact degree5 hull at
union knots; fixed endpoint/rest jets; source joins NOT certified. Fixed owned
ledger, source time, key commands, left hand and outside selected six poses.

right_total_short_v5 independent native+offgrid .137/.431/.893:21 matched sites;
playing4→9, geometry5→13, peak penetration1.509788→.091510mm, self intersections0
both/mixed. Holds7/28→13/28, releases3/9→9/9. Solve still infeasible minimum
mixed residual -.147456, max eval30 twice; no solver convergence or promotion.
Actual Blender four selected poses: all4 playing FAIL, penetration1.010→0 native42,
.756→.092 interior .431. Actual topology max error.000938738mm below .01 gate.
Exact joint RMS jerk1934.043→2370.701 (+22.58%), rotation-chart RMS394.893→1643.535
(4.16x), positional root85.977→85.745. Entire original96/all40 native RMS
1556.923→1522.507 (-2.21%), peak21439.384 unchanged elsewhere; no comfort claim.

Mandatory fixed_boundary_check rejects inadmissible endpoints pre-solver; idle
without duty isn't itself fail, geometry/every existing duty must pass. Extended
native40:55 pins failing exit55 (55 intersections, released62 depth.739). New
source-family uniform draw seed2026101317 among20 Mutopia Hanon Part1 MIDI selects
No12; passage seed2026101318 at14.999985s, fixed96poses and R30:35 BEFORE inspection.
No redraw: endpoint intersections538/473, MIDI69 command0 vs skin .901 at entry,
held72 unactuated at exit. Actual Blender confirms same counts, penetration3.108/0.
4endpoint independent rerun EVIDENCE_MATCH18pairs; source→emitted endpoint skin
exact0 at all6 selected endpoints, so obstruction truly applies to pinned curves.

New same-material finite-footprint diagnosis: near-positive vertex support is
not correct hinge actuation. Native42 vertex-distance +.066543mm and normal gap
+.238067mm but clipped triangle gap -.017236mm; command .948699 vs skin .950422.
Native41 vertex top gap .786163 but edge-clipped minimum .029960mm, skin depth
mismatch .002996. Offset2μm→0 only .00020 normalized change, NOT cure. Early
CONTACT_OFFSET_ACTION_PROBE distance was in meters despite labelmm; corrected
FINITE_FOOTPRINT_FINDING supersedes units. No repaired actuator claimed.

Authentic BréeFigs5/6 printed7/pdf19 photo and Matthay printed107/108 (pdf123/124)
checked page images; pivot quote only double-note turns, no universal rest rule,
no comfort numbers. Metadata v1 label/url wrong, corrected TEACHING_REFERENCE_FINDING_v2.
Failed v2 anatomy, unsupported wrist acceleration constraint; removed unsupported
cutoff. v3 total-hull bug caught before admission; v4 correct but pinned endpoint
obstruction stopped both runs. v5 short diagnostic completed only. Audit originally
measured42sites but final sha(str) publication crashed; corrected hash and atomic
per-site resumable records, reran all sites6workers, complete surface_audit_v3.
Generation sources archived; live guard/docs/audit changes explicit differences.
Final independent evidence FINAL_EVIDENCE_v2:527checks58hashpairs MATCH, sampled
PLAYING_FAIL, TRANSFER_FIXED_BOUNDARY_INFEASIBLE, comfort/unseen/interhand/body
unassessed, rig_promoted false. Pre-existing tests/test_rig_motion.py:3OK with
pre-existing unclosed-file ResourceWarnings; not experimental acceptance.
Report lab/references/duty_spline_20261013/RESULT.md; panels actual matched side,
boundary+references v2, measurements, footprint diagnosis. No video/site deployed.
Next joint clipped-footprint physical support, feasible source prep/release BEFORE
pinning, whole-path boundary jets and remaining collisions, new frozen source draw.
Final cleanup: idle no-duty boundary necessary conditions geometry+duties only;
negative/out-of-range indices and non-.7284 reject; explicit fresh trial result
separates kinematic proposal, solver termination and playing acceptance. Current
Hanon guard rerun SAME `[30,35]` before solver. Resume surface_audit_v4 matches
42cached immutable sites+all summaries/derivatives/guards exactly, marks2generation
live-source differences. No new samples claimed. Last existing motion3OK. Chart
vision review timeout disclosed, matched side panel visual review actually done.


## 2026-10-13 — iteration18: finite skin footprints and dense relative-budget solve

Opt-in `blockout/rig/skin_footprint.py`: all supplied material triangles clipped
against usable key-top pieces, both diagonals, empty returns None. Unchanged
scalar action calculation matches56 held-contact comparisons PER treatment with
zero gap difference. This establishes input parity, not playing/force/comfort.
Normal .7284 anatomy, original score ledger/keys/time fixed; same frozen window
40–45 and initial parameters; untreated left hand/outside-window right fixed.
Four trials (30 nfev cap ×2; all hit cap), generation sources archived:
vertex-control, coarse-clipped, dense-clipped+relative budgets (2→8substeps), and
coarse-clipped+exact joint RMS cost weight3. Different CPU budgets and grid+budget
co-change disclosed; no isolated attribution to one dense component.

Main21sites playing10/11/14/12; holds15/17/19/18 out28; all releases9/9.
Worst penetration .091866/.494152/.020903/.251971mm. Exact selected joint RMS
2375.222/3097.688/2409.813/2539.810rad/s^3; peaks10086.227/14244.259/10007.172/
11396.947. Dense still7/21fails, native4/6 (not native win over clipped5/6).
Separate frozen time seed1791818549, six fractions all spans, no redraw:
extra36sites playing13/16/22/17, holds18/27/32/22 out47, releases15/15 each;
penetration .105013/.685946/.021563/.352784mm. All sampled playing FAIL.
Dense exact budget ratios1.016498/1.001274/1.004306/1.020455 (joint RMS/peak,
root RMS/wrist-chart RMS). Soft penalties do not establish strict feasibility.
All40 native full96pose peak21439.384 unchanged at R/finger4-3 frames15–18;
not replace selected-window continuous jerk with this coarse statistic.

Actual Blender parity6coarse+2dense exports topology bijective+faces matched,
max .000938738mm <unchanged .01mm gate. Actual dense original held-thumb duties
pass2/2 SELECTED native42/42+.431 at t1.75/1.767958333, zero reported penetration
and right-self intersections, command-skin errors .000719989/.000750723 <.001.
Paired vertex control fails both. No whole-path actual action pass claimed.
Coarse analytic native42 margin .000052138 inside .001, actual error .001001725
outside; same-normal gap delta .000538634mm. Microperturbations sensitivity only,
not physical metrology. No tolerance relaxed. Previous rounded .000557mm normal
gap wording corrected in result to paired footprint calculation .000538634mm.
Untreated actual left still90conservative pairs in analytic face ordering;
actual-topology whole-two-hand count88mixed left-self at2selected times, no seen
interhand/right-self pairs there. Order-sensitive conservative counts separate;
body/containment/positive separation/all-time unassessed.
Same preseeded Hanon12 window30–35 mandatory guard rerun BEFORE solver, still
538/473endpoint intersections, held duties fail BOTH; releases pass there.
No easier passage or time substituted. Continue periodic fresh random-composition
challenges without erasing this failure; local drill gains are not rig transfer.

Authentic Bree1905 Figs5–6 printed7/PDF19 photo and Matthay1905 p112/PDF128 thumb
schematics checked, juxtaposed with matched normal-hand renders. Modern primary
Furuya/Altenmuller2013 review and Gonzalez-Sanchez2019 cello/drum exploratory
fluency article read selectively+raw pages pinned; NOT pianist numeric comfort
validation. Panel matched_reference_panel_v2, dense_matched_panel_v2, measurements,
and margin_schematic_v2. Dense/reference/schematic visual checks completed;
final four-treatment measurement-chart sidecar review timed out, not claimed done.
Existing tests/test_skin_contacts.py7OK; not new optimizer/performance acceptance.
FINAL_EVIDENCE.json:2345scoped checks194immutable hashpairs MATCH, seven archived
solver-generation/live-source differences explicit, performance_accepted false.
Initial provisional reconciler waited on missing extra-time output then completed;
schema probes/render option guesses and margin adapter failures retained/disclosed.
Live producer now records pass minima AFTER witness refresh and labels mixed
scaled constraints (dimensionless jerk ratios are NOT mm penetration); archived
trial minima remain untouched. No production/default, website or video promotion.
Full report/references/reproduction:lab/references/surface_contact_20261013/.
Next: robust original actuation, total-path motion/collision no-regression, feasible
source-boundary jets and left-hand defects jointly; then fixed+fresh song transfer.


## 2026-10-13 — Inner hinge bracket / per-diagonal warm measurement

New read-only reconstruction: 21 native/noncollocation sites, 28 held duties.
19/28 meet unchanged .001 normalized travel agreement on BOTH individual quad
triangulations; 14/28 meet inner .0004 radius and 13/28 meet signed endpoint
margin. Maximum error .0075262634; nine sampled depths all expose finite skin.
No sampled endpoint-positive false positives, but no continuous exposure proof.
The bracket is opt-in, no production/controller promotion. Paired equal-budget
trials and 81-site independent plan are in flight. Existing finite-surface project
verifier: 7 test_skin_contacts tests PASS; not playing acceptance.
See `lab/references/actuation_bracket_20261013/WARM_FINDING.md`, pinned measurements
and `WARM_DIAGNOSTIC_v2.png`. Read primary Gonzalez-Sanchez2019 excerpts: raw
coordinate jerk is only a same-clock relative guard, not naturalness/comfort.


## 2026-10-13 — Idle left hand: thumb-skin fold is posture-dependent

CPU crossings90→70→49→12→0 across static rest blends0/.25/.5/.75/1.
Actual Blender counts[90, 70, 49, 12, 0]. Original left hand has no
playing duty in frames40–45; no note suppression. Wrist/root/arm/time/scale fixed.
First-diagonal selected witnesses mostly finger1-2/metacarpal1. Existing rest
clears this static pose, not a source-connected trajectory. See IDLE_RESULT.md
and the actual skin panel; no production promotion or comfort claim.

## 2026-10-13 — Coordinated fold: temporal proxy rejected; idle interior gain

New declared idle41-site C2 interior: reference0/41 geometry-clear, thumb-only
rest41/41; full-surface crossing witnesses3636→0, max90→0. Actual selected
times[88,90,88]→[0,0,0], zero repaired instrument penetration; separate BOTH/MIXED
two-hand context zero self/interhand in those three repaired poses. No original
playing duty exists; nonthumb/wrist/root/key/time unchanged. Internal C2 and
.503358714 rad/s derivative hull are engineering evidence, not comfort or
continuous skin clearance. Repaired endpoints change exterior joins; extend
entry/exit windows and constrain the original source jets before integration.

Material-anchor static inward fold reduces roll11.7658→5.8893deg, yaw4deg, root
13.35287mm; actual selected RH pose clear, no resizing. Its bounded time-varying
single-static-target transplant fails: combined8/13→2/13 CPU, actual4/5→2/5;
maximum CPU penetration.007754681→2.334687629mm. Material point anchor error
1.33e-14mm is numerical, not physical precision. At midpoint thumb command
.944593936 vs inferred.935369945: error.009223991 against unchanged.001 gate;
key62 releasing solid penetration1.4253484mm. C2 + one anchored vertex does NOT
keep a finite pad engaged or follow changed neighbor keys. Reject transplant;
next use shared temporal coefficients with all held/release duties, unchanged
key commands, finite skin support, source joins, anatomy and solid constraints.

Equal-budget continued control59/81 vs bracket57/81; held78/103 vs80/103,
release33/34 both, motion no-regressionfalse. Actual selected RH2/2 each cannot
override off-grid failures. Corrected immutable RESULT_v2.md fixes earlier media
attribution: review cuts triggered separate idle gain, NOT rejected bracket.
Original report/media unchanged. No production or performance promotion.

Fresh native .7284 smaller-hand Chopin source280–284s emitted96 native24fps
frames; rendered48 review12fps frames, fixed65mm camera, original archived
soundtrack offset. Full decode0 errors, explicit FAIL/not-integrated banner.
Human-likeness still problematic: left-hand strain, bulk/splay, open forearm.
No accepted whole suite rendition claimed. Archive1.0 is37.2872% larger linearly.
Seven explicit assets published and exact-byte HTTP checked on /band/#rig-realism.
Mini-viz three matched times and five STATIC poses explicitly distinguished.
Findings/science: lab/references/coordination_20261013/RESULT.md; corrected margin
report lab/references/actuation_bracket_20261013/RESULT_v2.md. Existing motion
verifier3 testsPASS; pipeline direct import failure repaired/resumed successfully.
Smoothness literature retained primary excerpts; raw jerk is not naturalness.


## 2026-10-13 — Working-hand transfer, fixed middle-finger obstruction and replay mismatch

New calibrated Chopin passage: thumb free while original little finger holds44.
Rest transfer fails: full-rest crossings126→52 but pen1.238→2.528mm;0/5 playing.
Collision-aware shared thumb offset, actual Blender crossings[0,48,78]→[0,0,4].
57-site independent saved-native replay: crossings1826→263, clear0→8, but16 key
regressions up to.531878mm; hold0/57 both, release13/13 both. Native96-frame
invariants retain wrist/root/RH/body/active fingers/keys/ledger/clock/scale.
At native64, fixed middle fingertip vertex1107/key49 depth1.238344mm has zero
thumb influence and unchanged position: no thumb-only articulation can repair it.
Sampled quintic perturbation is NOT C2 native replay; numerical RMS speed+11.03%
and jerk+43.86%. Primary Furuya2011 abstract/methods pinned; right-hand single-note
(no chord) study cannot validate this left-hand held-bass pose or numeric guards.
New matched mini-viz + dense chart + report published. No new improved Chopin
roughcut: geometry/motion no-regression fails. Actual audits intentionally exit2.
Existing hand_constraints8OK after library edits, not playing acceptance.
See lab/references/free_thumb_transfer_20261014/RESULT.md. Next joint middle/
little/thumb source-duty solve with actual C2 emitted evaluator and inward turn.


## 2026-10-14 — Short-hand anatomy guard and witness-refresh failure attribution

Old level-palm path attempt stopped: native65 exact coordinate/skin replay of old
seed has18 current self crossings and key44 skin depth.44134589, not historical
0/.93983773. Active short-fingers-v1 anatomy differs; historical source untagged.
MODEL_BLOCKER explicitly invalidates cross-anatomy comparison. New shared model
guard rejects old source before CPU/actual-duty geometry audit; renderer already
had guard. Historical artifacts not relabelled/overwritten.

Fresh short-hand front-region source frame0, index-owned44/source1610,280s:
2 passes discover449 key triangle witnesses only after final optimization.
New history fields optimized_triangle_constraints/new_triangle_constraints;
runner --passes3. Same source/key plan/clock/model, locked roll,50 iterations/pass.
Third actual penetration.7517565→.0909359mm (87.90% less), triangles449→42.
Fourth regresses4.9816746mm/3151,54.78x third. Same-hand self0 all3; original
hold FAIL all3 due overtravel below stop despite depth1 match/support both.
Proxy third-.207136mm, max neighboring joint speed11.996247rad/s against12 gate.
Four-pass used constraints[0,0,449,488]; new pairs[0,449,39,2879]. More passes
not monotone. No repair inserted;0 chronological frames repaired. Explicit
reconstruction of rejected states for static actual review only.
Blender full topology parity3/3,max error.000859118mm; actual audit exits2,
playing0/3.10 existing skin-contact testsOK; pose_io3OK; no naturalness pass.
Vision prefers third-pass silhouette slightly; cannot reliably see penetration
at matched framing. Not movement review. Report/exclusive evidence:
lab/references/short_hand_witness_20261014/RESULT.md;
artifacts/realism/short_hand_witness_review_v1/COMPARISON.json,ACTUAL.json,
PARITY.json,REJECTED_WITNESS_PANEL.png. Next bounded feasibility restoration/
feasibility-loss fallback, not blind extra pass, then fresh pre-crop boundary
preparation and full chronological/off-grid/actual motion gates.


## 2026-10-14 — Bounded short-hand restoration clears L static duty; movement/R still fail

New warm/cold bounded feasibility at original frame0 L: both geometric solver
accepted, full CPU key triangles/self0, pen0. Warm old-three-pass seed max
following joint rate11.9962466→.5702129rad/s (95.2467% less), joint step
28.6389→1.36128deg, wrist secant.361843→.111226m/s. Cold source5.104196rad/s.
100 feasibility eval/pass,50 descent iterations,4 passes; source/notes/model
short-fingers-v1/.7284/wrist attitude/finite regions/rates unchanged. Existing
skin-contact10 testsOK53.922s; unclosed JSON warnings. Added history-only raw
incoming/seed/SLSQP feasibility and finite/bounds state; nonfinite regression
asserts fields. Production defaults/acceptance unchanged.
Geometry accepted is not actuation: proposed key44depth1 fails independent
.989725142 warm/.998657182 cold. Fixed owned distal skin derives achieved
warmdepth.989725142, unchanged pose; re-audit complete hand and original note
1610 Ldigit2 held pitch44 CPU PASS. Actual Blender full both-hand topology
parity max.000750255mm; actual L duty1/1, depth.989761323, triangles/self0,
residualpen.000316942mm within existing.01mm tolerance. Not exact zero.
Static matched overhead/oblique reviewed: less clumped/hooks; lateral thumb,
weak knuckle arch remain. No movement movie exported.
Source connection5 sites0/.25/.5/.75/1: only1 clear, self0/4/20/20/26, achieved
depth.989725/.913353/.835849/.757226/.679804. No CPU instrument pen all5;
low endpoint rates do not preserve held contact or folds.
Chronological CLI now opt-in feasibility-iterations(default0); real original
plan50iter/4pass/100feas run578.354s reaches Rframe0 rejection,0 completeframes.
Rvertexpen0,14keytriangles,504self,proxy-.000480195mm,rate11.732945. Bounded
fallback all4passes; raw first SLSQP-.007783→-2.751448mm, fourth-.323328→
-28.628358mm, retained bounded seed still rejected. Exit0 report not solve.
Report lab/references/short_hand_feasibility_20261014/RESULT.md + visual/brief;
evidence artifacts/realism/short_hand_feasibility_action_v1/{COMPARISON,ACTUAL,
PARITY,SOURCE_CONNECTION,BOUNDARY_RATES}.json; matched actual panels in
short_hand_feasibility_review_v1. No interhand/body/prior/continuous/comfort
certificate or production promotion. Next: restore R boundary, coordinated
source-neighbor contact/skin path and free thumb, then off-grid actual review.


## 2026-10-14 — ring-PIP branch and opposing fold rows (iteration 3)

See `references/short_hand_ring_branch_20261014/RESULT.md` and pinned
`COMPARISON.json`. Fresh R control exactly reproduces prior chronological report.
Nearly flat source ring SAT row needs +5.434 rad in its local linearization;
legal seed range 1.038004..1.797689. Paired quarter seed reduces crossings
504→345 and triangles14→12, independently reproduced on actual Blender;
held little-finger support fails, achieved depth .966599 vs proposed1.0.
Lower seed1195/49; upper-quarter579/44. All four trials reject.
Deepest residual rows primarily ring PIP skin; derivatives demand opposing
PIP directions. 12-row LP best common slack -.274903mm within legal bounds.
Local linear obstruction only, not global pose-impossibility proof.
Pre-existing tests.test_skin_contact:10 OK,53.765s. Actual gates source/quarter
both FAIL; parity both passes. Unchanged production solver/model/gates.
Do not promote quarter seed or infer elegance from static composition. Next
coordinated nonlinear ring-PIP/DIP branch restoration with original contact.


## 2026-10-14 — fresh free-digit neighbors surpass paired boundary blocker

`references/short_hand_free_window_20261014/RESULT.md` reports fresh comfort
thumb/ring window:paired native0..1 CPU and actual Blender5/5 sampled clear,
original L44/index,R68/little hold plus R67/ring release. Anatomy/scale/clock
and gates unchanged. Actual max signed pen .003920452mm within.01mm; no
penetrating vertices,triangles,self/interhand at those sites. Parity
.000932462mm max,56,338vertices/site. Joint ratesL.592698,R.883190rad/s.
Exterior join original frame2 fails4/5; no promotion. R window0..2 side
3/3endpoints,10/10sampled clear. L final idle is ineligible,not release fail.
Nonlinear ring old-witness search regresses472self/1037key triangles;
actual preserve-volume334self/12keytriangles remains invalid. Production
LBS unchanged. Static vision initial anatomy-change hallucination corrected;
only pose composition observations retained. Existing skin8tests OK and
key_actions11tests OK. Fresh right/left nine-frame when-unheld comfort trials
575/576 running; do not claim results from process exit.


## 2026-10-14 — release architecture isolated, paired native9 geometry

See references/short_hand_release_window_20261014/RESULT.md. Selective free
thumb/ring when-unheld comfort with R4passes/L6passes gives9/9CPU native clear
each; raw-paired-v2 correct solver-scenes actual9/9geometry, max pen0, parity
.000962602mm. Raw depth1 commands still mismatch~.99 skin, action not accepted.
Raw-paired-v1 omitted Lsolver key commands, L445/566triangles; negative retained.
Reconciled native R39/40 sample-visit geometry,25/27eligible; L32/40,18/20eligible
with zero failed Lnote duties.40visits=33unique sites. Rlittle lifts too early
segment2->3: .811/.622 held depth. Key-only no repair. Digit5-only event knot
1us before unchanged duty cutoff passes event .990396 and rates4.294/7.725,
but linear event path8/12geometry. Complete-skin key-curve ablation native R2/7
held vs event R7/7, both12/12geometry; L9/12key46hits persists.12siteCPU not
actual12 or all-time. Four selected actual eventsites pending591; hardened
merge prefix regression592 pending. Previous hardened actualprefix5/5clear.
Fresh/source discrete RMSjerkL1.43955/R2.56, no elegance claim. Matched native
static overhead+oblique renders16frames; visiontransport timeout, no qualitative
review. Parity content digest added, source-midrender changes refused; stale
pose and stale key-scene negatives rejected. No production controller/model
promotion. Testskey_actions11OK,skin8OK5.074s; nonexistenttest_skin_action import
failed and not counted.


### Release event actual follow-up completed

SelectedCPU indices2/4/6/9 from12siteevent-key path: actual Rgeometry4/4,
held3/3(.993937606,.990477832,.990437826),idle1; maxsignedpen.000391036mm
withinunchanged.01mm andzero triangles/self. ActualLgeometry3/4, key46
counterexample12triangles/.059397787mm despite originalL44releasefulfilled.
Pairedstricteligible2/4 dueidleLsite0/idleRsite3 andrealLcollision; notfour
duty failures. Parity.000944594mmmax,sourcecontentbound. No paired/alltime
acceptance. Hardenedmergeprefix regression592 stillpending.


### Final release checkpoint

Hardenedmergeprefix592 completesCPU5/5, unchangedtiming/rates/owners, no
productionpromotion. All launched release follow-up jobs finished. Current
reported findings and counterexamples pinned in release-window PROVENANCE.json
and FINAL_RESULT.json; no full-performance acceptance bound. Original named
settlement manifest -3 remains untouched; release follow-up uses a fresh name.


## 2026-10-14 — measured-skin floor beats old wrist-bump envelope (iteration 5)

Fresh shared-total-root C2 lift: same short-fingers-v1/.7284, guarded joint and
orientation path, original physical source duties/timestamps, exact entry/exit
and zero first-interval lift. Read old ring/nonlinear/preserve-volume failures;
no repeats. Initial zero-seed QP infeasible; independent LP finds preserving old
bump envelope needs3.461894754mm conservative Bernstein cap. Experimental4mm
fit wristjerk-.027196/accel+.087996 vs prior clear; broad audit stopped,not accepted.
Measured full-level2skin floors71sites max2.216320801mm incl.05mm pad; local
translational bisection heuristic ONLY, not contact/continuous certification.
Final3mmcap QP75iter, peak actual2.979577mm at.260130s. Wristaxis jerk
587.496554→468.374289(-20.276%), accel4.477925→4.221388(-5.729%). Joint metrics
unchanged:jerk2722.089357,accel30.674573; still prior10.661/11.556% less than
matched failing source. Wristjerk+.631%,accel+.863% vs matched failing source;
do not claim below-source wrist elegance. Exactwristpeak.375362096m/s; sample
joint7.512345017rad/s/wrist.374070525m/s. Internal lift C2 max1.82e-14(order2).
CPU16site screen + disjoint14/14/14/13 shards =71sites once each, allgeometry
clear,held10/10,release23/23. Merge reconstructs exactposes/keyscenes and refuses
stale hashes/disjointness mismatch. Actual Blender8/8geometry,held2/2release1/1,
zero keytriangles/self; signedvertex residual.000448652mm withinunchanged.01mm,
not exactzero. Fullboth-hand parity.000932462mmmax; no oppositehand collision
acceptance. Existingtest_rig_motion3OK.026s,oldJSON ResourceWarnings persist.
Rendered matched actual overhead+oblique, native9@24fps and33quarter-site4xslow;
ffprobe/full-decode receipts. Kimi sampled5each initialnative/slow +5widenedslow:
no clearlyvisible elegance gain,nostatedvisible regression; stiff free thumb and
spreadexit unchanged. Firstfinger-onlycamera clippedwrist; secondimmutable
widerbounds actualwrist+proximalhalf forearm confirmedreadable/unclipped. No
continuous human viewing/naturalness certificate; optionalcode reviewer timedout
without verdict. All launched final audit/render/merge jobs completed. No rig,
productionmodel/solver/timing/sound/showcase promotion. Exteriorjoins/interhand/
body/fullperformance remainunvalidated. Report references/short_hand_total_root_20261014/RESULT.md;
pinned evidence short_hand_total_root_measured_evidence_v1/{MERGED_CPU,PROVENANCE}.json.
Next: coordinated relaxed free-thumb and exit silhouette with original duties,
fullskin and unchanged exterior-neighbor preparation—not just another wrist bump.

## 2026-10-14 — Thumb-quality frontier: subtly quieter pose, proximal fold blocker

Distinct from the failed comfort windows: keep measured C2 wrist/index and original duties, perturb only the free thumb. Current q_rest already holds MCP at −10°; another rest blend cannot improve the visibly splayed source. Selected CMC-abduction −3° / IP-flexion +12° constant offset passes **71/71 CPU**, **10/10 held + 23/23 release**, and **6/6 exact actual-Blender sites** with **2/2 held + 2/2 release**. Zero key triangles/crossings; actual vertex residual max .000933 mm within unchanged .01 mm tolerance. Matched actual visual review sees subtle persistent less-splayed posture, still a rigid base. Material jerk essentially unchanged (whole-skin ratio .999899); no smoothness/elegance certificate.

Important negative control: IP-only +30° clears full 71-site geometry but is visually rejected as a hook. **+1° MCP** causes four crossings at each of three sites; corner/weight witnesses localize the new folds to mixed finger1-1/finger1-2 thumb/metacarpal skin rather than instrument or neighboring finger. Larger proximal variants give 40–108 crossings. Preserve witness tolerances, bind/anatomy and original duty ownership; next repair must address the local deformation before distributing curl, then blend at full-source joins. No production splicing/promotion: constant offset changes endpoints.

Detailed immutable research: `lab/references/short_hand_thumb_quality_20261014/RESULT.md`; source brief and reference beside it. Final checked union: `artifacts/realism/short_hand_thumb_quality_baseabd_evidence_v1/EVIDENCE.json`; matched actual views and exports: `short_hand_thumb_quality_baseabd_visual_v1`; fold witnesses: `short_hand_thumb_quality_mcp1_localization_v1`. Final explicit verifier: **THUMB_BASEABD_71_SITE_CPU_AND_SELECTED_ACTUAL_PASS; SUBTLE_VISUAL_IMPROVEMENT; NOT_PROMOTED**. Existing motion regression 3 OK. No source timing/scale/weights change; all work opt-in laboratory sources.


## 2026-10-14 — Coordinated thumb base: local fold avoidable without weight edit

New distinct frontier: full-existing-coordinate offset [-3,-3,+3,+12] degrees (CMC abd/flex, MCP/IP flex) permits proximal bend on unchanged anatomy/bind/weights. **71/71 CPU**, **10/10 held + 23/23 release**, **6/6 actual Blender** with **2/2 held + 2/2 release**; zero instrument triangles / same-hand crossings. Final source reconstructs every emitted frame, fixed 71-site union, original duties and parity lineage. Maximum actual vertex residual .000944744 mm, signed instrument residual .000448652 mm (unchanged tolerances; not exactzero).

77-proposal archived-pair prescreen has 67 old-pair-clear candidates; +3 CMC flex variant clears old pairs but makes **62 NEW crossings**. Completed negative control rejects it. Old-witness loss is not full-skin clearance. Selected -3 CMC flex succeeds without asset surgery.

Do not oversell elegance: compare with PREVIOUS SELECTED [-3,0,0,+12], not only uncorrected source. Matched actual still review says subtle/bordering ambiguous, no clear regression; closer thumb-side moving review remains necessary (targeted vision attempt timedout). Opposed CMC/MCP coordinates approximately cancel distal orientation: max distal edge difference .000001219 mm, tip translation1.48449 mm, max whole-surface displacement1.53821 mm. Kinematics v2 corrects v1 surface unit label; preserve v1, use v2 only. Whole-skin matched jerk ratio .9999903 vs uncorrected C2: no meaningful smoothness gain.

No production promotion/exteriorjoins/fullperformance/interhand/body acceptance. Report `lab/references/short_hand_thumb_coordinated_20261014/RESULT.md`; pinned gate `artifacts/realism/short_hand_thumb_coordinated_evidence_v1/EVIDENCE.json`; previous-selected matchedactual cover/movies `short_hand_thumb_coordinated_selected_visual_v1`. Explicit verifier: **COORDINATED_THUMB_71_CPU_6_ACTUAL_AND_ORIGINAL_DUTIES_PASS; NOT_PROMOTED**. Next: matched closer review and non-cancelling distal-curl redistribution, then full-source boundary constraints—not a bind-weight change based on the old isolated fold alone.


## 2026-10-14 — thumb bend distribution and reverse balance (iteration 8)

Initial fixed-distal-direction proximal transfer screened on complete skin: offsets
[-3,-3,6,9] entry clear but max edge turn17.83235 vs prior14.83235;
[-3,-3,9,6]/[-3,-3,12,3]/[-3,-6,9,9] give30/38/5crossings.
Not full-path negative controls. Selected reverse balance[-3,-3,1,9] versus
LATEST selected[-3,-3,3,12] reduces maxFK edge turn12.68–12.80% on71sites:
prior14.81563–14.83587deg, candidate12.937391–12.937622deg.
Whole skin max shift3.014091mm, tip2.929857mm, distal edge1.885490mm:
non-cancelling, not the initial fixed-distal-direction proposal.

Final exact recipe/hash/source-clock verification completed:71/71CPU geometry,
10/10holds23/23releases;6/6actualBlender geometry incloriginal duty neighbors,
2/2holds2/2releases2idle. Zero triangles/self crossings. Actualsignedresidual
.000448652mm/parity.000944744mm withinunchanged.01mm.214frames reconstruct
exactly; original model/bind/roots/otherdigits/keys/time preserved.

Matched161site480Hzmaterialgrid versuslatestselected: whole-skinjerkratio
1.000061407,thumbdistal1.000822149,index1.0; no smoothnessgain.
Closerwholehand+thumbsideactualrender132frames; successful960x590stillreview
sees subtly lesskinked, ambiguous, noobvious regression.5samplemovingreview
transporttimeout after2attempts; no movingperceptual verdict.132renders,
H2641920x1180at24fps63/39frames2.625/1.625s,full decode zeroerrors;
30diagnosticboundaryholdframesnotphysicalperformance.3existingmotiontestsOK
with preexistingResourceWarnings. No production/controller/modelpromotion.
Merger-onlymoviepathfix keeps originalpreparerhash/bytes separate; earlier
artifactsand settlementmanifests unchanged. Canonicalresult:
BEND_BALANCE_71_CPU_6_ACTUAL_ORIGINAL_DUTIES_EXACT_RECONSTRUCTION_PASS; NOT_PROMOTED.
Report references/short_hand_thumb_bend_balance_20261014/RESULT.md;
evidence artifacts/realism/short_hand_thumb_bend_balance_evidence_v1/EVIDENCE.json.
Next sourceboundary-matched materialjerkand purposefulwrist/armphraseoptimization,
not more static cancellation. Joins/continuous/interhand/body/fullscoreunaccepted.

## 2026-10-14: bounded material transport continuation — local sampled pass
Completed the frozen interrupted XY wrist-transport experiment via new
lab/short_hand_material_transport_finish.py. Interrupted CPU/render output archived
intact; only complete passing source-pinned receipts reused. Frozen fit/controller/
model/gates unchanged. Existing motion test entry point: 3 tests OK (preexisting
ResourceWarnings). Actual trial and exact evidence merger exited 0:
TRANSPORT_FINISH_LOCAL_SAMPLED_PASS; NOT_PERFORMANCE_ACCEPTANCE.
Original 71/71 CPU sites clear, zero sampled self/triangle crossings, 10/10 hold
and 23/23 release; 8/8 actual Blender sites clear, 2/2 hold +3/3 release.
Actual max penetration estimate .000448653mm; max vertex parity .000944744mm
(<unchanged .01mm). 150 exact frame reconstructions. Whole-skin jerk ratios
.935255571/.939511877 on 161/321 grids (6.05–6.47% decrease); acceleration
~.9481. Playing-index speed +.042%; not universal motion improvement.
Max XY root norm .697842417mm, no Z correction, exact joint angles/ownership/
right hand/source clock/music/duties; arm lengths retained. Correction C2 and
endpoint residuals pass, exterior source joins unvalidated.
132 actual renders /33 source sites. Paired H2641920x1180at24fps real/slow movies
39/63frames 1.625/2.625s; each includes30 diagnostic boundary-holdframes.
Full decodes clean. Two sidecar sampled-frame reviews include repeated source
times; no continuous moving naturalness verdict. No detectable sampled visual
regression, no perceptible submillimeter benefit; projection crowding/contact
ambiguity persists. Stage preview queued, operator review not assumed.
No production/controller/model promotion. Continuous/interhand/body/fullscore
unaccepted. Next full source-entry/exit/release dynamics +adaptive clearance,
then purposeful wrist/arm phrase work rather than another static cancellation.
Report references/short_hand_material_transport_20261014/RESULT.md;
evidence artifacts/realism/short_hand_material_transport_evidence_v1/EVIDENCE.json.

## 2026-10-14 model-swap checkpoint: fresh minute and timestamp request
Operator requested new 60s rough, then model-swap handoff and visible timestamps.
New lab/rough_piano_minute.py starts one continuous260–320s short-fingers-v1
.7284 solve at24fps/1440frames, draft4whole-hand/6finger/0ease budget; original
performed notes/audio/source holds retained. Existing test_piano_plan.py15testsOK.
Harness job713 still running at handoff, no saved animation/frames/movie yet;
DO NOT modify its pinned source or blindly duplicate the solve.
Target artifacts/realism/piano_rough_60s_20261014_v1/.
New lab/piano_video_timestamps.py independently adds CLIP/SCORE HH:MM:SS:FF
and zero-based frame/fps overlay; preserves audio and verifies export/decode.
nohup waiter PID2508876 waits for minute RECEIPT.json, then writes
PIANO_ROUGH_60S_TIMESTAMPED.mp4 + .TIMESTAMPS.json; score starts260s.
Both short comparison_real/slow_timestamped.mp4 already export-verified;
39/63frames,1.625/2.625s,1920x1180at24fps,clean decodes. Overlay actual OCR
CLIP00:00:01:14 +FRAME0038/24fps consistent/legible, below playing hands.
Short diagnostic playback clocks are not score clocks due boundary holds.
Detailed active-job/status/commands handoff: /home/frosty40/h3/HANDOFF_20261014_piano.md.
Minute completion/framing/visible timestamps remain pending; no perfect-play
or production acceptance claimed.


## 2026-10-15 — source-duty hierarchy v1 rejected; downstream loss localized

See `artifacts/realism/PIANO_HIERARCHY_20261015_REPORT.md` and
`piano_hierarchy_comparison_20261015.json`. New experimental whole-hand duty-first
solve (not production) gains onsets13→17/20,9→12/15,4→6/12 on matched2s
Burgmüller/Clementi/newMozart176.25s. Holds49→55/65,34→46/60,20→29/49.
Reject all3 for penetration/reach/jerk/reversal regressions;8 existing constraint
tests green with wrapper. Traces: visible duty targets under3mm passA lost after
smoothed-root/fixed-finger refine45/62 and38/51. Burg L index source10.5569973,
pitch59: .43774→20.8095→27.024mm; root-only replay6.69774mm. Not an isolated
smoothing-only attribution or contact-rate claim. Review also found clipping
invalidates nullspace guarantee, secondary can worsen coupling/thumb orientation,
and nested-wrapper restore unsafe. Frozen rejected v1 SHAf2a53b4fce3327b63ebe704bc0c769cc2c0648cdcc9d189ca95a643634d532ab.
Actual matched Mozart MPFB render48frames each,2s24fps1920×600silent comparison,
full decode clean;3pair stills+5video samples do not show naturalness gain or
validate exact skin/continuous motion. Production, model, source and prior minute
unchanged. Latest handoff supersedes older minute-pending statements. Next is
contact-constrained temporal wrist/hand path, not more press weight. No jobs left.


## 15 October: temporal root continuation — measured, not promoted

See `artifacts/realism/PIANO_TEMPORAL_ROOT_20261015_REPORT.md` (source/measurement details).
- Correctness fix in piano.py `_solve_frame`: QP seeds only first R/L visit; second retains same-frame solve. Physical motion history unchanged. Existing hand constraint tests8/8OK; focused seed semantics3/3OK. Tiny motion differences, no onset/hold gains; not a naturalness win. No other production change this iteration.
- Isolated weak FINGER_PRIOR .005→.00002 rejected: Burg holds49→50/65 but p95jerk136→316; Brahms30→29/185 and169→340. Default prior untouched.
- Isolated bounded temporally regularized root translation (fixed rotations, +/-6mm each coordinate, zero first/last2corrections), native downstream solve preserved. Burg9.473664s: onsets13→19/20,holds49→60/65 BUT pen184→231,max11.5→17.09mm,jerk136→199. Previously unused Brahms205.125s(seed2026101506):onsets7/17 unchanged,holds30→34/185 BUT pen197→340,jerk169→240. Both rejected. Brahms window now USED, not a new holdout.
- New collision metric audit proves hard capsule QA and native ellipse/soft-heightfield residual differ on identical exported FK (0mm chain discrepancy). Visible Burg capsule117→139 vs native31→91/480; Brahms102→168 vs97→235/480. Candidate loses even under native residual, so do not use mismatch to relax rejection. Worst Burg refit native site is idle left middle finger at9.931997333s (8.622mm residual). Neither proxy is rendered skin.
- New actual matched Blender clip `artifacts/realism/temporal_root_20261015/comparison.mp4`:48frames24fps2s1920x680,clip/score/frame clocks,silent,decode clean.96newsourceframes. Sampled still/video reviews:no convincing naturalness improvement; curl/thumb/occluded contact problems persist. Root rotations exactly identical despite sidecar guesses. No continuous-speed human or exact-skin approval.
- Jobs749–754finished. Existing minute, mesh/model, settings, websites unchanged. No commit/push. Next: coupled temporal per-duty contact+idle-digit clearance on one finite-surface geometry, not another blind wrist/weight tweak.


## Latest — idle-coordinate temporal repair, 15 October

New mechanism: opt-in offline native-joint track repair with exact assigned-digit/wrist/arm/source/key preservation; all-frame actual-surface vertex guards plus native/capsule/reversal/jerk/speed checks. Default motion/model/minute/site unchanged. Canonical report: `rig_realism/artifacts/realism/PIANO_IDLE_CLEARANCE_20261015_REPORT.md`; compact evidence: `rig_realism/artifacts/realism/piano_idle_clearance_comparison_20261015.json`.

- v4 Burgmüller/Brahms/fresh Chopin idle native violations67→41,96→54,10→5; p95pad jerk198.74→168.80,240.14→223.50,213.43→210.60. Contacts unchanged19/20+60/65,7/17+34/185,5/16+35/238. First two are repair of PRIOR experimental root outputs, not a default-motion win. Chopin seed2026101507,start97.2397708333 is new default-source input; now seen.
- 48/48frames both-hand level2actualsurface audits reduce penetrating vertices8133→4889,37775→33261,4406→4308. ActualBlender level2parity four changed sites max0.000894mm<0.01mm. Bounded idle contract passes, NOT performance acceptance.
- NOT promoted: p95joint angular speed increases in all3; Chopin local triangle/box pairs+36 despite lower total; Brahms per-hand-frame vertex depth+0.00627mm within declared0.01mmguard. Playing-finger failures and severe inherited Chopin selfcollision remain.
- v1collision-only smoother worsened jerk; v2pad smoothing increased reversals/selfoverlap; v3native hardguards missed0.193mmactualsurface regression. Sources/evidence preserved; v4adds all-frame surfaceguard rather than relaxing criteria.
- Actual96newBlenderframes,2s48f24fpsmatchedtimestampedvideo at `rig_realism/artifacts/realism/idle_clearance_visual_20261015/comparison.mp4`,full decode/exportcheck passed,presented. Visual/framing/naturalness review unavailable: both image and video sidecar requests transport timed out. No visual approval claimed.
- Existing8handconstraint testsOK before later numerical revisions; existing1skintranslation testOK on final workspace. Initial typo unittest class and wrong paritylevel command failures retained; corrected entry/level2checks pass. No full-suite claim.
- Next: constrain jointspeed distributions and triangle/solid collisions; then active-contact/root/arm/release coordination with actualskin. Obtain working normal-speed visualreview before any naturalness promotion. All experiment/render jobs ended; no newminute producer.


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

## 2026-10-15 / loop iteration6 — preparation manifold, shallow-curl obstacle
See `../../reports/research-af3e49db0c75553c455f4800ab46a44d-6.md` for commands and evidence.
New lab source: piano_phase_boundary_audit.py, piano_contact_preparation.py, piano_preparation_failure_probe.py, piano_preparation_review.py, piano_preparation_summary.py. Extended piano_phase_skin_refit.py with rest preparations, finite y corridors, native active-coordinate selection preserving seed root attitude, optional exact L2 triangle/SAT guards. Transition probe now catches off-duty key travel and exact source boundaries; quintic analytic speed/acceleration/jerk diagnostics added.
Positive local witness: phase_rest_approach_20261015_correct/AUDIT,9/9 hold/self/instrument/off-duty gates,9.06365 rad/s over .125s; visual hook rejected. Shallow endpoint: phase_rest_shallow_triangle_20261015_fixed/INDEPENDENT.json all7 static gates, actual Blender parity .00070246mm. Shallow path: phase_shallow_approach_20261015/AUDIT rejected due MIDI75 .846997/.948516 at two interior samples despite both endpoints clear and no instrument intersection in achieved moving-key scene.
Key discovery: surface face, not vertex, pierces black-key footprint. Exact measurement in phase_rest_triangle_blind_spot_20261015.json. Triangle SAT guards fixed endpoint; need path-level guards.
Boundary predicate inconsistency documented separately; no naturalness or continuous proof, no source joins, no production promotion. Existing test logs: phase_boundary_20261015_tests.log(11), phase_rest_constraint_tests_20261015.log(8), phase_rest_triangle_tests_20261015.log(8).


## 2026-10-15 — loop iteration 7, curved preparation rejected; new ring-fold and source-join witnesses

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


### Iteration 8 continuation — new cooperative result, NOT promoted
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


## 2026-10-15 — Endpoint-speed reachability grade (fixed Burgmüller graph)

Added `MatrixResult.reachability` in `blockout/rig/hand_potential.py`: necessary
endpoint-displacement speed bounds, first relaxed disconnection and global
minimax bound, retaining unary gates and held ownership. Admission/limits/source
notes unchanged. Existing test entry point `tests.test_hand_potential`: 20 tests
passed (16 retained + 4 diagnostic cases), exit zero.

`lab.piano_speed_reachability` replayed frozen 17-layer/1,068-pose five-note graph,
matched all unary costs and admitted edge motion costs, checked MIDI/model
provenance; native geometry not rerun, original static mask reused. Six local
boundaries speed-impossible for ANY differentiable interpolant between the
frozen poses. First 2→3 (21.316 ms): best ratio 2.015784, thumb flexion 0.515622 rad
requires average 24.1894 rad/s against 12. Global connected minimax ratio
2.235808. Mandatory stops alone cannot explain/fix this failure. Next target:
bounded backward-conditioned early preparation with original contacts/gates;
not relaxed speed limits or learned score tuning.

Results: `lab/HAND_SPEED_REACHABILITY_RESULTS_20261015.md`; API:
`lab/HAND_SPEED_REACHABILITY_API.md`; machine data:
`artifacts/realism/piano_speed_reachability_20261015/RESULT.json`. No motion or
performance acceptance; full skin/interhand/arm/naturalness remain unvalidated.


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


## 2026-10-15 — bounded joint positions constrain anchor velocity

Added an opt-in finite-horizon braking-envelope classifier on explicitly selected
all-time coordinate limits, after shared scalar velocity support. Native audit
uses anatomical joints only, not wrist search bounds. Frozen passage: original
555→540, expanded 2831→2597 (15/234 additional local triple rejections). Independent
64-step direct-envelope bisection reproduced every per-centre count; source/input
hashes retained. Saved unary and originally admitted transition costs reproduced;
9 existing continuity tests OK. New branch measured by frozen/independent replay,
not new test fixtures. No native geometry rerun, no performance acceptance.
At expanded centre14 states92→78→34, native coordinate6 is at its upper bound but
shared velocity is [-8,-3.86155]; incoming excursion exceeds limit by >=.03727888rad.
First connected-graph failure remains layer3. Next prioritize endpoint-pair
velocity consistency and coordinated candidate neighborhoods, not more local
filters alone. Full report/API: HAND_POSITION_BOUNDED_CONTINUITY_RESULTS_20261015.md
and HAND_POSITION_BOUNDED_CONTINUITY_API.md. Data:
artifacts/realism/piano_position_bounded_continuity_20261015/.

### 2026-10-15 — rigid-wrist preparation proposals (iteration 6)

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

## 2026-10-15: C2 coordinated-contact patch (iteration 10)
See `HAND_C2_PREPARATION_RESULTS_20261015.md` and `HAND_C2_PREPARATION_API.md`.
Saved nonconverged 4-anchor iterate: polynomial speed .508307, acceleration .535030
including wrist-vector grade, no held-contact losses at 3075 dense sample sites,
but collision rejection at all sites and idle digit3/pitch72 + digit4/pitch74
unowned depression in recovery. Exact frozen-angle transport witness identifies
world-pad displacement from wrist movement; next proposal must lift idle digits
and constrain native envelopes, not merely smooth the two active fingers.
16/16 local evidence assertions; not performance/canonical acceptance. All prior
sources, candidates, clock, costs and gates preserved. No production planner change.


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

## 2026-10-15 iteration19: continuous unintended-key depression

Added research-only `interval_depression.py` and measurement/evidence runners.
Saved seed+anchored smoother certify40/40 digit/permission-window grades with
842processed cells/441leaves. Important new schedule fact: segment0 contains
pitch71 middle permission start1.647628s; split outward original Bernstein
controls instead of assuming a segment-wide midpoint permission. First run39/1
unresolved; deeper budget40/0; both retained. Independent native emitter replay
3096poses/1362240digit-key sites0unintended failures;2permission-removal constant
controls reproduced.8preexisting regressions,3451local evidence assertions,
31archived input/source references; no soundness/host acceptance inference.
No saved motion/policy/tolerance change. Exact-real QA pad/halftravel rule NOT
zero physical contact, robust/native-roundoff/full-skin/audio/grace acceptance.
API HAND_INTERVAL_DEPRESSION_API.md; full report ../reports/
research-8a2a18da4e033b73b41ee5fe5d914f8b-19.md (workspace reports/).
Next nonvacuous thumb-bearing actuation orientation gate then uncertainty study.

## 2026-10-15 iteration20 — continuous anatomical thumb-facing subgrade (local reported evidence)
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
