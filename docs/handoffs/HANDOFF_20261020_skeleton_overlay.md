# Handoff 2026-10-20: skeleton hands over the stock hand; how clips join is the open question

## LATEST UPDATE — 20 Oct, 22:00: OUTPUT FAILED; NOTHING CURRENTLY RENDERING

- Corrected `ov_rach_s2_bgc` clip 1 finished at 20:11. Copied into workspace as
  `results/skeleton_piano/review_20261020/bg_corrected_c1.mp4` and queued in Stage (Glass controls not exposed).
  8-sample review: **REJECT** — rib/comb infill, ambiguous five digits, wire tips, membranous palm/wrist,
  unreliable key contact, changing topology. Fixing input pixels did not fix the generated hand.
- Operator rejected the site output as very bad. Corrected inflated claims on the private band site and rebuilt:
  orbit/high-camera/opening are labeled unvalidated or rejected, prominent quality correction added. Build/content
  assertions PASS. `suite4_OKGO` still absent. Nothing pushed publicly. Old manifest backed up locally.
- At 21:58 Comfy queue empty and probes9/client processes absent. Client log did not record completed clip 1;
  **s3c0_ds never started** (no run log/output). Do not claim the script is still running or advancing.
- Input test remains PASS, output remains FAIL. Need calibrated output-level anatomy/contact/timing/temporal
  identity/grace gates, not promotion based on input distributions or edge proximity. See latest NOTEBOOK entry.
- Lab correction committed in `~/h3b_pkg` after 9b6ddd9. User goal: scientific hand classifiers leading to
  perfect, graceful piano playing; current renders are not remotely there. No more suite promotion yet.

## LIVE UPDATE — 20 Oct, ~20:00 (supersedes “Running now” below)

- Resumed from the 19:45 handoff. Reviewed try 2 `ov_rach_s2_bg` clip 1: **REJECT**. Ribbed/comb infill persists,
  wire-like ends and ambiguous digit chains/contact. Fresh orbit is a comparison baseline, not an approved result.
- Found and fixed a concrete input defect: `overlap_plate` freed the hand box in the noise mask but still fed
  previous H3 hands to the VAE inside that box. It now restores the configured **hand-free** plate inside the box,
  holding previous H3 only outside. Ordinary full-frame overlap unchanged. Anatomy improvement is a hypothesis.
- Source + regression + notebook committed locally in `~/h3b_pkg`: **9b6ddd9**
  (`skeleton_piano: clear previous hands from fresh overlap plate`). Unrelated README/docs changes left alone.
- Targeted regression had intentional red (1 fail/1 pass), then **2 PASS**:
  `cd ~/h3b_pkg && ~/h3/mv_tools/.venv/bin/python -m unittest discover -s tests -p test_skeleton_piano_overlap.py -v`.
- Actual encoded corrected input **PASS**: box MAE to configured hand-free plate 1.4566/255, outside-box MAE to held
  H3 0.4765/255 (both <3). Report: `results/skeleton_piano/ov_rach_s2_bgc/input_verification.json`.
  First check mistakenly used stock-hand plate as reference; the successful check uses actual `plate_nohands`.
- Stopped only exact PIDs 781842/781844/901787 of the rejected `probes8` chain and interrupted its matching Comfy
  prompt `2c3c6e23-d126-474b-b22b-15e2605a2f10`. Preserved try 2 clip 1 locally for review. No other prompt interrupted.
- **RUNNING: `results/skeleton_piano/probes9.sh`, supervisor PID 929737**; log `probes9.log`.
  1. `run ov_rach_s2_bgc 2`: same clip 0 adopted, render ONLY corrected clip 1, not the entire orbit.
     Prompt **febbe789-4db7-4203-9e09-a737f8322d5a**, started 19:56:44, log `ov_rach_s2_bgc/run.log`.
  2. Then existing `s3c0_ds`: stock-hand depth as base + pose in ONE control, log `s3c0_ds/run.log`.
  Neither generated candidate has been approved; corrected clip was still rendering at this update.
- Review evidence: `results/skeleton_piano/review_20261020/`: `bg_try2_c1.mp4`, `review.json`,
  `rejected_vs_fresh_seams.jpg`, `baseline_seam_metrics.json`. Consecutive delivered-boundary review confirmed
  held scene reduces background/color reset but anatomy resets badly. Mean unwarped seam pixel difference:
  held try 2 17.89/255 vs fresh 24.09/255; NOT a note-accuracy/geometry-lock metric. Compare same source frames:
  previous dense 120 -> next source 124 (fresh local 0, overlapping local 9).
- **Next:** copy corrected H3 clip 1 from Comfy output into workspace for `video_look` (external paths rejected),
  inspect anatomy AND exact boundary, then evaluate `s3c0_ds` for hands + forearms. No presentation-ready claim.
  Whole-suite `S4X` recipe/gate unchanged; `suite4_OKGO` has NOT been created. Nothing pushed or published.

---

## Original 19:45 handoff (historical running status below is superseded)

The /loop "until the hands actually play the song perfectly" is armed. The deliverable is the **whole Knight's Suite
(take C19) on our camera edit** with H3 skeleton hands playing it, for the ComfyUI "Band Aid" presentation.

## The user's rules (in force)

- **Stock hand only.** Every H3 input comes from the stock MPFB2 hand at scale 1.0. The look comes only from the
  prompt and H3. Never feed look geometry (skeleton meshes, `--hand-style skeleton`) to H3. ("what the fuck did you do
  with making a skeleton rig? ... that undermines the entire purpose of the project which is the standard hand overlay
  system"). Skeleton geometry may be rendered only to *measure*.
- **Our camera angles.** "the full knights suite with our camera angles" = the C19 performance-cut edit
  `~/h3/hands_loop/action_20261017/suite_c19/render/edit_show.json` ("the edit we have been using"). Swapping or
  ditching an angle is a dodge ("it's a problem you're ditching an angle"), but "I need real good results now ... work
  with what works, then we fix what doesn't".
- No paw ("no more paw!").
- Replace the look-geometry demos on the public Band Aid page ("replace them, that's very dumb and bad"). Show the
  user before anything goes public; push only when asked.
- The user suggested (19:10) "what about a depth map pass?" (tested, see below).
- Standing: commits as newjordan <11369410+newjordan@users.noreply.github.com>, no trailers; review every video before
  posting; never label own-renderer output as H3; kill by exact PID only; log findings in `lab/NOTEBOOK.md` + commit;
  never stop the /loop for questions.

## The recipe that works (overlay on the stock hand)

`~/h3b_pkg/h3_tools/skeleton_piano.py` (repo `~/h3b_pkg`, branch `comfy-plugin`, local commits, nothing pushed today):

- **Control:** the posed stock armature's 21 joints per hand + elbow through the shot camera (`blender_piano.py
  --pose2d`), drawn as an OpenPose hand (`h3_tools/pose_control.py`) over Canny edges of the keys. ComfyUI node:
  Blockout Pose Control.
- **Plate:** the piano with the rig hidden (`--hide hands`) at video_strength 0.88 (mode B).
- **Prompt:** the look first (`SKEL_LEAD`: "Two skeleton hands made only of bare ivory-white bone, with no skin...").
- **4x frame density** (`densify_take.py`; keep every 4th frame, sound slowed by atempo). At 24 fps H3 loses the hands;
  at 2x they come out half flesh.
- **124-frame clips.** 362-frame clips drift to flesh (unanchored) or to wire ghosts (anchored).
- Per clip: ~830-980 s of H3 on the GB10 (about 12 min of H3 per second of take). Blender running next to H3 slows it
  ~1.5x, so build inputs one shot ahead, not all at once.

## Today's findings (all in lab/NOTEBOOK.md)

| test | result |
|---|---|
| Rach opening, keyframe-chained clips (`rach_ch_final.mp4`, band site `rach-overlay`) | shot 1 (low, beside) good; orbit's 2nd half (camera behind the hand) = long **wire fingers**; shot 3 (across) small hands + **single-rod forearms** |
| high "both" camera at 4x, fresh clip (`s01x4p`, band site `high-cam`) | both skeleton hands on the keys where the rig's are: **high cameras work at 4x** (at 24 fps they gave open hands) |
| per-clip view words (`view_words`, run key `view_auto`) | **fix nothing on their own** (I first claimed they did; corrected on the site). Unanchored clip with OLD words (`s2c3_u`) = same full skeleton as with the new words. They only tint. "facing the pianist" painted a person, removed. |
| keyframe chain under a moving camera (`ov_rach_s2_cv`) | wire again. **The keyframe carries the look forward and bends it into wires as the view turns** |
| overlap: 9 held frames of the previous clip (`overlap`, lock head 3) (`ov_rach_s2_ov`) | seam smoother, but clip 2 = wire again. Anything that carries the previous look goes wire |
| **every clip fresh** (`ov_rach_s2_un`, band site `orbit-fresh`) | **full skeletons at every angle**, hands on the rig, the best orbit so far. But **the scene jumps at every seam** (candles, lamps, key colour, light) every 1.3 s |
| seam dimming in chains | luma drops ~10% in the first 2 latent frames after a keyframe (39.2 -> 37.4 -> 34.9) |
| shot 3: rig-free key edges + bone-width lines (`s3c0_w`) | the person behind the keys is gone (it came from the rig's **sleeve edges** in the control); forearms still single (thicker) bones |
| depth as a 2nd ControlNet patch at 0.5 (`s3c0_d`) | **no hands at all**, empty keyboard |
| held scene + fresh hand box, try 1 (`ov_rach_s2_bg`, box at denoise 1.0) | the scene carries over the seam (good), the hands came out ribbed/centipede bones + a pink blob (the box was pure noise, no plate under the hands) |

## Running now

`~/h3/results/skeleton_piano/probes8.sh` (log `probes8.log`, PID 781842):
1. **`ov_rach_s2_bg` try 2**: the orbit, clip 0 = the chain's; clips 1-4 each open 9 frames early on the previous
   clip's frames, held clean (lock head) except a box around both hands (`hands_box`, via the latent node's
   `face_box` at the plate's own strength 0.9921875), no keyframe. Clip 1 started 19:36; done ~20:40, then final +
   inside view. **Check:** does the scene hold across seams AND are the hands normal skeletons (not ribbed, not wire)?
   Compare with `ov_rach_s2_un` (fresh) at the same frames. Try 1's clip 1: `ov_rach_s2_bg/try1/`.
2. **`s3c0_ds`**: shot 3 clip 0 fresh, depth (fitted range 0.35-1.4 m) as the BASE of the one control with the joints
   drawn on it (`pose_control.py --base`). The user's depth idea, second form. ~20:55.

**`suite4_chain.sh` (PID 4063292) is waiting for `~/h3/results/skeleton_piano/suite4.go`.** Its `OVERLAP PROBE DONE`
gate is already met. **Do not create `suite4.go` yet.** The `S4X` runs (s4x_s00..39, 306 clips, ~70 h) are still
defined with `overlap=9` (the hard hold, which goes wire on moving cameras). Change `S4X` in `skeleton_piano.py` to the
winning join first (`bg_overlap=True` if try 2 works; else `chain=False`, no overlap), then create the flag. Inputs
for s4x_s00..s03 are built (with the old sleeve-carrying key edges; consider `posekeysn`, rig-free keys, for the
suite; the runner builds one shot ahead).

## Next decisions

1. **The join method** from try 2 vs fresh. If try 2 holds: `bg_overlap` for the suite. If the hands still go odd,
   options: a smaller held region (the node takes one box; a per-token mask input to `KSH3LipSyncLatent` in
   `~/comfyui-h3-audio/custom_nodes/ks_h3_lipsync.py` needs a container restart); or fresh clips with a steadier
   scene (a fixed backdrop in the Blender plate so every clip sees the same room).
2. **Across cameras (7 suite shots):** forearm rods. Candidates: depth (`s3c0_ds`), the rig-free keys (`posekeysn`)
   for every shot (removes sleeve ghosts), width lines (thicker but single bones).
3. **The Rachmaninoff opening** to show: shot 1 (`ov_rach_s1_ch`) + shot 2 by the winning join + shot 3 by the best
   across fix; then the page.
4. Then start the suite at 4x (~70 h; check the band site as it grows).

## Band Aid page (NOT pushed, NOT committed)

`~/h3b_pkg/docs/index.html` and `README.md` are rewritten locally for the stock-hand overlay: the graph (performer
outputs the hand-free plate and pose_json; Blockout Pose Control replaces Reference Edges), Demo (four looks
skeleton/monster/robot/real from `h3_tools/overlay_media.py`, all over the stock hand; paw dropped), How it works,
Results (bones on the rig 63%, keys 72%), Limitations. New media is in `docs/media/look*` (untracked). **Still to do:**
- The skeleton slot points to `media/rach_opening_h3.mp4`, `rach_opening_inside.mp4` and `rach_opening_poster.jpg`,
  which don't exist yet.
- **The caption is a literal `RACH_CAPTION` placeholder** (`<p class="cap" id="rach-cap">`).
- Remove the old look-geometry media (`kh111_*`, `ov125_*`, `skeleton_piano*.mp4`) when committing.
- The limitations text still says "Seen along the fingers ... H3 paints thin wire bones": update it to today's
  finding (chaining, not the view).
- The private preview Artifact https://claude.ai/artifact/Gc15UmS21freFSJaaGwDGX (published from the scratchpad copy
  `bandaid_docs/index.html` of the old page) still shows the T10 skeleton-geometry clip. Republish from the new page.
- Show the user, then commit, then push only when asked.

## Band site (tailnet, private)

https://toymaker.tail2d8af4.ts.net/band/ (`~/h3/results/band_site/web/manifest.json`, rebuild with
`python3 ~/h3/mv_tools/band_site.py`). Sections today: `orbit-fresh` (top), `high-cam`, `rach-overlay` (the full
13.4 s keyframe-chained opening + inside view, captioned with its flaws). Media is in `web/media/rach_ch/`.

## Tools added today (skeleton_piano.py unless noted)

- Run keys: `view_auto`, `overlap` (+ `overlap_strength`), `bg_overlap`, `chain`, `control_kind` (`posekeys`,
  `posekeysn` rig-free keys, `posekeysw`/`posekeysnw` width, `posedepth`), `control2_kind`/`control2_strength`,
  `depth_range`, `inputs_from`.
- CLI: `overlay RUN` (all inputs), `run RUN`, `final RUN` (overlap-aware trimmed joins), `inside RUN` (stock hand |
  control | H3), `controls RUN KIND` (control variants, depth), `adopt RUN FROM N` (reuse clips 0..N-1).
- `pose_control.py --width --depth --keys DIR --base DIR`; `overlay_media.py` (four looks); `h3audio_run.py` (both
  copies identical) `lock: {"head": h}` profile.
- Probes and scripts: `~/h3/results/skeleton_piano/probes*.sh`, `rach_*_chain.sh`, `suite4_*.sh`.

## Infra notes

- Container h3audio-comfy on 127.0.0.1:18191, NVFP4 matmul (`KS_H3_STOCK_MATMUL=0`). Stop a job with
  `curl -X POST :18191/interrupt` + clear the queue; killing the client doesn't stop the server. Then release the lease:
  `bash ~/h3/gpu_lease.sh release h3-skeleton`.
- `~/h3audio/watchdog.sh` (running) kills the container if available memory < 15 GB.
- `pgrep -f` in a compound command can match your own shell: kill by exact PID.
- Memory updated: `h3-skeleton-lock.md` (chaining goes wire on moving cameras; view words only tint).
