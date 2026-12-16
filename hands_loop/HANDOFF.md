# Piano hands: all-night perfection loop (handoff 2026-10-09)

Foundation built 2026-10-08 (see `~/h3/HANDOFF_20261008_band.md` and `~/h3/HANDOFF_20261008b_band_hands.md`). This loop takes it to every-frame perfect.

## Start the session

Open angelX on toymaker and enter these separately:

```text
/cd /home/frosty40/h3_band_TFCV
/loop Read ~/h3/hands_loop/HANDOFF.md and run its cycle. Start with the reference study and the missing checks (hand-to-hand, mesh overlap, form), then fix the worst element by the ledger. Log every iteration in ~/h3/hands_loop/LEDGER.md and post to the band site.
```

Pick time, iteration and token limits in the loop workshop. `/loop endless` is there for all night.

## Goal

Hands that play the piano perfectly in every frame:
1. **No overlap.** Fingers never pass through keys, each other, or the other hand.
2. **Correct fingering, never bad form.** Fingers never cross the wrong way. Fingerings follow piano-teaching references, the way a teacher would mark the score.
3. **Comfortable hand and wrist positions while playing.** This means what a good teacher would accept: curved fingers, the knuckle arch holding, a level wrist, no strain.
4. **Proper pressure on the keys.** The fingertip is on the key through the whole press and hold. The key goes down as far as the finger pushes it, and comes back up as the finger lifts.

Two methods: image analysis of real pianists' hands, and watching every frame of our own renders. Numbers find the frames; eyes judge them.

## What exists

- **Code:** `~/h3_band_TFCV/blockout/` (public repo newjordan/h3_band_TFCV, HEAD c2b11ab).
  - `piano.py` (998 lines): fingering, hit pads, collision heightfield, springs, wrist yaw, finger order, joint-limited thumb IK, QA.
  - `blender_piano.py`: Blender render. `--hands mpfb|skin|capsule`, `--view pov|three4|side|overhead|edit|cu`, `--eye x,y,z --look x,y,z --lens mm`, `--hide body,case`, `--frames N | a:b | i,j,k`, `--mark sides`.
  - Also: `performer.py`, `cameras.py`, `dynamics.py`, `feeling.py`, `midi.py`, `suite.py`, `sampler.py`.
- **Hand model:** MPFB2 CC0 rigged hand in `blockout/hand_model/` (`mpfb_hands.blend`, `mpfb_hands.json`, generator `mpfb_make_hand.py`). Each frame, every bone is driven from our joints (0.01 mm residual). The kinematics use the rig's own bone lengths and radii (`piano.py --hand mpfb`, the default; `--hand mannequin` is the old one).
  - To regenerate it, for example with other proportions, use turbo: `~/mpfb_hand/` (portable Blender 4.2.3 + MPFB 2.0.17). Toymaker's Blender 4.0.2 opens the .blend.
- **Keep all three hand renderers working.** H3 will A/B mpfb vs capsule vs skin later, and the mannequin may win there.
- **Uncommitted** in the repo: README.md, blender_piano.py, performer.py, piano.py; untracked cameras.py and hand_model/.
  - Restore point: `~/h3/hands_loop/baseline/uncommitted-20261009.patch` + `untracked-20261009.tgz` (against `HEAD.txt`).
- **Pieces:** `examples/piano/`.
  - Clair de Lune: `clair_de_lune.mid` + `.feeling.json`. The 30 s excerpt is the clean test.
  - Knight's Suite: `knights_suite.mid` + `.feeling.json`. Original theme, then Rachmaninoff Op. 3 No. 2 bars 35–61, then Brahms Op. 118 No. 2. This is the hard test.
  - Also there: `KV331_3_RondoAllaTurca.mid`, with fast scale runs and octaves, a good fingering test.
- **Env:** `.venv_blockout` (numpy, scipy, soundfile, matplotlib, yt-dlp). Toymaker has 20 cores, Blender 4.0.2, Workbench render.
  - The GB10 GPU is shared with the H3 Comfy containers; this loop only needs CPU and Workbench.

### Pipeline

```
P=.venv_blockout/bin/python
$P -m blockout.piano examples/piano/clair_de_lune.mid OUT.json --feeling examples/piano/clair_de_lune.feeling.json --dur 30 [--hand mpfb|mannequin] [--notes-out N.json]
$P -m blockout.piano examples/piano/knights_suite.mid OUT.json --feeling examples/piano/knights_suite.feeling.json [--notes-out N.json]
$P -m blockout.cameras OUT.json EDIT.json --seed 3
blender -b --factory-startup -P blockout/blender_piano.py -- OUT.json FRAMES/ --view pov --frames 360
blender -b --factory-startup -P blockout/blender_piano.py -- OUT.json FRAMES/ --view cu --eye 0.02,-0.26,0.22 --look 0.13,-0.03,0.05 --lens 55 --frames 360 --hide body
$P -m blockout.sampler N.json OUT.wav --sfz models/piano_dl/.../SalamanderGrandPiano-V3+20200602.sfz
```

QA prints into the anim JSON under `qa`:
- `penetrating_over_1mm`, `max_penetration_mm`
- `detail.by_finger`
- `hits.in_hitpad`, `hits.mean_leverage`
- `order.crossed_pairs`: non-thumb neighbours out of order; thumb passes are excluded
- `order.over_splayed`
- `reach.miss_over_3mm`: a key goes down with no fingertip on it

## Baseline (2026-10-08 v11, files in `~/h3/hands_loop/baseline/`)

| | CDL 30 s MPFB | CDL 30 s mannequin | KS MPFB | KS mannequin |
|---|---|---|---|---|
| penetration >1 mm (finger-frames) | 5 | 1 | 759 (max 63 mm; pinky 371, thumb 239) | 99 (max 20 mm) |
| reach miss >3 mm (pressing frames) | 8 / 3,140 | 0 / 3,140 | 6,299 / 23,100 | 5,483 / 23,100 |
| crossed pairs | 13 | 16 | 1,001 | 540 |
| over-splayed | 0 | 0 | 3,511 | 3,304 |
| strikes in hit pad | 96.2% | 96.3% | 82.0% | 82.6% |

Not measured yet:
- hand-to-hand collision
- mesh-level overlap (QA uses capsules, not the MPFB skin)
- wrist and finger form
- key contact through the hold

## The four elements: perfect, and how to measure it

### 1. No overlap
- **Perfect:** 0 in every frame, on both pieces.
- **Already measured:** finger-into-key penetration and non-thumb crossings.
- **Add:**
  - **Hand-to-hand distance.** Both hands in the same register overlap now (Clair de Lune, Brahms).
  - **A mesh check in Blender** (BVH overlap of the posed MPFB skin against the key boxes, the other fingers and the other hand). The capsules can pass while the skin intersects.
- **Real technique to model, not ban:**
  - Thumb passes under fingers 2–4, and 2–4 cross over the thumb. This is how scales and arpeggios are played.
  - A pass must be geometrically clean: the thumb travels under the palm's arch without touching the fingers.
  - Non-thumb crossings (3 over 4, 4 over 5) are rare legato tricks in real scores. Target 0.

### 2. Fingering by the book
- **Spans:** `piano.py:308` `SPAN` already uses the Parncutt et al. 1997 six-value span table per finger pair: MinPrac, MinComf, MinRel, MaxRel, MaxComf, MaxPrac, in semitones.
  - Jacobs 2001 replaces the semitones with physical distances. Use that, since we have real key geometry and real bone lengths.
- **Parncutt's 12 cost rules** are the scoring basis for choosing fingerings: stretch, small/large span, position change count and size, weak finger, 3-4-5, 3-to-4, 4-on-black, thumb-on-black, 5-on-black, thumb-passing.
- **Unit tests from the method books.** The engine must reproduce textbook fingerings:
  - all major and minor scales, two hands, two octaves (e.g. C major RH 123-1234-5, LH 54321-321; F major RH 1234-123; B♭ major RH starts on 4)
  - the chromatic scale (3 on the black keys, 1 on the white, 2 at E–F and B–C)
  - arpeggios
  - octaves (1-5, with 1-4 on black keys for a large hand)
  - Hanon's thumb-passing exercises
  - Czerny Op. 500 vol. 2 is a whole volume on fingering rules
- **Held notes:** the Knight's Suite reach misses are mostly held notes kept while the hand moves on (worst case: LH [25,37,52], a 27-semitone span).
  - Teachers solve this with finger substitution (swap fingers on a held key, e.g. 4→5 silently), redistribution to the other hand, or release.
  - Brahms' inner voices need substitution; Rachmaninoff's four-staff climax needs redistribution.
- **Evaluation set:** PIG dataset fingerings (pianist-annotated, 150 pieces). Measure agreement with what pianists actually wrote.

### 3. Comfortable form
Per frame, per hand, checked while playing. Pick each threshold as one fixed number from reference evidence (pianist footage and data below), and record the evidence in the ledger. Things to check:
- **Wrist deviation:** sideways bend toward the pinky (ulnar) or thumb (radial). Strain shows at the extremes. The hand should follow the arm laterally, not bend at the wrist.
- **Wrist height:** roughly level with the knuckles, neither dropped below the keys nor raised high.
- **Knuckle arch ("the bridge"):** the MCP line stays above the wrist–fingertip line and doesn't collapse.
- **Fingertip joints:** no collapsed or hyperextended nail joint (DIP) while pressing; curved fingers, with PIP flexion in the natural range.
- **Free fingers:** they hover close above their keys, not flying high, and the pinky doesn't stick up.
- **Thumb:** plays on its side corner; the CMC stays inside its cone (already limited, ±30°).
- **Stretch vs move:** over-splay (3,511 on KS) means the hand stretches where a pianist would move the hand/arm. Fix it in the fingering and the hand path, not by clamping the fingers.
- **Arm line:** elbow and forearm follow the hand naturally.

### 4. Key pressure
- **Contact:** the fingertip touches the key surface from first contact to the keybed and through the hold. No air gap, no sinking (target 0 frames over 1 mm either way).
- **Key motion:** key depth follows the fingertip (`KEY_TRAVEL` 10 mm); descent speed follows velocity (loud = faster); the key returns as the finger lifts.
- **Strike point:** near the front edge (`HITPAD`). Raise `in_hitpad` on KS from 82%.
- **Touch:** Matthay's key-descent idea, act through the key to the sound point and no further.

## Ground truth and references

Read these for rules, and turn each rule into a QA check before changing the motion.

### Piano-teaching books (public domain unless noted)
- **Carl Czerny, *Complete Theoretical and Practical Pianoforte School* Op. 500, vol. 2 ("On Fingering").** The rules for scales, passages, chords, substitution and thumb passing. IMSLP.
- **C. P. E. Bach, *Versuch über die wahre Art das Clavier zu spielen* (1753), ch. 1 "Von der Fingersetzung".** The classic fingering principles. IMSLP.
- **Charles-Louis Hanon, *The Virtuoso Pianist* (1873).** Finger independence; thumb passing in the later exercises; scales and arpeggios with fingerings. IMSLP.
- **Malwine Brée, *The Groundwork of the Leschetizky Method* (G. Schirmer, 1902).** "With forty-seven illustrative cuts of Leschetizky's hand": photographs of correct hand positions. Ideal for image comparison. HathiTrust full view (indexed by the Online Books Page).
- **Tobias Matthay, *The Act of Touch in All Its Diversity* (1903).** Key descent, touch, pressure and release. Internet Archive.
- **Otto Ortmann, *The Physiological Mechanics of Piano Technique* (1929).** Biomechanics of fingers, wrist and arm on the key, with photos and measurements. Public domain in the US since 2025. Cited as archive.org `in.ernet.dli.2015.89583` (not verified).
- **Josef Hofmann, *Piano Playing, with Piano Questions Answered* (1909).** Hand position and practical form.
- **Thomas Fielden, *The Science of Pianoforte Technique* (1927).**
- **György Sándor, *On Piano Playing* (1981, in copyright).** Cite its principles only: the five basic motions (free fall, five-finger, rotation, staccato, thrust), and moving the hand instead of stretching.

### Fingering research (computable)
- Parncutt, Sloboda, Clarke, Raekallio & Desain (1997), "An Ergonomic Model of Keyboard Fingering for Melodic Fragments", *Music Perception* 14(4).
- Jacobs (2001), "Refinements to the Ergonomic Model for Keyboard Fingering of Parncutt, Sloboda, Clarke, Raekallio, and Desain", *Music Perception* 18(4).
- Al Kasimi, Nichols & Raphael (2007), polyphonic fingering, ISMIR.
- Balliauw, Herremans, Palhazi Cuervo & Sörensen (2017), variable neighbourhood search for polyphonic fingering.
- Nakamura, Saito & Yoshii (2020), "Statistical Learning and Estimation of Piano Fingering", arXiv 1904.10237. Introduces the PIG dataset: 150 pieces with pianists' fingerings.
  - Terms: research/non-profit per a third-party note, so check the official terms.
  - Use it for evaluation only; keep it out of the public repo.

### Real hand motion (image analysis / data)
- **FürElise** (Wang et al., SIGGRAPH Asia 2024, arXiv 2410.05791): about 10 h of 3D hand motion from 15 elite pianists playing 153 pieces, refined with Disklavier MIDI key data. The best ground truth for wrist angles, knuckle arch, fingertip contact and hand travel.
  - License not found yet; check the project page.
- **PianoMotion10M** (arXiv 2406.09326): a large piano hand-pose dataset. Check its license.
- **"At Your Fingertips: Extracting Piano Fingering Instructions from Videos"** (arXiv 2303.03745): video → fingering.
- **Tipiano** (arXiv 2604.09692): piano hand motion synthesis from fingertip priors; related method.
- **Our footage:** `~/h3/hands_loop/ref_footage/` has 4 clips (`1c_XwFwH2k0`, `apxscaNxwuU`, `oMMslPSLHyE`, `rZznie6UU_o`) plus frame sheets: an overhead study cam on a Rachmaninoff prelude, a side view of Clair de Lune practice, and a hand-posture lesson. For internal study only; keep it out of the repo.
  - `yt-dlp` is in the venv for more.
- **Hand landmarks from video:** MediaPipe Hands (Apache-2.0, 21 landmarks per hand). Measure the same form metrics on real pianists as on ours, and set the fixed thresholds from that.
  - Check for an aarch64 wheel on toymaker; atlas (x86, RTX 3090) works otherwise.

## The cycle

1. **Choose** the worst element from the ledger. Early on, add the missing checks (hand-to-hand, mesh overlap, form, contact) so the ledger sees everything.
2. **Reference first:** read the source for that element and write the rule down as a QA key, with its threshold and evidence.
3. **Change the code:** fingering, IK, springs, hand path, render.
4. **Regenerate** CDL 30 s and the full KS with `--hand mpfb`, and mannequin as the control. Add the scale/arpeggio tests and Rondo alla Turca once they exist.
5. **Ledger row:** every QA number, both pieces, plus what changed and why. A fix that moves another metric the wrong way shows up here.
6. **Watch frames.**
   - Render the worst 12 frames for each metric in close-up (`--view cu`, `--hide body`, two angles), 12 random frames, and a contact sheet of a whole phrase.
   - Look at every image and write what is wrong in each one.
   - Compare against the Leschetizky photos and the reference frames side by side.
   - The QA numbers are a floor; looking is the judgment.
7. **Post** a site section per kept improvement, with clips, sheets and the QA table.
   - Site: https://toymaker.tail2d8af4.ts.net/band/
   - Files: `~/h3/results/band_site/web/manifest.json` + `media/`; rebuild with `python3 ~/h3/mv_tools/band_site.py`.
8. **Commit** each kept improvement on a local branch `hands-loop-20261009`.
   - Author `newjordan <11369410+newjordan@users.noreply.github.com>`, no trailers.
   - Pushing to the public repo, where friends are joining for the hackathon, is the user's call in the morning.

Outputs:
- Renders: `~/h3/hands_loop/renders/<iteration>/`
- Ledger: `~/h3/hands_loop/LEDGER.md`
- Morning summary: `~/h3/hands_loop/MORNING.md`. What got better (numbers + the frames that show it), what is still wrong, what is next.

## Context

- **Why it matters:**
  - These hands drive grey blockout plates that H3 paints over (mode B, video_denoise ≈ 0.92, stem frozen in the audio), so instrument playing stays in time with the music.
  - Piano is first; guitar, drums and bass follow.
  - It's the Comfy Developer Platform Challenge entry, deadline **Mon 2026-10-19, 9am PT**; it must use the Comfy API, Router or SDK.
- **Open from before:**
  - Four knight H3 POV/three-quarter takes rendered on 10-08 and are unreviewed: `~/comfyui-h3-audio/output/ks_lipsync/band_cdl_*_knight_*`. Their plates used the old v3 blockout.
  - H3 runs on the new hands come after the motion is right.
