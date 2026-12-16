# Handoff 2026-10-19 (noon): H3 skeleton lock is the focus; piano on background runners

The user (2026-10-19 ~12:00): "lets do a handoff and I want you to focus the rest of the day on perfecting the h3
video". Earlier today: "skeleton hands I want to see the skeleton hands play the piano, and it fucking match"; "go
really slow with this skeleton clip, if we don't end up matching our hands perfect, we are losing the battle ... the
battle is not perfect replace of our rig ... that work transitions to the comfyUI workflow to ensure we have a lock on
our reference"; "run and render these in super size, and almost every frame ... an incredibly slow H3 process, but
high quality"; "we need to make the h3 token size bigger, no way around it"; "get into the kernel, lets get an
expansive matmul in place" (asked: stock matmul first). The /loop "until the hands actually play the song perfectly"
is still armed; its work is now the H3 video.

## The goal

H3 changes the hands' look (skeleton) and nothing else: every bone, finger and key where our rig puts them. The rig
(take C19, Blender blockout) is the reference; the ComfyUI workflow must lock to it.

## How we measure the lock

- `h3_tools/lockcheck.py RENDER REF_NORMAL MASK OUT` (also the ComfyUI node **Blockout Lock Check** in the Band Aid
  package): per frame, inside the dilated Blender hand mask, the share of reference edges (Canny 20/60 of the Blender
  normal pass = the ControlNet's own input) with an H3 edge within the tolerance, and the reverse; writes a CSV and an
  overlay video (reference edges red over H3).
- Tolerance is in px: at a closer camera use the scale-matched one (3 px x zoom; the close camera is ~1.45x -> 4.35 px).
- Ceiling: a Blender grey plate of the same geometry scores **97%**.
- Compare candidates on the SAME original frames (dense renders: keep every K-th output frame).

## Results so far (Rachmaninoff opening, C19 take, frames 993+, skeleton look, seed 7)

| test | change | frames | ref edges within tol p10 / p50 / p90 | worst |
|---|---|---|---|---|
| clip 0 | wide overhead still, 1280x704, 24 fps, NVFP4 | 124 | 70 / 78 / 82 (3 px) | 61 |
| T1 | plate held harder (video_strength 0.75) | 124 | 70 / 77 / 82 | |
| T2 | close overhead camera (~1.45x) | 124 | 73 / 80 / 85 (4.35 px) | 65 |
| T3 | 2x frame density, wide | 62 | 75 / 80 / 83 (vs clip 0 67 / 78 / 82) | 73 |
| T4 | close + 2x | 62 | 81 / 84 / 87 (vs T2 72 / 78 / 83) | 77 |
| **T5** | **close + 4x** (one latent frame per original frame) | 31 | **85 / 87 / 89** (vs T4 81 / 84 / 87, T2 73 / 78 / 83) | **83** |
| T7 | T2 + stock matmul (`KS_H3_STOCK_MATMUL=1`) | 124 | 74 / 81 / 86 (vs T2 73 / 80 / 85) | 67 |
| T6 | close at 1920x1088 (2.25x tokens) + stock matmul | 124 | **rendering** (started 11:44) | |

**Findings:**
- **Size and density are the levers.** A finger at 1280x704 wide is ~10 px, under one 32 px H3 token. H3's latent
  frame spans 4 video frames, so a 60 ms strike falls inside one; that makes the temporal ghosts (a faint finger where
  it was a frame earlier).
- Density: `h3_tools/densify_take.py` inserts in-between poses (lerp angles/positions, slerp root rotations) and keeps
  the originals; H3 sees the motion at 1/K speed (the sound is slowed with atempo); keep every K-th frame.
- The plate's strength is not a lever; the stock matmul is +1 point.
- H3 token geometry: VAE 16x space / 4x time, patch 2x2 -> 32 x 32 px x 4 frames; 1280x704 = 40 x 22 tokens a frame.

**Cost:** 124 H3 frames at 1280x704 ~16.5 min NVFP4 (990 s), ~1.3x with the stock matmul. 4x density = 4x frames:
5 s of music = 496 frames = 4 clips of 124 ~66+ min at 1280x704; more at 1920x1088 (T6 will tell).

## Next (in order)

1. **T6 result** (`~/comfyui-h3-audio/output/ks_lipsync/sk_rach_open_close_hd_c0_00001_.mp4`): compare with T7 on all
   124 frames. Its normal/mask are at 1920x1088 (`~/h3/results/skeleton_piano/rach_open_close_hd/`); for a fair score
   either compare at 1920 with tolerance 4.35 x 1.5 = 6.5 px, or downscale the render to 1280x704 and score against the
   T2 reference at 4.35 px (same pixels). Look at the overlay.
2. **Production recipe** = close camera + 4x density + stock matmul (+ 1920x1088 if T6 earns it). Then test past it:
   8x density? more zoom (one hand per shot, or per-hand zone runs at super size)? Fun ControlNet strength > 1 on dense
   input? lockstep anchors (MiniMaxH3AddGuide keyframes, `h3audio_run.py` "guides")? Go one change at a time, short
   clips, same frames, lock check + overlay review.
3. **Render the demo** with the recipe: the whole rach_open shot (frames 993-1313, 13.4 s) or at least 5 s, chained
   124-frame clips (clip k > 0 opens on clip k-1's last H3 frame: `skeleton_piano.py run` does this), review every
   frame's overlay, then put it on the Band Aid page (`~/h3b_pkg/docs/media/skeleton_piano.mp4` + poster; the page
   caption must state the lock numbers) and on the band site. Pushing is the user's call.
4. **Kernel work** (the user: "get into the kernel"): if bigger token counts are slow or don't fit, profile the 1920
   run (attention vs MLP share, memory peak) before writing anything (probe first; `h3-native-not-shims`).

## Tools and files

- `~/h3b_pkg` (branch `comfy-plugin`, pushed; origin/main = f077c0a = the Band Aid release; later local commits
  df323a9..4acc421 are notebook + tool updates, NOT pushed): `h3_tools/skeleton_piano.py` (RUNS: rach_open,
  rach_open_close, rach_open_x2, rach_open_close_x2, rach_open_close_x4, rach_open_close_hd; per-run `size`; commands
  passes / run / score / join), `h3_tools/densify_take.py`, `h3_tools/lockcheck.py`, `comfy_nodes/h3_blockout_lock.py`.
  Lab notes for the H3 lock are in `~/h3b_pkg/lab/NOTEBOOK.md` (the piano notes are in `~/h3b_v18t/lab/NOTEBOOK.md`;
  the two diverged at 592dce2: merge with care).
- `~/h3/results/skeleton_piano/`: edits (`edit_c19_still.json` 25 still shots; `edit_c19_close.json`, `_x2`, `_x4`,
  `edit_c19_x2.json`), runs (passes, cfg, lock CSVs and overlays), `h3one.sh JOB` (one H3 render under the GPU lease,
  then lockcheck; env RUN, CLIP, NEED GB), `stock_t7.sh`, `t6_after_t7.sh`, sounds (`sound_x2_c0.wav`,
  `sound_x4_c0.wav`), `demo/`.
- ComfyUI H3: container **h3audio-comfy** on 127.0.0.1:18191, restarted 11:20 with **`KS_H3_STOCK_MATMUL=1`**
  (`KS_H3_STOCK_MATMUL=1 bash ~/h3audio/start_h3audio_comfy.sh`; the default is 0). Runner `~/h3audio/h3audio_run.py
  JOB` (Comfy API). Watchdog `~/h3audio/watchdog.sh` running (kills the container if available < 15 GB, pauses > 88 C;
  stop: `touch ~/h3audio/WATCH_STOP`). GPU lease `~/h3/gpu_lease.sh` (owner h3-skeleton; same-owner takes succeed, so
  two queued jobs can share it: the first release frees it early).
- Band Aid release (hackathon, Comfy Developer Platform Challenge, deadline was 9 am PT today; pushed 8:49 am PT):
  github.com/newjordan/h3_band_TFCV main; page `docs/index.html` (preview Artifact
  https://claude.ai/artifact/Gc15UmS21freFSJaaGwDGX); GitHub Pages not enabled.

## Piano (background only)

- Best: **C19** = C15 + `STRIKE_KEEP` (sound: 95.0% notes on the 0.2 kg judge, timing p90 35 ms); **C20** = C15 +
  `RELEASE_ARC` (fewest wrong keys: 349 realistic, 488 weightless; smoothest 4.7 pops). C15 = C14 + `THUMB_AIM` 0.
  C14 = C8 settings + `KEY_ROUND` + `RIG_THUMB_EFF_US=0.85,1.0` (rig override: the user's call). Two judges: weightless
  (strict) and `ACTION_KEY_MASS=0.2` (realistic). Posted: band site `piano-c19-render`.
- **C23** = C20 + STRIKE_KEEP is the new best: 95.0% / 95.6% notes, wrong 610 / 367, timing p90 36 ms (realistic). No new suites; the final skeleton render can use C23.
- Not adopted: C16/C17/C18/C21/C22 (see `~/h3b_v18t/lab/NOTEBOOK.md`). Open: dynamics (written velocity barely reaches
  the hammers: `tools/dyn_trace.py`), pressing fingers catching thumbward, holds 8%, 22 unplayable notes.
- Branch `piano-v18-tune` (~/h3b_v18t) is 65 commits ahead of origin, not pushed. Older handoff:
  `~/h3/HANDOFF_20261018_working_piano.md`.

## Standing rules

Commits as newjordan (noreply), no trailers, files by name; push only when asked. Regular MPFB2 hand at scale 1.0.
Rig/hand/look decisions are the user's. Review every video (1 fps sheets; lock overlays for H3) before posting.
Never label our Blender renders as H3. Band site: toymaker.tail2d8af4.ts.net/band/. Never kill by patterns matching
your own command line. Never stop a /loop for questions.
