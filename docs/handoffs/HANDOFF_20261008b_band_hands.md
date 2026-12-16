# HANDOFF 2026-10-08 late: MPFB2 hands done (the job from HANDOFF_20261008_band.md)

## Done and verified
- **Real hand on the primitive wrists.** A CC0 MPFB2 hand, made on turbo (`~/mpfb_hand/`: portable Blender 4.2.3 + MPFB 2.0.17, archive checksum matches extensions.blender.org). Adult male, MPFB default rig with its skin weights, both hands plus an 8 cm forearm stub.
  Files are in `h3_band_TFCV/blockout/hand_model/` (`mpfb_make_hand.py`, `mpfb_hands.blend`, `mpfb_hands.json`). Blender 4.0 on toymaker opens the .blend with all 44 bones and full weights. (glTF would cap the weights at 4 influences per vertex, so it isn't used.)
- **Bones driven from our joints** (`blender_piano.py --hands mpfb`, the default). Wrist → metacarpal1-4 → finger2-5 1/2/3, and thumb finger1-1/2/3 = CMC/MCP/IP. Each bone is carried by its posed parent, then swung onto its segment (no added twist). Joint residual: 0.01 mm max over 21,600 bone tails.
- **Kinematics match the mesh.** `piano.py --hand mpfb` (default) takes SEG, KNUCKLE, WRIST_OFF/PALM_LEN and FINGER_R from `mpfb_hands.json`. `--hand mannequin` gives the old numbers.
- **Thumb IK with joint limits** (`thumb_ik`): CMC cone ±30° around rest, MCP −10..55°, IP −10..80°. The spare DOF is spent avoiding neighbouring keys. This fixed a web fold that came from the old planar IK swinging the thumb metacarpal 70–90°.
- The hand-centre forward clamp went from 0.03 to 0.065 so a black-key thumb can reach.
- New QA key `reach`: pressing fingertips >3 mm off their key, the same measure for both models.
- Debug flags in blender_piano: `--eye x,y,z --look x,y,z`, `--hide body,case`, and `--frames N` for a single frame.
- Site section "Real rigged hands: MPFB2 (v11)", with clips, close-ups and the QA table. The v10 skin section is relabeled as a stopgap.

## QA (same code)
| | CDL30 mannequin | CDL30 MPFB | KS mannequin | KS MPFB |
|---|---|---|---|---|
| reach miss >3 mm | 0 | 8 | 5,483/23,100 | 6,299/23,100 |
| penetration >1 mm | 1 | 5 | 99 | 759 |
| crossed pairs | 16 | 13 | 540 | 1,001 |
| hit pad | 96.3% | 96.2% | 82.6% | 82.0% |

## Next
1. Knight's Suite reach. Many misses are impossible one-hand spans, e.g. L [25,37,52] = 27 semitones: held notes the fingering keeps while the hand moves. That needs finger substitution / release-on-move in the fingering, plus octave handling.
2. MPFB penetration (pinky 371, thumb 239) and crossing on KS; check after (1).
3. H3 A/B: mpfb vs capsule vs skin plates.
4. Nothing is committed. Uncommitted: README, blender_piano.py, performer.py, piano.py, cameras.py, hand_model/.
