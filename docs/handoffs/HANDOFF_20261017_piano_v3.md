# Handoff 2026-10-17 (late): piano V3 is done; next is drums and H3

The user, end of session: "very nice". Earlier the same evening: "go hard in the paint, lets solve this tonight, i want to
be done with piano, the guys need help with both drums and h3". **Piano is finished unless the user flags something.**
The next session picks up drums and/or H3. Ask which comes first and what the teammates are stuck on; don't guess.

## Piano: final state

- **Code:** worktree `~/h3b_v18t`, branch `piano-v18-tune`, pushed. Head `d06d687` (V3 defaults are `241e466`).
- **Python:** `/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python`. MIDI and feeling chart: `~/h3b_suite/examples/piano/knights_suite.{mid,feeling.json}`.
- **Lab notebook:** `~/h3b_v18t/lab/NOTEBOOK.md`. The last section, "2026-10-17 (late) ... V3", has every number, the root causes, the suite table and the review.
- **Take:** V3 = R3 plus these switches, now all code defaults in `blockout/piano.py`. R3 values are noted on each constant.
  - `MODEL_IDLE_PLAN`: an idle hand follows the plan (rest spot, `IDLE_SEP`), not the FürElise wrist model. The model parked a hand at its last note: the left hand sat under the right through Clair de Lune.
  - `MODEL_ROLES`: over/under layering and sideways room of two close hands are applied to the model's path too.
  - `CONS_CHORDS`: `_consolidate` moves a chord whole or not at all.
  - `GLIDE_LOCAL`: a free finger pre-shapes for its key as it will sit against the hand when struck, not where the key is now (this was the Rach left-hand finger pointing along the keys on every leap).
  - `MODEL_HOLD` + `LEAP_TIME (0.12, 0.6)`: the wrist stays on a chord until its keys are let go; a hand that must travel lets go just early enough for the distance.
  - `WRIST_HOLD_W 3.0`: held frames pin the wrist path.
  - `FORCE {touch>=0.35, lift>=10 mm}` and `ARM_DROP 2`: real strikes. Motion only; the audio is unchanged.
  - `WRIST_LIFT {rest 35 mm, gap 0.12 s, travel_k 0.35, max 50 mm}`: the wrist rises in every break and on travel, then lands on the next note. This was the user's note: "wrists lift up in y space on breaks and motions normally".
  - `HOLD_REACH` exists but stays off (tested: costs keys in time).
  - Renderer: `blender_piano.py` `SLEEVE` (env `RIG_SLEEVE`) 0.06 -> 0.14 m, which closes the open forearm-mesh end.
- **Suite, R3 -> V3:**

  | Metric | R3 | V3 |
  |---|---|---|
  | Pops/min | 14 | 5 |
  | Crossed tips | 2.3% | 0.6% |
  | Keys in time | 94.1% | 93.7% |
  | Keys in time, Debussy | 90.7% | 95.9% |
  | Debussy hands overlapping | 39% | 1% |
  | Pad stroke p50 | 12 mm | 16 mm |
  | Key down over written length | 51% | 48% |

  Held did not improve: Rach lets go to leap (by design), and Chopin left-hand arpeggios span more than a hand. That would need a pedal model; left open.
- **Outputs** (`~/h3/hands_loop/suite_v3_20261017/solve/`):
  - `suite.json` (8,415 frames)
  - `notes.json`, `ks.wav`
  - `edit_show.json` (camera edit)
  - `frames_show/` (clean 1080p frames, no titles: **the H3 input**)
  - `suite_show.mp4` (with titles)
- **Test windows and tools:** `~/h3/hands_loop/lh_fix_20261017/`.
  - `winrun.sh REPO OUT 'PIANO_OVR' WIN...`
  - `score.py DIR...`
  - `sbs_show.sh` (show-look side by sides)
  - `clips/`, `scores_round*.txt`, `suite_extras.txt`
- **Reproduce:** `tools/v18/solve.sh OUT` (24 parts, ~45 min on 20 cores), then `tools/v18/render_show.sh OUT 8` (~50 min at 1080p).
- **Band site:** https://toymaker.tail2d8af4.ts.net/band/. Top section `suite-v3-show`: the full video plus the Debussy opening and Rach left-hand R3 | V3 clips. Manifest backup: `manifest.backup_20261017_suite_v3.json`. Rebuild with `python3 ~/h3/mv_tools/band_site.py`.
- **Known, minor, not fixed:**
  - The right index lifts high for a beat at video 60 s and 64 s (same in R3).
  - Joint spheres show on the upper arms in the inside-the-piano shots.
  - Chopin holds (see above).

## Drums: what exists (not reviewed by me this session)

- **Kinematic drummer blockout:** `blockout.drums` in `~/h3/rig_realism` (branch `rig-realism-20261010`, the Codex/Sol seat's tree; the user stopped that seat on 2026-10-16 for the piano, so treat its claims as unverified).
  - Rigid sticks, two-link arms, strike/rebound motion, preflight QA (`qa.passed`).
  - Docs: `rig_realism/README.md` section "Drummer contact blockout", and `blockout/DRUMS.md`.
  - Demo: `python -m blockout.drums --demo --out /tmp/drums.json`, then `python -m blockout.drum_preview ...`.
  - Input: `--events hits.json` with `{time, drum, hand, velocity}`.
  - The README itself says a stress audit rejected 12 of 12 dense patterns; there are no pedals, no anatomical MPFB drummer, no onset extraction from audio, and only a matplotlib preview.
- **Band site media:** `rig_realism_drummer_fixed.mp4`, `rig_realism_drummer_crosshand_results.json`, `rig_realism_drummer_stroke_control.png`.
- **Plan item** (band site section `plan`): drums = stick tip on drum at onset, from the drum stem. Stems come from `guitar_events.py` (it already takes `--drums`).
- **Obvious reuse from piano:**
  - the springs (`dynamics.py`)
  - the camera edit (`cameras.py --style fingers` → a sticks/hands steadicam)
  - the `--look show` EEVEE look (high contrast, a distinct colour per element)
  - the 1 fps review routine

## H3: where to look

Memory files cover it; read them before acting:
- `h3-plate-lock-controlnet`: mode-B plates drift; Fun ControlNet plus anchors hold the shot; normal-pass canny pins fingers; ref2va ignores the ControlNet.
- `h3-mode-b-video-strength`
- `h3-isolated-runs-locks`
- `h3-native-not-shims`
- `h3-render-reproducibility`
- `h3-band-site`
- `angelx-h3-attribution`: never label our own renders as H3.

The Comfy dev challenge deadline is **2026-10-19** (band-instrument memory). The plan: Beat Matrix and Primitive Performer Render nodes, plus the H3 Band Zone Latent, driven through the Comfy API.

## Standing rules (unchanged)

- **Commits:** `newjordan <11369410+newjordan@users.noreply.github.com>`. No Co-Authored-By or Claude-Session lines. Push only when asked.
- **Hand:** regular MPFB2 hand at scale 1.0; never resize or reshape it.
- **Ownership:** rig and hand decisions are the user's. When the user picks an option, build that option.
- **Band site:** results go there; the user watches from atlas.
- **Review:** look at every video at 1 fps before publishing.
- **Notebook:** findings go into `lab/NOTEBOOK.md` and are committed.
- **Cameras and look:** camera moves are OK (steadicam on the fingers/hands is always good). Renders meant for H3 stay high contrast, with a distinct colour per element.

## Pitfalls from this session

- **`pgrep -f` / `pkill -f`:** a pattern that is on your own command line matches your own shell. Use `[x]` bracket patterns.
- **Memory guard:** `spark-gpu-admit-hook` refuses *any* python command while 8 Blender processes hold GPU memory (the GB10's 24 GiB headroom). Wait for renders to finish (or run fewer than 8), and edit files with the Edit tool meanwhile.
- **Executable bit:** `tools/v18/render_show.sh` had none (now fixed in git); `bash script.sh` is safe.
- **`winrun.sh`:** it `cd`s into the repo, so give it absolute output paths (fixed in the script with `realpath`).
