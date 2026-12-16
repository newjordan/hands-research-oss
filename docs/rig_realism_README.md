# h3_band_TFCV

### Latest piano experiment — contact is not yet natural motion (15 October)

An opt-in source-duty contact hierarchy improved onsets and held-note contact
on three matched two-second windows, including a new Mozart window, but **all
three candidates were rejected** for collision and/or motion regressions.
Traces now localize substantial contact loss between the whole-hand solve and
the smoothed-wrist, fixed-root finger pass. Production behavior is unchanged.
See [measured report](artifacts/realism/PIANO_HIERARCHY_20261015_REPORT.md),
[machine-readable decisions](artifacts/realism/piano_hierarchy_comparison_20261015.json),
and the [matched, rejected preview](artifacts/realism/hierarchy_holdout_20261015_comparison.mp4).
Eight existing constraint tests pass; neither that nor sampled visual review
establishes naturalness, exact rendered-skin contact, or universal-song success.

## Actual finger-proportion correction: short-fingers-v1

Production mesh and skeleton now have 18% shorter index–little fingers and
12% shorter thumb phalanges. Palm, thumb metacarpal and finger widths are preserved.
This is not a uniform hand-scale/camera change. Middle-finger chain: 81.3 → 66.7 mm;
wrist-to-middle-MCP unchanged at 95.4 mm at scale .7284.
Both hands' mesh, skeleton, planner metadata and inverse-bind data were updated.
Eight skin tests passed; actual subdivided Blender skin matches the numerical
skin within 0.001 mm for both hands in open/relaxed poses.
See `artifacts/realism/short_fingers_model_v1/MODEL_COMPARISON.png` and
`MODEL_CHANGE.json`. Originals are backed up there. Renderer requires
`hand_model_id=short-fingers-v1`; old/untagged animation is rejected.
**Earlier contact/reach/motion results do not validate this changed geometry.**
Fresh playing solve and collision/motion review are still required.

### Fresh short-hand playing investigation

`lab/short_hand_playing.py` solves the unchanged performed Knights score and
soundtrack clock with `short-fingers-v1`; no archived/long-finger motion is used.
The strict fingering search now retains **all** historical held contacts,
including thumb order, and reports impossible spans without deleting attacks or
silently shortening source gates. The carried idle-target Z recurrence no longer
ratchets fingertips hundreds of millimetres above the hand. Planner, physical-key
and composure regressions: **39 tests passed**.

The opt-in `--profile pedal` separates source sound durations from explicit
recovered-pedal physical-key hypotheses. Original sounding events and WAV remain
unchanged. Dwell/capture delay and bounded pre-jitter offset evidence are recorded
for every shortened gate; this is **not measured pedal/foot motion or musical
articulation approval**. Unsupported gates remain held. The revised capture
evidence has zero held-contact conflicts in the 280–284 s test phrase, but
**2045 conflicts across the full score remain unresolved**.

**No playing acceptance or promotion:** `short_hand_playing_pedal_v2` has zero
native finger-order crossings and passes wrist/thumb posture, yet still has 241
active contact misses over 3 mm. Actual level-2 skin audit: **0/12 sampled holds
fulfilled**, 5/6 releases fulfilled, maximum instrument penetration 2.985 mm,
and up to 1536 unexpected surface intersections. Those checks reject it.
Its original whole-score release hypothesis is superseded by stronger capture
validation; revised gates do not retrospectively certify the old continuous solve.
See `CAPTURE_REVALIDATION.json`, `SKIN_MOTION_AUDIT.json`, `HELD_KEY_COMMANDS.json`
and `REVIEW_CONTACT_SHEET.jpg` in that artifact directory.

`lab/short_hand_skin_repair_trial.py` is a frozen isolated-bass contact experiment:
wrist attitude locked, original short skin, neighbouring speed bounds, finite
exposed-key support, and skin-derived hinge travel. A successful single sample
must not be substituted into the movie or treated as a continuous playing pass.
The delivery publisher rejects candidates without explicit playing acceptance,
even when size, posture, native proxy QA and video decoding pass.

### Measured-clearance wrist lift: lower local jerk, not elegant-playing acceptance

Latest local `short-fingers-v1` research replaces independent clearance bumps
with one shared bounded C2 wrist-height path, while preserving the joint/orientation
curve, source clock, original physical duties and exact entry/exit poses. Compared
with the preceding sampled-clear path, exact wrist-axis RMS jerk is **20.3% lower**
and acceleration **5.7% lower**. The new left-hand crop passes **71/71 CPU geometry
sites**, **10/10 held-note + 23/23 release checks**, and **8/8 independent actual
Blender sites** (zero key triangles/same-hand crossings at these sites).

**Not an elegance or whole-performance pass:** sampled matched renders reveal no
clear substantial visual improvement; stiff free thumb and spread exit remain.
Wrist jerk is still 0.63% above the matched failing source. Other hand/body,
exterior joins and continuous-time collision safety remain unvalidated. No rig,
model or showcase promotion. Final matched actual-Blender review now includes
wrist/proximal forearm rather than cropping them. See
[`lab/references/short_hand_total_root_20261014/RESULT.md`](lab/references/short_hand_total_root_20261014/RESULT.md)
and local `artifacts/realism/short_hand_total_root_measured_review33_v1/visual_wrist_v2/`
for native/4x-slow comparison exports and their verification receipts.

## Earlier motion work — old geometry, not new-model validation

**Motion rejection:** the four-second size preview rolled the left wrist almost
84 degrees and put the thumb's dorsal/nail side toward the keys. That preview
has been withdrawn; the full-suite job is stopped. `lab/thumb_pad_posture_review.py`
re-solves the same source passage with bounded planned wrist attitude and
anatomical fleshy-thumb contact. A separate exported-FK gate blocks nail-down
thumbs and excess roll/pitch from `normal_hand_delivery.py`. This is a candidate
motion correction, not a perfect-playing claim; the full suite must not restart
until the short passage is reviewed. Original size, score and collision geometry
are retained, and an invalid thumb cannot actuate its key.

The first matched re-solve (`artifacts/realism/thumb_pad_posture_review`)
limited roll to 8° and had zero inverted-thumb samples across 96 native frames.
**The operator rejected its remaining outward palm tilt as worse.** The prior
visual review did not establish naturalness and is superseded by that feedback.
The signed roll controller now permits only level-to-3° inward attitude, before
IK; the exported-FK delivery gate rejects even small outward tilt on either hand.
`lab/palm_inward_repair.py` re-solves the same four source seconds without
post-rotating solved hands. `lab/palm_inward_review.py` compares matched actual
low-oblique and overhead renders and audits both hands' original duties.
The source-context spline refit was independently rejected (48/49 left-hand
checks, component regressions); it is not integrated into the performance.
**Playing is still unaccepted:** missed notes/clipping remain and the earlier
8° candidate had two crossing samples. Reducing roll is not a contact fix.
No full-suite restart or performance promotion. Delivery now also rejects missing
or failed native collision/reach/finger-order QA before updating the showcase;
even passing those proxy checks would not certify actual skin or naturalness.

**Requested watch page:** [Chopin rough cut + latest palm comparison](https://toymaker.tail2d8af4.ts.net/band/#chopin-watch).
The 3:57 full-length review is the last completed archive-controller edit, **not**
a newly repaired performance. The newer four-second level-palm comparison is a
separate player. Both served videos were checked over HTTP; no performance
promotion or new full-suite solve was implied by making them watchable.

Use `lab/normal_hand_delivery.py`, not the older archive montage builders.
Skeleton and skin are both solved at `HAND_SCALE=.7284`: about **177 mm**
wrist-to-middle-fingertip chain against unchanged **23.5 mm** white keys.
Never resize scale-1 solved poses or mix oversized archive footage into the
current performance. The native-size delivery rejects those inputs.

```bash
../mv_tools/.venv/bin/python -u lab/normal_hand_delivery.py \
  --full-suite --out artifacts/realism/normal_hands_suite_NEW --publish
```

This uses one continuous 24 fps solve with physical warmup and verifies the
performed note ledger against the original soundtrack. Local showcase delivery
requires successful rendering and full video decode. Expect roughly 11–16 hours
from measured current solver throughput. The overhead orthographic view keeps
the hand/key ratio unchanged; its vertical crop excludes an unfinished forearm
seam. Size approval is **not** contact, clipping, or naturalness approval.
Old research/videos remain on disk and in manifest history, not in the current
piano showcase. The initial four-second silent preview is only a size review.

### Forward-key placement on the shortened hand

`short-fingers-v1` uses its own strike-depth bands rather than the long hand's
deep regions: 10–46 mm behind the white-key front, 18–52 mm for whites in mixed
formations, and 5–22 mm behind **black keys' own fronts**. Per-digit world-Y bands
are frozen in `contact_depth_policy` in new animations and prepared-plan settings.
These are proposed targets, not achieved-skin-contact claims. The mesh, skeleton,
`.7284` scale, keyboard solids, wrist/thumb-pad rules and tolerances are unchanged.

Finite rolling skin restoration and independent triangle-support witnesses can
both enforce one-based digit world-Y bands. Chronological short-hand repair
requires the source animation's frozen policy. Changed release/finger ownership
still requires a fresh native solve; stale motion is not relabeled as new playing.

```bash
../mv_tools/.venv/bin/python -u lab/short_hand_playing.py --start 280 --duration 4 \
  --profile pedal \
  --key-plan artifacts/realism/short_hand_playing_pedal_v2/KEY_PLAN_CAPTURE_v3.json \
  --out artifacts/realism/short_hand_front_keys_NEW
../mv_tools/.venv/bin/python -u lab/short_hand_playing_audit.py \
  --source artifacts/realism/short_hand_front_keys_NEW/performance.anim.json
```

`lab/short_hand_front_key_review.py` provides matched overhead/oblique views and
an optional original-audio movie. Before/after also changes physical capture
evidence; it is **not** a depth-only ablation. Rendering and contact regressions
never certify perfect playing: skin, transitions, interhand/body and naturalness
must still pass independently.

## New contact-compatible replay research (2026-10-13)

[Research and primary science](lab/references/coordinated_contact_20261014/RESULT.md):
fixed-wrist, calibrated `.7284` original-bass restoration reduces actual left-hand
crossings **48→0** and fulfills the original little-finger hold. Crucially,
linearly blending successful endpoint poses **and key depths** passes only
**17/25** samples. Re-inferring the same bass key's depth from identical moving
distal skin passes **25/25**, with **3/3 independently exported Blender midpoint
checks**. No extra wrist roll, note removal or relaxed contact threshold.

The separate C2 thumb–middle path improves geometry-clear samples **0→32/57**,
but joint speed rises180% and two self-crossing sites regress; it is not a
natural-playing promotion. Exterior source joins and right-hand clipping still
fail. Static thumb corrections reach25°; the preferred anchored inward gesture
is not yet achieved.

[Moving mini-viz](artifacts/realism/coordinated_free_20261014/mini_motion/MINI_MOTION.mp4),
[same-skin contact measurements](artifacts/realism/coordinated_free_20261014/contact_replay_viz/MINI_VIZ.png)
and [fresh calibrated4s Chopin diagnostic](artifacts/realism/coordinated_free_20261014/contact_chopin_review/CHOPIN_CONTACT_ROUGHCUT.mp4)
are review deliverables. Chopin/suite review edits add this local gain before
**explicitly saved, oversized archive footage**, not a newly corrected whole
performance. [Review website](https://toymaker.tail2d8af4.ts.net/band/#rig-realism).
[API and scope](lab/COORDINATED_FREE_PATH_API.md). Production controller unchanged.

## Latest piano-hand research: working-hand transfer (2026-10-13)

The [new research + primary science](lab/references/free_thumb_transfer_20261014/RESULT.md)
tests a free left thumb while the original little-finger bass is held, using
calibrated `.7284` hands, not resized archive footage. Collision-aware native
thumb offsets reduce actual Blender crossings `[0,48,78] → [0,0,4]` at three
matched poses. The independent 57-site replay reduces crossing sums
**1,826 → 263**, geometry-clear **0/57 → 8/57**, but creates **16 key-penetration
regressions**; original bass-hold fulfillment remains **0/57**. The candidate is
**rejected for promotion**, not evidence of natural or perfect piano playing.

A new fixed-skin witness identifies **middle-finger** key49 penetration with
zero thumb influence: thumb-only articulation cannot repair it while all other
coordinates remain fixed. Actual saved-native replay is piecewise-linear, not
C2 merely because its pose generator samples a smooth pulse; numerical RMS
speed/jerk worsen. Next requires joint middle/little/thumb duty-aware motion and
an actual source-connected C2 evaluator, then independent geometry/actuation and
relative-motion no-regression before a new improved Chopin/suite roughcut.

[Matched actual mini-viz](artifacts/realism/free_thumb_transfer_20261014/comparison_viz/MINI_VIZ.png),
[dense replay measurements](artifacts/realism/free_thumb_transfer_20261014/comparison_viz/DENSE_MEASUREMENT.png)
and the report are on [the review website](https://toymaker.tail2d8af4.ts.net/band/#rig-realism).
Existing diagnostic and labelled oversized archive roughcuts remain; no new
improved-performance roughcut is claimed. [Opt-in free-digit API](lab/GUARDED_FREE_DIGIT_API.md).

Multi-performer music-video shots on **MiniMax H3**: the singer's mouth on the vocal *and* the guitarist's hands on the guitar, in the same shot.

## The problem

H3 generates video and audio jointly, with **one** audio stream and one attention pass over the whole frame. Nothing tells it which sound belongs to which part of the frame. Drive a two-person shot with the full mix and it guesses: everyone sings, or one person performs and the other freezes.

## The approach

1. **Pre-isolate.** Split the song into stems (dry lead vocal, guitar, drums, backing vocals) and define the **zones of action** in the frame (a box per performer).
2. **Isolated runs.** One H3 run per zone. Only that zone regenerates, driven by **its own stem** frozen into H3's audio stream. Everything outside the zone is locked to the previous take.
3. **Merge.** A low-denoise pass over the whole frame under the full mix, to settle the seams.

```
song.wav ──separate──▶ vocals_dry / guitar / drums / backing
                              │
shot spec (zones) ──preflight──▶ cut stems + jobs ──run_chain──▶ base → zone A → zone B → merge
                                                                    (each take scored per zone)
```

## How the lock works (per-token noise masks)

`comfy_nodes/h3_band_zone_latent.py` (**H3 Band Zone Latent**) writes per-stream noise masks onto the AV latent:

- **mask 0**: the token is fed in clean at the condition timestep and pinned to that content to the end. With `audio_denoise=0`, the stem is in H3's audio stream, clean, from the very first step.
- **mask 1**: generated from scratch.
- **fractional mask m**: the token runs at m·σ, which is partial re-noise.

An isolated run is `mode B` + `video_denoise 0` (the take is locked) + a zone box at `zone_denoise`.

**Zone sizing, what we've seen so far:**
- A lip sync works with a head box at about **0.92**, because a mouth moves a few pixels.
- Instrument motion did **not** appear at 0.92. Because of H3's sigma shift, 0.92 leaves the region about half-noised, so the pose survives and only the texture changes.
- At **1.0** with a box over only the lower body and the instrument body, the performer was regenerated but still didn't strum. The locked guitar neck and raised arm above the box pinned the pose.
- At **1.0** with a box over the **whole performer and the whole instrument**, plus a prompt that describes playing instead of posing, the guitarist **plays**: the picking arm moves with motion blur. The strokes are **not on the beat**.
- Adding drums under the guitar in the audio stream, or a "hard strum on every beat" prompt, didn't change that.
- **The prompt sets the amount of motion.** "Hard, on every beat" gives big swings; "small, tight strokes, fretting hand slides, gentle sway" gives a calmer performance. It doesn't set the timing.
- **Retiming an H3 take onto the onsets** (time-warping the zone with DTW so its stroke peaks land on the onsets) failed: the generated strokes weren't distinct enough to align.
- **Conclusion:** H3 doesn't place a strum or a key press on a specific onset from the audio alone. Its video tokens span 4 frames, finer than a 16th-note strum, and nothing ties a background performer's hand to the stem. Timing has to be in the pixels before H3 sees them, which is what `blockout/` does (below).

## Setup

**Not included:** ComfyUI, the MiniMax H3 weights, separator checkpoints, the face landmark model, and any media.

1. **ComfyUI with MiniMax H3 support and per-token noise masks on nested AV latents** (upstream ComfyUI PR #15375). Copy `comfy_nodes/h3_band_zone_latent.py` into `ComfyUI/custom_nodes/`. H3 file names default to the values in `h3band/config.py` (`H3B_UNET`, `H3B_CLIP`, `H3B_VAE`, `H3B_AUDIO_VAE`).
2. **Two venvs.** They're kept separate because mediapipe and torch pins fight.
   ```bash
   python3 -m venv .venv_score && .venv_score/bin/pip install -r requirements-score.txt
   python3 -m venv .venv_sep   && .venv_sep/bin/pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu \
                               && .venv_sep/bin/pip install -r requirements-sep.txt
   ```
3. **Face model** for `sync_score.py`:
   ```bash
   mkdir -p models && curl -L -o models/face_landmarker.task \
     https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
   ```
4. **Paths.** Everything is set by env vars (see `h3band/config.py`):

   | var | default | what |
   |---|---|---|
   | `H3B_WORK` | `./work` | working dir |
   | `H3B_SONG` | `work/song/mix.wav` | full mix |
   | `H3B_BEATS` | `work/song/beats.json` | `{"beats": [s, ...]}` |
   | `H3B_STEMS_DIR` | `work/stems` | `vocals_dry.wav guitar.wav drums.wav backing.wav bass.wav mix.wav` |
   | `H3B_GUITAR_EVENTS` | `work/guitar_events.json` | output of `guitar_events.py` |
   | `H3B_COMFY_URL` | `http://127.0.0.1:8188` | ComfyUI API |
   | `H3B_COMFY_INPUT` / `H3B_COMFY_OUTPUT` | `./ComfyUI/input` / `output` | ComfyUI dirs |
   | `H3B_MODEL_DIR` | `./models` | audio-separator checkpoints |
   | `H3B_FACE_MODEL` | `models/face_landmarker.task` | mediapipe model |

## Workflow

```bash
cd h3band
# 1. stems: separate from the mix, or drop generator stem exports (e.g. Suno) into $H3B_STEMS_DIR under the generic names
../.venv_sep/bin/python separate.py                        # vocal -> dry vocal, 6-stem split
../.venv_sep/bin/python stem_quality.py q.json dry=$H3B_STEMS_DIR/vocals_dry.wav gtr=$H3B_STEMS_DIR/guitar.wav --ref dry
# 2. pattern identifiers
../.venv_sep/bin/python guitar_events.py $H3B_STEMS_DIR/guitar.wav $H3B_BEATS $H3B_GUITAR_EVENTS --drums $H3B_STEMS_DIR/drums.wav
../.venv_sep/bin/python align_lyrics.py $H3B_STEMS_DIR/vocals_dry.wav lyrics.json align.json      # optional
../.venv_sep/bin/python vocal_activity.py $H3B_STEMS_DIR/vocals_dry.wav va.json --align align.json  # optional
# 3. pre-flight a shot (cuts stems, checks zones, writes jobs)
../.venv_score/bin/python shot_preflight.py ../examples/shot_example.json
# 4. run the chain (needs ComfyUI up)
../.venv_score/bin/python run_chain.py demo_duo --dry-run
../.venv_score/bin/python run_chain.py demo_duo
```

**Choosing a lead vocal.** Use the stem with real silence between phrases: high per-5-s dynamic range and a high silent fraction in `stem_quality.py`. A reverb-washed or doubled vocal never goes quiet, so the mouth never closes. A de-reverb pass on a separated vocal often beats a generator's own vocal stem, which can keep doubles and gang vocals.

**Starting from an existing take.** Put `"plate": "<input-relative mp4>"` in the spec. The base run is skipped and the first zone run locks to that take. Mind any preroll: `song_start` is where the *render's* frame 0 sits in the song.

## Scorers (each with its own control)

- **`sync_score.py VIDEO AUDIO --box x0,y0,x1,y1`**: mediapipe FaceLandmarker `jawOpen` (plus the inner-lip gap) against the vocal envelope (150–4000 Hz RMS dB). It reports:
  - peak cross-correlation and its lag over ±8 frames
  - correlation at lag 0
  - closed-mouth-in-silence and open-mouth-in-voice rates
  - the fraction of frames with no face found.

  Use `--shift S` for a time-shifted audio control. `jawOpen` is the signal that separates real audio from the control; the lip gap doesn't. Small or mic-occluded faces use a tiled search plus a tracked upscaled crop.
- **`strum_score.py VIDEO EVENTS SONG_START --box ...`** (v1): Farneback optical-flow magnitude in the box (detrended) against the guitar onset train, with the onsets shifted by 1, 2 and 3 s as controls. Body bounce and camera moves swamp it; use v2.
- **`strum_score2.py VIDEO EVENTS SONG_START --box ... [--beats BEATS] [--grid-lag S]`** (v2): the picking-stroke signal. It uses MediaPipe hand landmarks when a hand is found in at least half the frames. Otherwise it takes optical flow with the zone's median motion removed (bounce, push-in) and picks the 3x3-cell sub-box with the most motion above 3 Hz. It scores stroke speed against the onset train, with controls (onsets shifted 1/2/3 s, another song section) and a permutation p-value over 200 circular shifts. `sync_margin` = real minus the best control.
  - Validation: a synthetic onset-locked jolt under a ±25 px random-walk body bounce scores +0.59 (p 0.005), where v1 reads 0.00. A static plate scores −0.09.
  - **Pass a tight `--box` around the picking hand and check the reported `subbox`.** Given a whole-performer zone, the sub-box search once locked onto drifting stage smoke beside the guitarist and reported a false "in sync" (+0.10, p 0.005).
  - At 24 fps a 16th note is about 3 frames, so beat-phase locking (metric `b`) can't separate synced from static; it's reported but not used.

## Known limits

- **Video tokens are about 4 frames long.** H3's latent frames cover 1, 4, 4, 4, 4 pixel frames per 17-frame clip, and a token is 32 px. 16th-note strums are finer than one video token, so strum timing has to come through the 40 Hz audio tokens.
- **The lyric aligner is weak on sung vocals.** torchaudio MMS_FA is speech-trained: expect about ±0.5 s on half the words, and character spans rather than phonemes. Vocal activity leans on dry-vocal energy.
- **Stroke direction** (down vs up, from low-vs-high band rise timing) is a weak signal; treat individual calls as unreliable.
- **One shared audio stream per run.** The zone runs work around this by freezing one stem per run; they don't solve it.

## Instrument blockouts (`blockout/`)

Zone runs gave lip sync, but not instruments: H3 doesn't learn a strum or a key press from the audio alone. H3 *is* good at painting over grey 3D blockouts. So we animate primitive performers playing the actual notes, render grey footage, and let H3 re-skin it with the stem locked in its audio stream. The timing is in the pixels.

| file | what |
|---|---|
| `midi.py` | MIDI reader (notes in seconds, beat/downbeat grid from the time signature). No dependencies. |
| `feeling.py` | Feeling chart → performance: per-bar strength, touch (caress..strike), freedom, tempo (rubato) and head style, plus phrase breathing, voicing and seeded per-note variation. |
| `piano.py` | Fingering (Viterbi, Parncutt-style costs), hand glide, per-touch strike/press/release, arm weight, phrase "breaths", finger IK, key travel. Collision: the keyboard is a heightfield (white keys, raised black keys, pressed keys lowered, rail, fallboard); finger pads sit on it by their radius, every finger segment is lifted out of it, and pressing fingers pull the hand within reach. Each run reports `qa`: finger-frames inside a key, strikes in the hit pad, crossed fingers, and `reach` (pressing fingertips that don't get to their key). Plain numpy. |
| `dynamics.py` | Second-order springs (frequency, damping, response) that every motion target runs through: anticipation, overshoot, follow-through. |
| `suite.py` | Splices an original theme and excerpts into one MIDI on bar boundaries, with a per-bar tempo map (the Knight's Suite). |
| `cameras.py` | Music-driven camera edit: cuts on downbeats (on beats at the climax), shot length and shot choice follow the energy (wide, first-person, orbit, hand tracking, close-ups, overhead, low hero angle, grazing keyboard, closing pull-back), operator-smoothed tracking. Render with `--view edit`. |
| `performer.py` | Shared body: torso, neck, head, 2-bone arm IK, and head styles driven by the beat grid (`focused`, `groove`, `wild`, `crowd`, `expressive`). |
| `blender_piano.py` | Blender renderer: grey 88-key piano, capsule performer, `pov` (camera rides the eyes), `three4`, `side`, `edit` views. `--hands mpfb` (default): a real rigged, skinned CC0 hand from MPFB2 on the primitive wrists, each bone posed from the joints (wrist, metacarpals, MCP/PIP/DIP; thumb CMC/MCP/IP). `--hands capsule`: the mannequin. `--hands skin`: a Skin-modifier tube stopgap. |
| `hand_model/` | `mpfb_make_hand.py` makes the hand (Blender 4.2+ with the MPFB2 extension, run on an x86-64 box). `mpfb_hands.blend` is the skinned hands and rig. `mpfb_hands.json` has the rest bones and measured finger radii. `piano.py --hand mpfb` (default) takes its segment lengths, knuckle layout, palm length and radii from this file, and solves the thumb with joint limits (CMC cone, MCP/IP hinges). MPFB2 code is GPL-3.0; the generated meshes are CC0. |
| `sampler.py` | Sampled grand piano (SFZ+FLAC) with automatic pedal and room reverb. |
| `synth.py` | Dependency-free additive piano, for quick timing checks. |

```bash
python3 -m venv .venv_blockout && .venv_blockout/bin/pip install -r requirements-blockout.txt
# piano samples (Salamander Grand Piano V3, CC-BY 3.0, Alexander Holm), into models/:
#   https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html  (SFZ+FLAC)
P=.venv_blockout/bin/python
$P -m blockout.piano examples/piano/clair_de_lune.mid work/cdl.json \
   --feeling examples/piano/clair_de_lune.feeling.json --notes-out work/cdl_notes.json
blender -b --factory-startup -P blockout/blender_piano.py -- work/cdl.json work/frames --view three4
$P -m blockout.sampler work/cdl_notes.json work/cdl.wav --sfz models/.../SalamanderGrandPiano-V3+20200602.sfz
```

Example MIDIs from the Mutopia Project: Clair de Lune, Rondo alla Turca and Brahms Op. 118 No. 2 are Public Domain; Rachmaninoff Op. 3 No. 2 is CC BY-SA 4.0. `knights_suite.mid` (built by `suite.py`) contains an original theme plus excerpts of the Rachmaninoff (CC BY-SA 4.0) and the Brahms.

**Hand size:** fresh MPFB piano generation defaults to the measured uniform
scale **0.7284** (modeled wrist-to-middle-finger chain about 17.7 cm, versus
24.3 cm for the raw mesh). Disabling the FürElise motion prior no longer
enlarges the hand. `HAND_SCALE=1` remains an explicit oversized diagnostic,
not a validated normal-size performance. Regenerate contact and fingering at
the intended size; do not shrink old solved animations. Tagged animations
preserve their size. Rendering old untagged MPFB animations requires an
explicit `HAND_SCALE` matching their original geometry.

### Hand-control exercises and normal-size contact diagnostics

The latest [native anatomy / complete-context study](lab/references/two_hand_context_20261013/RESULT.md)
distinguishes left index–middle collisions from right within-digit/palm folds.
An opt-in `interpolate_complete_frame` now reconstructs **both** hands, preserves
the shared raw wrist calibration and exact native endpoints, and removes the
measured opposite-hand hand/body elbow discrepancy (up to **6.576 mm**).
This is coherent diagnostic context, **not** a smooth/contact controller.

Only **+2° left middle-finger abduction** removes the retained Clementi left
collisions at **3/3 native** and **18/18 interior** sampled sites, without moving
the wrist or original held finger. Actual Blender independently confirms the
three natives and three central midpoints. **Not playing acceptance:** the held
thumb remains before the key front and derives zero key depth. The original
2.5% jerk increase is **one left-middle abduction coordinate**, not whole-rig
jerk. The [iteration-15 audit](lab/references/evidence_checkpoint_15_20261013/RESULT.md)
measures all 40 joint channels: peak native jerk is unchanged at
**24,479.65 rad/s³**, dominated by the untouched right middle finger, and pooled
RMS slightly worsens. Of three left action-check sites, two have no eligible
duty and the sole eligible hold fails (**0/1**, not three failed actuations). Unconstrained idle rest-reset is rejected after
introducing up to **8.977 mm** piano penetration.

Periodic seed-frozen **Czerny Op.840 No.3** rejects universal transfer: the same
2° rule leaves both arms of the **left-hand static transfer experiment** failing
and worsens one self-crossing count **876→892**. This does not claim a new
right-action or interhand audit. No easier redraw or production promotion. The [matched static panel](artifacts/realism/two_hand_context_20261013/idle_clearance_reference_panel_v2.png)
includes newly checked Brée printed p.4/PDF p.16 **Fig.3** wrist-exercise photo;
the numerical offset is mesh-derived, not inferred from that historic photo.
[Measurements](artifacts/realism/two_hand_context_20261013/offcollocation_and_transfer_measurements.png),
[engineering schematic](artifacts/realism/two_hand_context_20261013/native_failure_schematic.png),
[hashed facts](artifacts/realism/two_hand_context_20261013/SUMMARY.json), and
[API / verification limits](lab/references/two_hand_context_20261013/COMPLETE_FRAME_API.md)
retain sparse coverage, missing actuation/interhand/comfort gates and failures.

For development, use the original technical probes in
`blockout/control_exercises.py`, rather than repeatedly fitting one piece of
music. The exported [14-probe corpus](lab/references/control_exercises_20261013/corpus.json)
includes press/release, five-finger patterns, one held outer key while its
neighbor moves, white/black transitions, scale transfer, and wrist relocation.
Every probe has an independent hand/finger/held-key duty ledger and unchanged
source gate durations under the strict physical-key plan. The planner currently
matches only 6/14 prescribed digit patterns: do not count a MIDI-only rendition
as the intended finger-control test. Exercise source/provenance and safe
interpretation of historical manuals:
[reference notes](lab/references/control_exercises_20261013/REFERENCES.md).
These are original diagnostics, not Hanon/Czerny transcriptions. Periodic frozen
random repertoire challenges remain the generalization gate.

The [first held-thumb/index control trial](lab/references/control_exercises_20261013/RESULT.md)
retains the intended fingers and source holds, but its thumb loses C4 in all 71
eligible hold samples. Blender production-mesh checks confirm failed distal-skin
support. The simple exercise makes this finite key-front failure reproducible;
it is not presented as successful or comfortable playing.

The [rendered-skin target pilot](lab/references/rendered_pad_20261013/RESULT.md)
uses the same normal .7284 hand scale. Across four frozen passages, exact distal
skin targets improve sampled contacts but do **not** establish held-note,
collision-free or comfortable playing. The new target hook remains opt-in and
unpromoted. Both mesh diagonals and independent Blender production parity are
checked; the saved comparison is static counterfactual evidence, not a corrected
trajectory or smoothness proof.

The [rolling-contact experiment](lab/references/rolling_contact_20261013/RESULT.md)
replaces a frozen skin-point target with distance to the finite exposed key top
over the unchanged distal skin. At equal effort, held-thumb support improves
43/71 → 63/71, but index support falls 25/25 → 21/25 and discrete wrist jerk
worsens. It is **not promoted**. Full-duty replay, both skin diagonals, independent
Blender meshes (including every failing contact instant), and the frozen Mozart
challenge confirm the mixed result. The new residual is opt-in only;
`lab/rolling_contact_seal.py --complete --out <new-result.json>` replays evidence,
not performance acceptance. See the report for the 512×288 diagnostic and closing
Chopin extract from the older full rough; the latter is not a resized new solve.

The [hard-contact/clearance feasibility experiment](lab/references/hard_contact_20261013/RESULT.md)
adds opt-in finite-footprint distal-skin constraints rather than another weighted
pad compromise. At unchanged **.7284** size, the strict ten-frame chronological
right-hand transition supports **10/10 thumb holds and 5/5 index presses**, with
zero detected instrument or skin self-surface intersections on the actual
Blender mesh. The exact paired previous rolling trial supported 5/10 and 1/5;
only 1/10 poses jointly passed. This is **0.417 seconds of sampled conditional
geometry**, not a corrected full exercise or validated comfortable playing.
Wrist jerk slightly worsens; left-hand and frozen repertoire failures remain.
The subsequent [seeded challenge15](lab/references/hard_contact_20261013/CHALLENGE15_RESULT.md)
also fails original holds: both static hands can clear geometry while required
thumb keys remain commanded at zero depth. Empty depressed-key contact lists
must not be mistaken for successful playing. Its final evidence receipt is
`lab/realism_results/hard_contact_20261013.final_sealed.json`.
The near-key-distance loophole at the finite front edge was fixed without
enlarging support tolerances. The default piano controller is unchanged.
[API](lab/references/hard_contact_20261013/API.md),
[schematic](artifacts/realism/hard_contact_20261013/contact_constraint_schematic.png),
and [960×430 diagnostic](artifacts/realism/hard_contact_20261013/hard_contact_strict_lowres_diagnostic.mp4)
retain limitations. `lab/contact_feasibility_seal.py` verifies evidence provenance,
not performance acceptance; historical library snapshots preserve failed trials.

### Scientific hand-style study: all-joint native path (2026-10-13)

The new [all-joint study](lab/references/native_joint_path_20261013/RESULT.md)
tests the **40 native angular channels**, with normal **.7284** anatomy and
unchanged score, key states, timing, root/arm geometry and original ownership.
The fixed-budget candidate lowers RMS native joint jerk **48.7%** on Clementi
and **64.4%** on a frozen unseen **Burgmüller Op.100 No.2** draw. It is **rejected
for playing**: sampled holds remain 0/13 and 0/44; Burgmüller maximum piano
penetration worsens **3.11 → 6.43 mm**. Clementi also loses one valid release.
Four actual Blender hand/site witnesses independently fail geometry/action.

A conservative algebraic certificate proves that, with the declared exact exit
pins and ±6° budget, Clementi peak native jerk cannot fall below **23,032 rad/s³**;
the candidate attains this bound. More smoothing weight cannot fix that exit.
The next solve must extend the physical duty window and include skin/key contact
constraints during optimization. Native finite differences are not continuous-
time or clinical comfort validation. No production default is changed.

[Handbook photographs beside matched new static renders](artifacts/realism/native_joint_path_20261013/native_joint_reference_panel_v2.png)
· [motion/contact measurements](artifacts/realism/native_joint_path_20261013/native_joint_measurements_v2.png)
· [exit-limit schematic](artifacts/realism/native_joint_path_20261013/native_joint_endpoint_schematic_v2.png).
Photo sources, failed runs, frozen draw and reproduction details are in the
report. This is a failed candidate with useful new evidence, not a finished
comfortable playing style.

### Drummer contact blockout

`blockout.drums` is a new CPU kinematic foundation with rigid sticks, bounded
two-link arms, retained and separated finger-grip proxies, accent-sensitive
strike/rebound motion, and firm-on-contact/soft-on-release grip activation.
It checks exact event times as well as a 240 Hz trajectory sample against every
drum surface, stick/finger clearance, reach, arm lengths, elbow bounds and speeds.
Failed preflight exits 2 and preserves diagnostic JSON with named violations and
missed events. Impossible hand schedules raise an error.

Exact-time contact alone does not establish a playable sequence. The seed-103
stress audit reached all 144 hits across 12 dense random kit patterns, but
rejected all 12 for speed or collision violations; the normal 10-hit demo and a
50 ms alternating snare roll passed. Consumers must require `qa.passed` before
using an animation as a valid performance.

```sh
python -m blockout.drums --demo --out /tmp/drums.json
python -m blockout.drum_preview /tmp/drums.json --out /tmp/drums.png
python -m blockout.drum_preview /tmp/drums.json --out /tmp/drums.mp4
python -m unittest discover -s tests -p test_drums.py -v
```

Use `--events hits.json` for a JSON list of
`{"time": 0.5, "drum": "snare", "hand": "R", "velocity": 0.8}`; hand may be
`L`, `R` or `auto`, and velocity is 0–1. Optional kit/rig settings and the output
schema are documented in [blockout/DRUMS.md](blockout/DRUMS.md). This is not yet
an anatomical MPFB drummer or a force simulation. Pedals, shell/rim/torso
collisions, full joint limits, audio-onset extraction and anatomical retargeting
remain future work. Preview rendering uses a fixed Matplotlib camera, without H3.

## Hackathon tasks

- [ ] **Per-zone audio binding.** Bind each stem to its zone inside one run: multiple audio segments plus an attention bias, so stem A's tokens reach only zone A's video tokens.
- [ ] **Staggered per-zone timesteps.** Give zones their own timestep rows (AdaLN row ids per token). Global structure resolves first, then each zone develops in turn while the other stays noisy as context.
- [ ] **H3 over the piano blockout: the go/no-go.** Run about 5 s of a blockout through H3 at zone strengths 0.6 / 0.75 / 0.9 with the piano audio locked, then score whether each struck key lands on its onset.
- [ ] **Guitar strum blockout.** A grey picking arm and guitar strumming down/up on the onsets from `guitar_events.py`, rendered from the shot's camera, composited over the guitarist zone, then H3 at about 0.85–0.9 with the guitar stem locked.
- [ ] **Drum and bass blockouts.** Stick tips on the drums at the drum-stem hits (kick, snare, crash); bass fingers on the bass note onsets.
- [ ] **Comfy nodes for the chain.** A Beat Matrix node (stem or MIDI to events), a Primitive Performer Render node (events + instrument + camera to a grey plate), then the existing H3 Band Zone Latent, driven end to end through the Comfy API.
- [ ] **A ground-truth strum clip** for `strum_score2.py` (real footage with known stroke times), plus stroke-direction scoring.
- [ ] **Phoneme-level vocal alignment** for sung vocals, giving visemes for the mouth.
- [ ] **Seam handling in the merge pass.** Release a feathered band around touching zones instead of the whole frame.

## License

Code: MIT, see `LICENSE`. Example MIDI files carry their own licenses; see `examples/piano/README.md`.


### Explicit release duties and native-jerk experiment

The [release/jerk report](lab/references/release_jerk_20261013/RESULT.md) adds
ended-source-note obligations to the opt-in skin/key feasibility solver. At
unchanged normal **.7284** scale and the strict **.90** retained-key criterion,
the right-hand native frames40..45 retain thumb support while releasing index
D4 to depth0 at original end+42/83/125ms. A matched held-only control remains
49%/12% depressed at the first two checkpoints. Complete actual Blender-surface
checks confirm the six samples, not a continuous playing path.

Left frames13..22 now retain G3 at .941–.949 depth with zero detected static
instrument/self intersections, but maximum wrist jerk rises **15.50→112.37m/s³**.
Explicit jerk constraints fail under unchanged anatomy/clearance: left frame16
has84 self intersections; right frame44 has186. Interior interpolation checks
falsify smooth-path acceptance: only **6/15** internal samples clear and skin
penetrates the instrument by up to **.794mm**. The frozen seeded Mozart challenge21
also fails both hands; left midpoint without a held duty is retained as
ineligible, not a vacuous pass. **No default promotion or comfort claim.**

Newly checked Brée pp.6/50–51 reference scans distinguish the actual Fig.4 and
Figs.45–46 photographs from the adjacent held/release text. See
[reference interpretation](lab/references/release_jerk_20261013/REFERENCE_FINDING.md),
[API](lab/references/release_jerk_20261013/API.md),
[measurement plot](artifacts/realism/release_jerk_20261013/release_and_path_diagnostic.png),
and the [six-frame native diagnostic](artifacts/realism/release_jerk_20261013/right_release_native_diagnostic.mp4)
(no repetition, slow motion, interpolation, or audio).
`lab/release_jerk_seal.py` replays frozen measurement provenance and failures;
its green exit means **evidence consistency**, not rig acceptance. Prior
`skin_action_20261013` reports/snapshots stay unchanged.

## Inactive-digit clearance and anatomical path research (2026-10-13)

The [all-digit projection experiment](lab/references/contact_projection_20261013/RESULT.md)
finds an inactive **ring fingertip clipping F♯** that the thumb/index-only window
solver could not move. At normal scale **.7284**, allowing small bounded joint
corrections (≤0.93°, inactive ≤0.386°), while preserving wrist position/rotation,
clears **3/3** frozen midpoint poses on actual Blender skin; a matched inactive-
joint-lock control clears **0/3**. Reconnecting the poses improves the same
interior checks **6/15 → 12/15**, penetration **.295 → .037mm**, but three interior
samples still fail. Native held support is retained.

**Not promoted:** a C2 *correction* does not remove the inherited native-path
velocity jumps or establish comfort. The seeded candidate27 Mozart passage is
retained without redraw and the same projection fails all three transfer samples.
This is a general rig investigation, not a corrected full-piece performance.
Authentic Brée/Leschetizky photographs and the newly checked p.11 caveat against
spasmodic inactive-finger lifting guide hypotheses, not metric anatomy/comfort
calibration. [References](lab/references/contact_projection_20261013/REFERENCE_FINDING.md),
[static normal-hand panel](artifacts/realism/contact_projection_20261013/projection_reference_panel.png),
[path measurements](artifacts/realism/contact_projection_20261013/projection_path_comparison.png),
and [review/scope](lab/references/contact_projection_20261013/REVIEW.md).

## Total-path duty feasibility research (2026-10-13)

The [new contact-aware total C2 path experiment](lab/references/duty_spline_20261013/RESULT.md)
keeps normal **.7284** anatomy (modeled wrist-to-middle-tip rest chain **17.71cm**),
original owned notes, timing, key commands and untreated left hand. On a frozen
short right-hand window it improves independently sampled **playing 4/21 → 9/21**,
geometry **5/21 → 13/21**, all original releases **3/9 → 9/9**, and maximum skin
penetration **1.510 → .092mm**; both/mixed skin intersections are zero. **Not a
playing pass:** 12/21 samples fail; local exact joint RMS jerk rises **22.58%**
against the unconstrained C2 comparison. Full original all40 native RMS jerk
falls only **2.21%**, and worst jerk is unchanged.

New mandatory boundary checks reject two impossible pinned-entry/exit jobs:
extended drill exit55 still holds a released key at **.739 depth**, and a new
pre-inspection seeded **Hanon No.12** passage has **538/473** endpoint skin
intersections. Neither changing the song nor smoothing the interior fixes those
fixed poses. Actual Blender meshes corroborate endpoint failures and four
selected before/after samples. **527 scoped consistency checks / 58 hash pairs**
reconcile, but performance and comfort remain unaccepted. A same-skin probe
identifies near-positive vertex distances with **negative clipped-triangle key
footprint gap**; a 2μm normal offset is too small to explain the action discrepancy.
Next: physical clipped-footprint support and feasible preparation/release before
freezing boundaries, then held/released skin inversion and unsampled/transfer
checks. Authentic Brée photos and newly image-checked Matthay pp107–108 support
qualitative coordination hypotheses, not ergonomic calibration.

[Matched static poses and photograph](artifacts/realism/duty_spline_20261013/matched_candidate_side_panel.png),
[scoped measurements](artifacts/realism/duty_spline_20261013/duty_spline_measurements.png),
[fixed-boundary findings](artifacts/realism/duty_spline_20261013/fixed_boundary_reference_panel_v2.png),
[finite-footprint diagnosis](artifacts/realism/duty_spline_20261013/finite_footprint_diagnosis.png),
and [reproduction](lab/references/duty_spline_20261013/REPRODUCTION.md).
No whole-clip video, production promotion, or site deployment is claimed here.

## Finite-surface contact and relative motion budgets (2026-10-13)

The [finite skin-footprint experiment](lab/references/surface_contact_20261013/RESULT.md)
adds exact clipped-triangle contact constraints to the experimental rig solver;
it does **not** resize the normal `.7284` hand or change source notes, key commands,
ownership or audit tolerances. Four treatments share one frozen source/warm start.
The batched geometry matches the unchanged scalar clipping audit exactly in
**56 held-contact comparisons per treatment**, including both mesh diagonals.

Clipped contact alone increases between-sample penetration and jerk. The stronger
lead combines denser contact/collision constraints and comparative jerk budgets:
valid playing samples improve **10/21 → 14/21** versus the vertex-only control,
and **13/36 → 22/36** on separate frozen random times. Worst penetration on that
extra grid falls **.105 → .022 mm**. Actual Blender independently confirms held
thumb actuation at **two selected original problem instants**, not a whole path.

**Not promoted:** seven main-grid samples still fail, exact joint RMS jerk exceeds
its frozen no-increase budget by **1.65%**, wrist-chart RMS by **2.05%**; the left
hand still self-intersects and the same seeded Hanon12 still fails prerequisites.
A mesh difference under **.001 mm** can flip marginal key-depth agreement despite
passing mesh parity. Existing tolerances are retained, not loosened. A separate
jerk-cost-only trial is weaker on new times; smoothness must be solved jointly
with feasible contact, neighboring-key clearance and source joins.

**2345 scoped evidence checks / 194 immutable hash pairs reconcile**; this is
consistency, not performance or human-comfort acceptance. Authentic Brée hand
photographs and Matthay thumb diagrams guide qualitative coordination hypotheses;
modern movement literature does not supply numeric comfort cutoffs for this rig.

[Two selected actual contact repairs](artifacts/realism/surface_contact_20261013/dense_matched_panel_v2.png),
[matched reference photograph/diagrams](artifacts/realism/surface_contact_20261013/matched_reference_panel_v2.png),
[four-treatment measurements](artifacts/realism/surface_contact_20261013/surface_contact_measurements.png),
[contact-margin schematic](artifacts/realism/surface_contact_20261013/contact_margin_schematic_v2.png),
and [reproduction](lab/references/surface_contact_20261013/REPRODUCTION.md).
No complete new performance, production controller replacement or site deployment.

## Hand size, coordinated inward fold and temporal counterexample (2026-10-13)

The [new measured coordination study](lab/references/coordination_20261013/RESULT.md)
addresses the oversized fingers and isolated wrist-roll feedback. Archive anatomy
was **37.29% larger linearly** than the `.7284` research rig. Matched scale/camera
mini-viz and a **freshly generated four-second smaller-hand Chopin motion review**
are live on [the review website](https://toymaker.tail2d8af4.ts.net/band/#rig-realism).
The fresh clip still exposes strained left-hand poses and current-controller
contact/anatomy defects; it does not silently substitute a static experiment.

**New idle-interior gain:** thumb-only calibrated rest yields **41/41** sampled
geometry-clear times versus **0/41** inside the 0.208 s inactive-hand window.
Actual selected-hand crossings at three times are **[88,90,88] → [0,0,0]**, with
zero repaired instrument penetration and no interhand crossings. Nonthumb joint
coordinates and wrist/root are unchanged. This has no playing duty and does not
validate transitions into/out of the window.

**New falsification:** a static inward fold reduces roll **11.77° → 5.89°** at a
checked pose, but transferring that one target in time preserves its material
thumb anchor while losing finite contact and penetrating a releasing neighbor.
Combined-clear samples fall **8/13 → 2/13**; actual selected times **4/5 → 2/5**.
A single-point anchor and algebraic C2 are not contact-patch or playing proofs.
The next necessary solver must enforce changing original held/release duties,
all key solids and source-boundary jets with shared temporal coefficients.

The [equal-budget key-margin report](lab/references/actuation_bracket_20261013/RESULT_v2.md)
is also negative: **59/81 control vs 57/81 bracket**. Its corrected v2 preserves
the earlier report and measurements, and fixes an incorrect roughcut attribution:
the separate idle-hand clipping gain triggered those review edits, not the rejected
bracket. Earlier full Chopin/suite roughs retain an oversized archive warning;
none of the experimental repairs is integrated into their performance.

[Five static pose mini-viz](artifacts/realism/coordination_review_20261013/COORDINATION_PANEL.png),
[three actual paired-time mini-viz](artifacts/realism/coordination_review_20261013/TEMPORAL_TRANSFER_PANEL.png),
[matched proportions](artifacts/realism/hand_proportion_20261013/PROPORTION_PANEL.png),
and [fresh smaller-hand clip](artifacts/realism/chopin_calibrated_excerpt_20261013/calibrated_review.mp4)
have explicit provenance and live HTTP byte checks. No perfect-playing, continuous
collision-free passage, clinical comfort or production promotion is claimed.


## Short-hand witness refresh: local clipping reduction is not playing acceptance

The [new short-hand experiment](lab/references/short_hand_witness_20261014/RESULT.md)
uses current `short-fingers-v1` anatomy and unchanged `.7284` scale, original
physical plan, source clock and locked wrist. The previous two-pass solver
found **449 key-triangle witnesses on its final pass without ever optimizing
against them**. A third pass reduces actual Blender maximum key penetration
**.751757 → .090936 mm** and intersecting triangles **449 → 42**. A fourth pass
regresses to **4.981675 mm / 3,151 triangles**. All three static states still
fail original pitch44 hold through **overtravel below key stop**. Zero same-hand
crossings is not playing acceptance.

Solver history now separates optimized/new triangle constraints. The laboratory
chronological runner exposes `--passes`; production defaults are unchanged.
CPU/actual-duty audits now reject retired or untagged models, matching the
renderer. Old level-palm seeds are incompatible with shortened anatomy despite
equal scale; historical artifacts remain unchanged and need their frozen model.

[Matched actual static review](artifacts/realism/short_hand_witness_review_v1/REJECTED_WITNESS_PANEL.png),
[actual failed-duty audit](artifacts/realism/short_hand_witness_review_v1/ACTUAL.json),
[pinned comparison](artifacts/realism/short_hand_witness_review_v1/COMPARISON.json).
Existing skin-contact verifier: **10 tests OK**. Actual playing gates: **0/3**.
Next: bounded feasibility restoration/no-regression descent on fresh short-hand
boundaries, not blind additional passes. No improved-performance movie or
source-connected naturalness certificate is claimed.


## Short-hand feasibility: a quieter accepted boundary, not a repaired passage

The [bounded restoration result](lab/references/short_hand_feasibility_20261014/RESULT.md)
gets one current-short-hand **left boundary** through independent CPU and actual
Blender original-duty checks, after deriving key travel from fixed achieved
skin rather than forcing proposal depth 1.0. Full same-hand crossings and
instrument triangles are zero at that site; actual residual penetration estimate
is **.000317 mm**, within the unchanged .01 mm audit tolerance.

Forward endpoint joint rate falls **11.996 → .570 rad/s (95.25%)**, maximum joint
step **28.64° → 1.36°**, with locked wrist attitude and unchanged anatomy/clock.
[Matched static overhead](artifacts/realism/short_hand_feasibility_review_v1/MATCHED_OVERHEAD.png)
and [oblique](artifacts/realism/short_hand_feasibility_review_v1/STATIC_MATCHED_OBLIQUE.png)
look less clumped; over-abducted thumb and weak knuckle arch remain. These are
static diagnostics, not an improved-performance movie or a comfort certificate.

**Movement still fails:** only 1/5 sampled sites connecting this pose to the
unchanged next source frame passes; folds return (0/4/20/20/26) and contact is
lost. Chronological bounded restoration gets past the old L failure but rejects
**R frame 0 (14 key triangles, 504 same-hand crossings)**: zero complete frames
repaired. Per-pass telemetry exposes raw infeasible descent and bounded-seed
fallback; the laboratory runner exposes opt-in `--feasibility-iterations`
(default 0), without production changes. Existing skin-contact tests: **10 OK**.
No whole-performance acceptance or rig promotion.


## Short-hand ring branch: measured fold obstruction, still rejected

The [paired ring-PIP initialization study](lab/references/short_hand_ring_branch_20261014/RESULT.md)
reproduces the previous R frame-0 report exactly, then isolates a nearly flat
free-ring collision row: -.030788 mm slack, .005665 mm/rad derivative. Its local
linear repair asks for +5.43 rad despite the original legal interval only
1.038..1.798 rad. Legal nonlinear branch changes resolve that one witness but
not the complete hand.

At identical 100-feasibility/50-descent/four-pass budgets, the quarter seed reduces
full same-hand crossings **504 → 345 (31.55%)**, key triangles **14 → 12**;
actual Blender independently reproduces both counts. CPU/Blender surface parity
is .000833 mm over 56,338 vertices, within the unchanged .01 mm gate. The
original little-finger hold nevertheless loses both-diagonal support and has
achieved depth **.966599 versus command 1.0**. Lower and upper-quarter seeds
regress. **All 4 boundary candidates reject; zero complete frames repaired.**

The deepest remaining rows are predominantly ring-PIP skin folds and request
opposite PIP directions. A 12-row joint-space local-linear diagnostic has best
common slack **-.274903 mm** over unchanged legal bounds; this is not a proof
of global nonlinear infeasibility. Rigid wrist changes cannot fix these same-hand
SAT separations. Next is coordinated nonlinear ring PIP/DIP shape restoration
with complete collision/contact constraints, or a separately verified skinning
candidate if legal poses still fold—not accepting a smoother silhouette.

The lab runner adds explicit `--side` and bounded `--ring-pip-fraction` seeds;
production/default gates are unchanged. Held-key proposal depths 1.0 are
explicitly distinguished from original playback depth; original duties are not
reassigned. Existing skin-contact regression: **10 tests OK**. The labelled
[actual static panel](artifacts/realism/short_hand_ring_review_v1/REJECTED_RING_BRANCH_PANEL.png)
is rejected research, not an improved-playing movie. No production promotion.


## Fresh free-digit window: paired sampled prefix clears actual Blender

The [fresh-window report](lab/references/short_hand_free_window_20261014/RESULT.md)
gets both hands through **two native cropped frames** and their five sampled
interpolation sites with original held/release duties, finite depth bands, full
same-hand skin and interhand gates. Actual Blender independently passes **5/5**;
level2 limit-surface parity is **.000932462mm maximum error** across56,338
vertices/site, unchanged .01mm gate. Actual signed penetration estimate is at
most **.003920452mm** within tolerance, not mathematically zero.

The repair starts a **fresh neighboring free-thumb/ring window**, rather than
forcing the short hand back toward the unchanged folded next-frame ring.
Anatomy, scale, skinning, ownership, source clock and12rad/s limit are unchanged;
inside frame0→1 joint rates are **L .592698rad/s, R .883190rad/s**. R's three-frame
side-only window passes3/3 endpoints and10/10 sampled sites. L idle sites are
ineligible (no original duty), not falsely labelled failed releases.

This is **not a source-connected passage**: the unchanged exterior join fails
4/5 sites, pre-crop/body/all-time continuity is unvalidated, and natural elegance
is not certified. A volume-preserving skinning toggle leaves334 crossings and
is not promoted. Fresh nine-frame release-window trials remain pending.
[Same-model static comparison](artifacts/realism/short_hand_free_paired_review_v1/PAIRED_HAND_COMPOSURE_PANEL.png)
is pose research, not an improved-performance movie. No production promotion.


## Short-hand release follow-up: paired9 native geometry, not elegant playback

[Release-window report](lab/references/short_hand_release_window_20261014/RESULT.md)
now restores **9/9 chronological native geometry endpoints per hand**, and actual
Blender paired9/9 geometry clears with unchanged anatomy, skinning and source
clock. Full native interpolation still rejects: L32/40 geometry sample visits,
R39/40; R misses2 held-depth obligations. An original-duty digit5 event knot
plus sampled complete-skin key commands gives R12/12 CPU geometry and7/7 held
sites, versus2/7 for key-only correction without the event. Left neighboring-key
hits remain9/12 geometry. This is a sampled nonuniform diagnostic, not native
playback or all-time clearance.

Discrete RMS joint jerk **increases**1.43955×L/2.56×R versus matched source.
Rate compliance is not elegance. Matched overhead/oblique native stills render,
but vision-review service timed out; no new naturalness verdict or motion movie.
[Static overhead research sheet](artifacts/realism/short_hand_release_visual_v1/MATCHED_OVERHEAD_small.jpg).
Provenance checks reject stale pose and key-scene parity. No production promotion.

Selected actual event/key-curve follow-up now confirms Rgeometry4/4 andheld3/3;
Lgeometry3/4, with12key46triangles/.059397787mm penetration at the retained
counterexample. Four explicit selected sites are not12-site actual verification
or accepted motion. Contact and safe full-hand travel must be solved together
before optimizing smoothness.


## Short-hand clearance versus elegance: guarded C2 and a measured wrist cost

[New measured laboratory result](lab/references/short_hand_clearance_20261014/RESULT.md)
keeps current short-hand anatomy, `.7284` scale and source clock. A **2° bounded
free-joint corridor** plus a held-knot guard reduces exact joint RMS jerk
**10.66%** and acceleration **11.56%** versus the same guarded continuous
source evaluator. Key travel is evaluated from moving complete skin, not a
native command-depth blend. This does **not** globally establish elegance:
wrist-axis RMS jerk rises **26.22%**; short local clearance arches account for
almost all that added wrist penalty.

Sparse passing review is actively falsified: extra actual Blender sites expose
**27 key51 triangles / .065482 mm** at 7+.625 and later **22 triangles /
.094432 mm** near native6 after angular smoothing. A .6 mm local exit arch
and a **3 mm broad return lift starting one native knot earlier** repair those
specific witnesses. The exact final trajectory now has **9/9 reconstructed
actual-Blender selected sites clear**, including **2/2 held and 3/3 release
duties**, zero instrument-triangle intersections and zero same-hand crossings.
Its tiny .000449 mm vertex allowance is recorded, not described as zero depth.
Old changed suffix evidence is excluded instead of silently reused.

[Exact final actual receipt](artifacts/realism/short_hand_clearance_evidence_summary_v3/EXACT_FINAL_ACTUAL.json),
[matched motion and wrist attribution](artifacts/realism/short_hand_clearance_corridor2_broad4_probe_v3/MOTION_ATTRIBUTION.json),
[matched static final review](artifacts/realism/short_hand_clearance_broad4_visual_v3/MATCHED_ASPECT_CORRECT.png).
Native entry/exit and held boundary stay exact; free wrist roots5/6/7 rise
1.265625 / 3 / 1.265625 mm. All changes are opt-in laboratory sources. Existing
rig-motion regression: **3 OK**. [Independently reconstructed CPU union](artifacts/realism/short_hand_clearance_evidence_summary_v3/MERGED_CPU.json)
is **71/71 clear**, including all 65 eighth-grid sites and six extra original
duty-boundary neighbors: **10/10 held, 23/23 release**, zero key-triangle
intersections and zero same-hand crossings. No continuous
collision proof, exterior source join, both-hand/body acceptance, naturalness
certificate or production promotion. Next elegance target: contact-constrained
longer-root corrections, not higher lift or stop-at-every-frame easing.

### Local hand-quality research: thumb posture (2026-10-14)

A small free-thumb correction (base abduction −3°, tip flexion +12°) produces a
subtle, visually quieter/less-splayed left-hand posture on the exact measured C2
crop. **71/71 CPU geometry sites**, **10/10 held + 23/23 release duties**, and
**6/6 independently reconstructed actual-Blender sites** pass; zero instrument
triangles and same-hand skin crossings. This is *not* a jerk improvement:
whole-skin matched RMS jerk ratio is .999899. Wrist, playing index, original
clock/owners, anatomy and skin weights stay unchanged.

A large tip-only curl is geometrically clear but visually rejected as a hook;
just +1° proximal thumb flexion exposes a localized thumb/metacarpal skin fold.
Those witnesses define the next rig-quality repair. Crop exterior transitions,
both-hand/body coverage and physiological naturalness are not accepted; no
production promotion. [Measured result and limitations](lab/references/short_hand_thumb_quality_20261014/RESULT.md),
[final pinned receipt](artifacts/realism/short_hand_thumb_quality_baseabd_evidence_v1/EVIDENCE.json),
[matched actual cover](artifacts/realism/short_hand_thumb_quality_baseabd_visual_v1/cover.png),
[slow matched review](artifacts/realism/short_hand_thumb_quality_baseabd_visual_v1/comparison_slow.mp4).


### Coordinated thumb-base feasibility (laboratory, 2026-10-14)

The local proximal-thumb fold is now avoidable **without changing anatomy or
skin weights**: a coordinated CMC/MCP offset passes **71/71 CPU geometry sites**,
**10/10 held + 23/23 release checks**, and **6/6 independent actual-Blender
sites**. No key-triangle intersections or same-hand crossings at those sites.
A completed negative control shows why clearing archived fold witnesses alone
is unsafe: it introduces **62 new crossings**.

This is a feasibility improvement, not an elegance promotion. The incremental
look versus our *previous selected* thumb posture is subtle to ambiguous in the
wide view; opposing proximal offsets largely cancel distal orientation. Jerk
is effectively unchanged, and exterior joins / full-performance coverage remain
unaccepted. [Measured result and honest limitations](lab/references/short_hand_thumb_coordinated_20261014/RESULT.md),
[pinned evidence](artifacts/realism/short_hand_thumb_coordinated_evidence_v1/EVIDENCE.json),
[previous-selected matched comparison](artifacts/realism/short_hand_thumb_coordinated_selected_visual_v1/comparison_slow.mp4).


### Thumb bend balance: less local kink, not smoother playing (laboratory, 2026-10-14)

Compared with our latest selected coordinated thumb, relaxing MCP/IP by
2°/3° reduces the largest FK chain edge turn **12.68–12.80%** at every
original site. **71/71 CPU geometry sites**, **10/10 holds + 23/23 releases**,
and **6/6 independently reconstructed Blender sites** remain clear.
An initial proximal-bend transfer is rejected: sharper MCP turn and, for three
proposals, **5–38 skin crossings** at entry.

This is not a smoothness or naturalness promotion. Matched whole-skin jerk ratio
**1.0000614** is essentially unchanged/slightly higher; closer still review sees
a subtle, ambiguous reduction in thumb kink. Moving visual review is unavailable
after transport timeouts. Exterior joins/full performance remain unaccepted.
[Measured result](lab/references/short_hand_thumb_bend_balance_20261014/RESULT.md),
[pinned exact verification](artifacts/realism/short_hand_thumb_bend_balance_evidence_v1/EVIDENCE.json),
[closer matched actual comparison](artifacts/realism/short_hand_thumb_bend_balance_visual_v1/comparison_slow.mp4).
