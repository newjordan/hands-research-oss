# Piano model-swap handoff — 2026-10-14

## Operator requests / immediate priority

1. Continue piano work toward perfect playing: no finger crossing, hand clipping, or unnatural movement.
2. Deliver a **new rough render, one minute long**.
3. Prepare this handoff for a model swap.
4. **Put timestamps on the videos.** Use visible playback time and frame indices; the new continuous minute also gets original performed-score time.

The minute is NOT finished as of this handoff. Do not claim delivery, acceptance, or complete verification before the actual artifacts exist. Continue the active job rather than start a duplicate solve. Two short timestamped diagnostic previews are already completed and verified.

## Workspace / environment

- Workspace: `/home/frosty40/h3` (folder, no root Git repo).
- Actual piano repository: `/home/frosty40/h3/rig_realism`; already extensively dirty before this session. Do not reset unrelated edits.
- Local origin `/home/frosty40/h3b_wrist`; GitHub remote `github` points to `newjordan/h3_band_TFCV`. No push/publication requested or performed. Root work_landing proposed internal-dev, but user did not confirm the work context; don't treat it as confirmed remote authorization.
- Repo HEAD observed: `7f74e80 Catch mixed quad skin folds and verify a staged right-hand repair`.
- Python from repo: `../mv_tools/.venv/bin/python` (Python 3.13).
- Blender `/usr/bin/blender` 4.0.2; FFmpeg available.
- Set `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 HAND_SCALE=.7284` for piano jobs. Native hand model `short-fingers-v1`.
- Motion-engineering skill connection points outside bounded read_file scope; its full SKILL.md and production reference were read using shell. No self-maintenance work needed.

## Running fresh 60-second rough render — IMPORTANT

Harness **job 713**, wrapper PID reported `2435628`, Python PID initially `2435632`.
Last actual `proc_wait(713)` result: **running**, about 18 minutes after background handoff. It has printed `FRESH_MINUTE_SOLVE_STARTED 260.0 60s, 1440 visible frames`; no solve completion/error yet. Foreground shell initially ran 600 seconds before background handoff, so apparent job uptime is not the total compute duration. This solver is slow; do not confuse silence with success or failure.

Command already running, from repository:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 \
  ../mv_tools/.venv/bin/python -m unittest discover -s tests -p 'test_piano_plan.py' -v && \
  ../mv_tools/.venv/bin/python -u -m lab.rough_piano_minute \
  --start 260 --out artifacts/realism/piano_rough_60s_20261014_v1
```

**Existing test entry point passed: 15 tests, OK**, 0.372 seconds, preexisting ResourceWarnings. No need to stack additional overlapping test suites.

Runner: `lab/rough_piano_minute.py` (new untracked source).

- Real continuous source seconds **260–320**, not a loop/slow-motion stretch/old-video reuse.
- Current `.7284` short-fingers-v1 model and unmodified keyboard.
- **1,440 newly solved/rendered frames**, 24 fps, 1280×720, exactly 60 seconds.
- Draft solver budget is explicitly reduced to 4 whole-hand iterations, 6 finger iterations, 0 ragdoll ease passes. It enables FREE_CONTROL/FINGER_CONTINUITY/SOLVED_FREE_CARRY/WRIST_CARRY. No production-global source modifications for these settings; changes exist only inside this process.
- Original performed note ledger is matched exactly against `artifacts/realism/performance_source_v19/notes.json`; original source holds retained. Audio is the matching original `ks.wav`, trimmed at 260 seconds.
- Physical warmup and one continuous solve, not independently restarted motion chunks.
- Fixed elevated overhead perspective camera, body hidden, rough label. Eye Z=1.8m, lens42. Camera framing has NOT been visually reviewed yet because frames are not available.
- No claim of skin/contact/perfect-play acceptance. Draft solver can retain existing defects. Local subsecond wrist transport is **not** extended into this minute.

Output folder currently contains only `BRIEF.md`, `PROTOCOL.json`, `notes.json`, `timestamps.log`, `timestamps.pid`. No animation, render frames or minute MP4 exist at last check.

Expected milestones:

1. `performance.anim.json` and `SOLVE.json` (includes honest native QA and wrist/thumbnail posture audit; not acceptance).
2. `camera.anim.json`, `render.log`, `frames/f_00000.png` ... `f_01439.png`.
3. `PIANO_ROUGH_60S.mp4` (plain rough export, before added clocks).
4. `RECEIPT.json` with `status=rough_render_export_verified`, video hashes, ffprobe, zero full-decode errors. The runner rejects altered source hashes at the end.

**Do not edit `lab/rough_piano_minute.py`, piano/rig/model/renderer source or original audio while this process is running**. Their hashes were pinned in PROTOCOL.json; changing them causes final source-integrity rejection. Timestamp addition deliberately uses a separate process/source.

### Timestamp process already queued for the minute

`lab/piano_video_timestamps.py` (new source) exports clip HH:MM:SS:FF, original score HH:MM:SS:FF, zero-based frame index, fps. Non-drop frame at24fps. Copies audio unchanged, verifies fps/frame count/duration/hash and full decode.

A `nohup` waiter has been started, PID **2508876**, recorded in:

- `artifacts/realism/piano_rough_60s_20261014_v1/timestamps.pid`
- `artifacts/realism/piano_rough_60s_20261014_v1/timestamps.log`

Last log: `TIMESTAMP_EXPORT_WAITING_FOR_VERIFIED_RENDER .../RECEIPT.json`.
It waits up to 6 hours for the verified renderer receipt, validates the plain movie's SHA and source clock, then produces:

- **`PIANO_ROUGH_60S_TIMESTAMPED.mp4`** — requested final delivery.
- `PIANO_ROUGH_60S_TIMESTAMPED.TIMESTAMPS.json` — final export verification.

CLIP begins00:00:00:00; SCORE begins00:04:20:00. Frame0 is score260.000s; frame1439 is score319.958333s. Duration60s, no padded boundary holds in the minute.

Queued command (DO NOT blindly run a duplicate if waiter remains alive):

```bash
../mv_tools/.venv/bin/python -u -m lab.piano_video_timestamps \
 --video artifacts/realism/piano_rough_60s_20261014_v1/PIANO_ROUGH_60S.mp4 \
 --out artifacts/realism/piano_rough_60s_20261014_v1/PIANO_ROUGH_60S_TIMESTAMPED.mp4 \
 --source-start 260 --fps 24 --expect-seconds 60 \
 --ready-receipt artifacts/realism/piano_rough_60s_20261014_v1/RECEIPT.json \
 --wait-seconds 21600
```

### First actions after model swap

1. `proc_wait` job713 if still reachable. Read timestamp log and output milestones. There is no evidence yet that a cockpit model swap kills either job; check rather than assume.
2. Do NOT restart a still-running job or overwrite the pinned source.
3. If fresh frames exist, inspect opening, interior, ending and both-hand/framing defects. Check timestamp overlay readability on actual minute frames. Body/continuous clearance remain unvalidated.
4. Require both receipts, then present the **timestamped**60s movie using present(kind=video). Operator visual approval is not presumed.
5. Update this handoff/result/notebook with actual completion or error. If job failed, preserve partial output and diagnostic. The runner intentionally rejects preexisting out folders; a full fresh retry must use a new `..._v2` folder, not delete v1. If the solve finished but render failed, reuse saved motion rather than waste another solve; follow the renderer/encoder commands in the runner and keep original evidence honest.

## Completed timestamped short previews

Folder `artifacts/realism/short_hand_material_transport_visual_v1/`:

- `comparison_real_timestamped.mp4` —39frames,1.625s,24fps,1920×1180.
- `comparison_slow_timestamped.mp4` —63frames,2.625s,24fps,1920×1180.
- Matching `*.TIMESTAMPS.json` receipts: `status=timestamp_export_verified`, zero full-decode errors.
- `TIMESTAMP_REVIEW.png`: last real-time frame, machine-vision reviewed.

Actual OCR: `CLIP00:00:01:14`, `FRAME 0038 / 24 fps`, consistent at24fps, readable in the lower diagnostic gutter, not covering playing hands. Existing `Original time0.333333s` label is separate. Short comparisons include diagnostic endpoint holds; their added clocks are **playback clocks**, NOT score clocks. Never map them as a continuous musical minute.

The previous (non-timestamped) real-time comparison was queued in Stage. The new timestamped short comparison can be shown immediately. They do not satisfy the requested one-minute render.

## Completed piano improvement this session — bounded sampled win only

Finished previously interrupted material-transport experiment. New restartable runner:
`lab/short_hand_material_transport_finish.py`.
Result: `lab/references/short_hand_material_transport_20261014/RESULT.md`.
Brief: adjacent `BRIEF.md`. Notebook updated.
Canonical evidence: `artifacts/realism/short_hand_material_transport_evidence_v1/EVIDENCE.json`.
Harness job712 exited0; final marker `TRANSPORT_FINISH_LOCAL_SAMPLED_PASS; NOT_PERFORMANCE_ACCEPTANCE`.

-71/71 original CPU sites clear;0 sampled self/triangle crossings;10/10hold,23/23release duties retained.
-8/8selected actual-Blender sites clear;2/2hold,3/3release.
-Actual max instrument penetration estimate0.000448653mm; max Blender/CPU parity0.000944744mm (<unchanged0.01mm).
-150exact frozen candidate/prior reconstructions; source music/time/anatomy/key assignments/right hand unchanged.
-161/321independent material grids: whole-skin jerk ratios0.935255571/0.939511877, **6.05–6.47% decrease**; acceleration ratio~0.9481,~5.2% reduction.
-Max bounded XY root translation norm0.697842417mm, zero Z correction, identical finger angles/root rotations. Arm lengths preserved; max forearm translation-proxy residual0.453752117mm.
-Not universal improvement: playing-index speed rises~0.042%.
-Correction C2/boundary residuals pass, but full exterior source entry/exit joins not validated.
-132actual diagnostic renders at33source sites. Source window is only1/3second; previous short full native solves cover4seconds. None is a finished minute.
-Two vision-sidecar reviews showed no detectable regression and no perceptible submillimeter benefit; sampling repeated endpoints, so no continuous naturalness verdict. Skin crowding/black-key contact ambiguity and thumb posture concerns remain inherited.6-distinct-frame contact-sheet attempt was not completed because directory names differed; don't cite it as existing evidence.

No production/model/controller promotion. Fullscore/continuous/interhand/body/naturalness acceptance all remain open. Next meaningful improvement after rough delivery: source entry/exit/release trajectory matching and adaptive clearance, then purposeful wrist/arm phrasing, not more static cancellation.

## New/local files and verification summary

New source files:
- `rig_realism/lab/short_hand_material_transport_finish.py`
- `rig_realism/lab/rough_piano_minute.py`
- `rig_realism/lab/piano_video_timestamps.py`

Other edits: lab notebook; new transport brief/result; artifact receipts/reviews. No commits, pushes, publishing, or changes to production rig/model made this session.

Conclusive actual verification results:
- Existing `test_rig_motion.py`:3testsOK.
- Frozen material transport evidence gates:local sampled PASS, job712exit0.
- Existing `test_piano_plan.py`:15testsOK before starting minute.
- Both new timestamped short-video exports:PASS; full decodes clean; real-time overlay visually readable.

Pending: **minute solve/render, minute timestamp export, minute visual/framing review**, then presentation to operator. Test success is not render completion and is not perfect-play acceptance.


## 15 October continuation — authoritative latest state

See `rig_realism/artifacts/realism/PIANO_20261015_FINDINGS.md` for full exact results, cautions and next steps.

- Previous minute finished and was already on the actual Band site. Now timestamped (clip/score/frame), full decode verified, 60s/1440frames/24fps, original audio. Live site checked: https://toymaker.tail2d8af4.ts.net/band/#piano-status-rough-60s . This is the saved baseline, not a new accepted result. Chef site untouched.
- Correct baseline QA: 106/234 physical onsets, 1355/5435 valid scored hold frames. Native5336/6162 reach misses is assigned-frame QA including approach/release/warmup, not a hit rate. Exact skin/continuous clearance/naturalness remain unaccepted.
- Actual Blender rerendered consecutive1127/1128/1129 frames; machine vision confirms right outer finger far left of upper register target. No Blender MCP tool exposed; direct Blender used.
- Fresh songs/windows seed2026101502: Mozart Rondo240.5s; Rach Prelude71.2916667s;1.5s paired visible windows + physical warmup. Probe now matches draft settings and performed clock, rotates source windows, pins effective configuration/source identity; new audit includes pre-window held notes.
- Four interventions rejected, restored: bounded Gauss–Newton backtracking; pre-model planned wrist placement; release-aware learned anchors; current-duty lateral wrist placement. Full measurements in report and JSON; none shipped.
- Source-fidelity fix KEPT: strict attack preservation must disable expressive roll delays and sort strict groups chronologically. Regression failed (.005->.205s) then16/16plan tests green. All2046KSnotes exact(start,end,pitch); reversed onset groups10->0. Contacts unchanged KS/Mozart, but Rach native penetration142->207 as original duties reenter window. Do NOT call this a performance gain or no-regression visual improvement.
- Source307s: learned wrist x.139 vs plan.367, target.435; stale pre-release membership. Original pitches80/84/92 all pinky4; local102overlappingholdframes baseline0contacts,36/36frames impossible same-finger duties. Raw MIDI CC64none; max23overlapping notes. Keep source ledger immutable; pedal/release hypotheses separate and validated, never erase holds to improve scores.
- Fresh continuous source-faithful minute is job727, `rig_realism/artifacts/realism/piano_rough_60s_20261015_strict`, log adjacent `.log`. Pins source including piano.py/hand.py/renderer. DO NOT edit those files during job. 1440newframes+originalaudio+timestamp export queued. Process exit is not acceptance; require RECEIPT.json and timestamp receipt, independentQA, actual sampled visual inspection, then update site. No duplicate long solve.
- Remaining: raw-score fingering/physical-action infeasibility and contact/penetration/crossings. No perfect or whole-suite claim. Read source report; continue loop with unused songs, explicit gates, and actual measurement.


## Fresh-song continuation — 15 October

Seed 2026101503 introduced untuned Burgmüller Op.100 No.2 at 9.473664 s and Clementi Op.36 No.1 mvt.1 at 15.5769075 s (2 s, matched draft, warmup). Physical onsets 13/20 and 9/15; all original overlapping hold contacts 49/65 and 34/60; incoming 0/4 in Clementi. No same-finger hold conflicts or native crossings; penetration remains 184/221 frames, worst 11.5/15.3 mm. Mostly shallow pressing, not wrong-key XY on these misses. Report and failed two-start three-contact native chord witness (42.35/40.63 mm worst errors, not impossibility proof) published as diagnostics, not gains. Existing plan tests rerun:16/16 OK.

Minute job727 remains the only fresh minute producer; pinned sources must remain unchanged. Job730 is an isolated CONTACT_RECONCILE=0 causal ablation on the same Burgmüller window with StageTrace; it may NOT be adopted by itself, since removing collision reconciliation is not a physical solution. Its output is `burgmuller_reconcile_diagnostic.*`. Blender MCP lookup returned no tools this session; no MCP-use claim. Full details in `PIANO_20261015_FINDINGS.md`.


## Previous checkpoint — fresh minute delivered; phase trial rejected (15 October)

Supersedes all earlier minute-pending/job727instructions. Job727exited0; new continuous strict-source minute rendered/exported/timestamped/audited and is live:
https://toymaker.tail2d8af4.ts.net/band/#piano-status-rough-60s
Direct movie: https://toymaker.tail2d8af4.ts.net/band/media/piano_rough_60s_20261015_strict_timestamped.mp4

Actual export1280×720/24fps/1440frames/60.000s, original audio, zero full-decode errors, all pinned hashes unchanged. Live downloaded SHA matches `09730b4f8ad5f0f4f4752e607f807117c16e8279243729edf69f91f3aca58581`. Data and reviews under `rig_realism/artifacts/realism/piano_rough_60s_20261015_strict/`. Video presented in cockpit. **104/234onsets;1411/5435comparable scored-onset hold contacts;1416/5539all overlapping hold contacts;5/104incoming.** Native penetrating finger-frames2424,worst31.73mm,148crossed pairs;530visible frames of incompatible same-finger original holds. Not overall improved, not accepted. Still/sample review and4sample normal-speed46–49s excerpt show47s missed pinky, splayed/static hover and possible right forearm artifact; overhead cannot certify depression. No phase/static pose candidate in the video.

Research: Burgmüller/Clementi matched phase trial gains onsets13→14/20and9→13/15,holds49→50/65and34→46/60. New Czerny holdout seed2026101504at10.76922s gains10→11/16onsets,45→55/127holds;0/18incoming and13conflicting-hold frames retained. **Rejected for promotion:** worst Burgmüller penetration11.5→13.33mm; peak joint speed rises Clementi543→571andCzerny491→636deg/s; peak jerk rises onBurgmüller/Czerny. All gates/thresholds/source unchanged. `piano_strike_phase_comparison.json` and findings on website. These pieces/windows are now seen, not future heldout evidence.

Frozen A2 causal diagnostic: same-objective converged optimizer still misses. Remove idle/comfort alone gives0.215travel,still failure. Current-source-duty-only contact witness with same native joint/chronological and collision constraints reaches0.7794travel/zero sampled environment residual, but it drops soft preparation/idle/root/temporal preferences, so NOT a motion controller or clearance/naturalness certificate. Upcoming B2 receives0.956activation~99ms before onset and competes with currentA2; phase-aware hierarchy is next structural experiment. Preserve all feasible current holds, preparation in remaining freedom, whole-hand+arm continuity, rendered-skin/body gates. Do not ship the activation-only ablation.

New lab files: `piano_chord_witness.py`, `piano_shallow_press_objective.py`, `piano_phase_probe.py`, `piano_minute_status_publish.py`. Probe runner now accepts explicit experiment metadata before first report write and atomically publishes labeled partial snapshots; one argument parser and baseline activation restored in finally. Existing plan16/16andcontact13/13tests pass; targeted phase+runner contract checks pass (duplicate/--out=, no overwrite, failed solve restore). No production solver promotion this leg. No git commit/push. Blender MCP search returned no registered tools; actual Blender background render used, not MCP. No unobserved loop is claimed; all jobs727–738finished.


## LATEST — phase hierarchy measured; downstream contact loss localized (15 October, 01:30)

**No new production motion candidate accepted. Default solver/model and delivered minute remain unchanged.** Experiment: `rig_realism/lab/piano_contact_hierarchy.py`; report builder `lab/piano_hierarchy_report.py`. Results: `artifacts/realism/PIANO_HIERARCHY_20261015_REPORT.md`, `piano_hierarchy_comparison_20261015.json`, `PIANO_HIERARCHY_20261015_REVIEW.json` (all relative to rig_realism).

- Opt-in single-process source-time-duty contact-first whole-hand solve plus guarded secondary pad-nullspace proposal. Distinguishes preparation from held source notes. Same strict source, short-fingers-v1, scale .7284, motion bounds, physical warmup, matched controller settings. Existing `tests.test_hand_constraints` with wrapper installed: **8/8 green**, job739 exit0. Not whole-motion acceptance.
- Matched2s windows: Burgmüller9.473664s and Clementi15.5769075s (seed2026101503), previously unmeasured Mozart176.25s window (seed2026101505; baseline job742). Onsets13→17/20,9→12/15,4→6/12; original overlapping hold contacts49→55/65,34→46/60,20→29/49. All still fail.
- **REJECT all three:** penetration finger-frames184→202,221→169,97→105; max depth11.50→12.29,15.30→17.32,14.92→10.51mm. P95 pad jerk135.75→149.28,206.96→208.79,146.85→162.93m/s³. Joint reversals6→10,6→14,5→6. No joint-limit/12rad/s violations; those green checks do not excuse collision/jerk regressions.
- New localization, actual assigned source duties in **visible windows only**, not warmup: of62 Burgmüller passA targets under3mm,45 exceed3mm after wrist smoothing + fixed-wrist finger refine; Clementi38/51 lost. Not a contact fraction or proof smoothing alone causes all loss.
- Exact witness: Burgmüller L index, source10.556997333s, pitch59, **0.43774→20.80950→27.02398mm** passA/refine/final. Same target/root rotation. Wrist moves6.87785mm; root-only re-evaluation retaining passA joints gives6.69774mm. Finger refine introduces additional error; output repair worsens this sample.
- Actual matched Mozart Blender render48frames/treatment, side-by-side1920×600/24fps/2s, silent, full decode clean: `hierarchy_holdout_20261015_comparison.mp4` and `_panel.jpg`. Stage shown. Sidecar inspected3 still pairs+5 video samples: no demonstrated naturalness gain, contact occluded/low contrast. No continuous-speed human verdict or exact-skin validation. Not a new minute, not publicly published.
- Independent review found experimental limitations: clipped steps need not stay in contact nullspace; guards do not preserve every coupling/thumb objective term; overlapping wrapper contexts restore unsafely. Primary masking also recomputes self-priority. V1 stays frozen/rejected SHA`f2a53b4fce3327b63ebe704bc0c769cc2c0648cdcc9d189ca95a643634d532ab`; do not fix it silently and reuse old results.

Next: contact-constrained **temporal** wrist/hand refinement replacing unconstrained smoothing + frozen-root fingers, not more press gain or unsmoothed static pose splices. Preserve all feasible simultaneous source duties and source/motion/collision gates; rotate unused windows (Mozart176.25 now used). Fix reviewed issues in separately pinned version if reusing v1. Whole-song, exact skin, continuous collision, arm/body and graceful phrasing remain unaccepted. Jobs739–748 finished; no render job left from this checkpoint. No git commit/push or public publish.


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

### 2026-10-15 iteration6 continuation (do not repeat solved static-only searches)
Full new report `reports/research-af3e49db0c75553c455f4800ab46a44d-6.md`; inspect first. Local verified result:9/9 contact-preserving ring preparation with wrist/thumb fixed; actual render reveals hooked ring, not natural. New shallow-DIP endpoint is physically clean (7/7 static gates), but its straight quintic bridge still depresses neighboring D#5 at2/9 samples. Exact triangle SAT guards are now available in solve_site; use along a trajectory, not just endpoints. A distal ring face pierces black-key footprint without any vertex inside (-6.29248mm clipped gap); vertex guard cannot prevent this.
Exact-time source audit also finds an impossible existing predicate: key depth >=.8 for all half-open source duty times and <.5 otherwise requires a .3 jump at onset/release10.263136. Explicit physical attack/release mapping required, not silent tolerance/early release.
Current geometry/score unchanged; changes lab-only. No production promotion, no visual naturalness approval. Consolidation `cd rig_realism && OPENBLAS_NUM_THREADS=1 ../mv_tools/.venv/bin/python -m lab.piano_preparation_summary` checks real saved measurements. Shallow achieved-depth comparison displayed via Stage; initial hooked path video at artifacts/realism/phase_rest_approach_20261015_correct/AUDIT/REVIEW.mp4. Visual close-up rejects hooked endpoint; shallow comparison sidecar timed out. Full report separates measured geometry from hypotheses.


### Iteration 8 continuation — new cooperative result, NOT promoted
Distinct new direction: two native C2 modes sharing ring preparation with wrist translation + thumb, same endpoints/125ms clock/anatomy/duties. Projected candidate `rig_realism/artifacts/realism/cooperative_preparation_20261015_iter8_projected/`. Peak joint speed11.950313→5.933386rad/s, acceleration827.332624→161.370767rad/s², jerk245083.793824→15468.434933rad/s³ (−93.69%). Exact-bound-safe polynomial by removing only q2/q12 interior bump modes, not clipping/relaxation; analytic bounds0excess. Added wrist excursion peak1.29594mm. **17/17** independent samples pass all7 static gates incl A4hold (min.828624), mixed-quad self0, keyboardtri0, arm/bounds. Partial unassignedB4 max.174741, NOT zero accidental motion. **3/3 actual Blender** right-hand exports at u=.25/.5/.75: self0/keytri0, max vertex residual penetration.000120213mm, wholeCPU/Blender paritymax.000909429mm. Source-bound actual checker reproduces; existing native_joint_path7/7 + hand_constraints8/8.

Important regression: wrist/root integrated squared jerk26.983888→1401.705114m²/s⁵ (51.95×), joint equivalent693623719.351→8760824.834rad²/s⁵. Do NOT aggregate unlike units or call this total smoothness. Root-jerk guard needed. Actual matched Blender video3s384f128fps1440x600 labelled125ms repeats and4xslow, no endpoint freezes, decode0; presented. Sampled sidecar sees modest intermediate silhouette/coordination improvement, not convincing grace; parked idle digits persist. Root rotation identical interpolation (corrected review overinterpretation).

New context lower-bound: middle PIP q10, not ring, limits joins. Immediate frames14/19 need13.672/16.633rad/s mean. Even rest-to-rest C2 quintic anchors13/20 require12.246/15.758rad/s; first necessary passing anchors12/21 require8.755/10.592rad/s over.125seach (wider context9.973664–10.348664). Necessary only, no safe/contact/source-join proof. Next coupled wider window includes idle middle, holds and source transitions, simultaneous root+joint dynamic guards, dense/interhand+actual visual admission.

Oldv3 **65/65** completed: all6 non-bound gates pass incl self/key, but4bound failures u=.6875/.703125/.71875/.734375; analytic excess6.3325e-5rad. Oldthree actual selected right sites self0 (otherhand notadmitted). No rig/model/default/minute/site changes, no promotion/naturalness acceptance. All jobs finished or explicitly stopped; serial abandoned optimization and multiprocessing failure retained as failed attempts, not results. Canonical detailed report `reports/research-af3e49db0c75553c455f4800ab46a44d-8.md`, measured31-source hash summary beside it.
