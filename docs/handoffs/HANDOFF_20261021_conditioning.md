# Handoff — conditioning sample clock and measured stretcher attacks (2026-10-21)

## Standing objective / truth

Perfect H3/Comfy piano timing and execution is mandatory. Still NOT approved. This iteration makes verified crop/source-window fixes and measures a separate stretcher limitation. No new H3/Blender jobs were launched; existing Comfy inputs/rendered outputs were not overwritten. Original source/action and score defects remain binding. Crop PASS is not event/execution approval.

## Repository and prior state

- Real source repo: `/home/frosty40/h3b_pkg`, branch `comfy-plugin`, HEAD `e22a227`.
- Workspace: `/home/frosty40/h3` (not a git repository).
- Existing dirty docs/media in h3b_pkg were NOT ours; preserve them.
- Prior uncommitted action-source changes in skeleton_piano.py and new piano_action_source.py/tests remain. Do not drop them.
- Previous report: `reports/research-671292e2416696ee8cfe959cdcc8ad4f-2.md`; prior handoff `HANDOFF_20261020_skeleton_overlay.md`.

## New actual-file findings

For `ov_rach_s2_un`, input owner is `ov_rach_s2_ch`:

1. All five actual Comfy `*_c{k}_sound.wav` inputs have **248002** rather than **248000** samples (124 frames, 24 fps, 48kHz).
2. Exact all-sample PCM comparison gives unique start phase offsets **0,+2,-2,0,+2** relative to cached slowed master. Old passes() decimal -ss/-t rounding caused this.
3. Current shot master command rounds source start to 45.0417 (sample2162002, expected2162000) and duration to6.5583 (314798 instead314800 including4800-sample guard).
4. Current master cached PCM is bit-identical to rerun current command, 1255347 samples vs ideal1259200 including tail.
5. Controlled fixture of 7 isolated actual Salamander piano samples through atempo=.5,.5: at fixed5% RMS attack threshold measured dense errors -141.583..-117.188ms. Best constant offset max residual >=12.198 dense ms. Other thresholds2/10/20% residuals16.052/15.573/26.531ms. Divide dense ms by4 only for hypothetical delivery mapping, NOT actual video measurement.
6. Clock-preserving resample_poly(x,4,1) calibration has <=.105 dense ms error but lowers pitch4x, DIAGNOSTIC ONLY. The threshold measurements reflect envelope changes too, not physical note-onset proof or actual shot transcription. Fixture stretched length1250224 vs1259200 ideal.

## Changes in target repo

- `h3_tools/piano_conditioning.py` NEW: trim/audit exact sample/PCM clip crops; atomic destination replacement only after validation, no short-source padding; source stream0 selected. prepare_master: full-decode exact integer source interval +4800 source-sample tail BEFORE unchanged atempo; records actual length and UNVERIFIED dense event alignment; no-clobber publication (os.link).
- `h3_tools/skeleton_piano.py`: passes uses trim; shot_edit creates new masters via prepare_master but leaves existing caches; conditioning_preflight resolves inputs_from owner, verifies frame-range match, exact actual WAV vs master; job/run_all call it after action_preflight before launching/skipping. Subset runs only check selected owner clips. Historical non-shot configurations explicitly uncertified/skipped, not approved.
- `tests/test_piano_conditioning.py` NEW:9 tests, all sample decoded; wiring of passes/shot_edit, overlap, frame124 boundaries, short/missing/invalid, atomic/no-clobber, stale/wrong-phase/duration, source-owner subsets/range mismatch, dispatch rejects bad conditioning with action preflight passing.
- `h3_tools/piano_conditioning_audit.py` NEW: actual-file and real-piano fixture reproduction, hashes, independent calibrated control, exact-window isolated candidate, actual job() rejection after in-memory corrected action config. Fresh --out dir required; never production writes/models.

## Isolated candidate and checks

`results/skeleton_piano/review_20261021_conditioning/verified_audit/`:
- exact_window_master.wav: exact314800 source samples at2162000; atempo output1254975 samples, event alignment UNVERIFIED, no padding/offset correction.
- exact_window_c0..c4.wav: each248000 samples, exact PCM match to intended master interval.
- Original bad native inputs remain untouched.
- Real action-preflight passes with existing corrected source/dense configs IN MEMORY, then actual job() rejects native248002-sample stale conditioning.
- Original source still fails action_preflight first.

**Final verification: 33/33 repository tests PASS; Ruff F, new-file format, py_compile, git diff --check PASS.** Audit assertions PASS; audit code hashes match final source/tests. Nine historical source/soundtrack/corrected-edit hashes unchanged from prior iteration. All evidence in final canonical_check.log, verified_reproduce.log, verification.json, and verified_audit/conditioning_audit.json. Final source/test delta only in conditioning_incremental.patch (relative to prior action_source.patch). No git commit created; preserve all existing dirty work.

## Reproduce

```
cd /home/frosty40/h3b_pkg
PY=/home/frosty40/h3/mv_tools/.venv/bin/python
$PY -m unittest discover -s tests -v
$PY -m h3_tools.piano_conditioning_audit --sfz /home/frosty40/h3_band_TFCV/models/piano_dl/SalamanderGrandPiano-SFZ+FLAC-V3+20200602/SalamanderGrandPiano-V3+20200602.sfz --out /home/frosty40/h3/results/skeleton_piano/review_20261021_conditioning/FRESH_NAME
uv tool run ruff check --select F h3_tools/piano_conditioning.py h3_tools/piano_conditioning_audit.py h3_tools/skeleton_piano.py tests/test_piano_conditioning.py
```
Use `uv tool run ruff`, NOT uvx (not installed/on PATH). Standard tools cannot read outside workspace via read_file; use shell for /home/frosty40/h3b_pkg. Reports/evidence prior iterations must remain unchanged; do not rerun old reproduction to its old output paths.

## Report / local deposition

Full new report: `reports/research-671292e2416696ee8cfe959cdcc8ad4f-3.md`.
Named local exhibit requested by harness: `.angelX/settlement-exhibits/research-671292e2416696ee8cfe959cdcc8ad4f-3.json`, status only reported; no host admission or rewards claimed. Check manifest exists before any publication retry; named publication immutable. Host does /dungeon deposit after checkpoint/ledger sync, not worker.

## Next necessary work

1. Pitch-preserving event-scheduled conditioning/resynthesis from same action played.json, handling notes already sustaining at shot start, note-off/pedal, pitch/velocity. Current atempo on fixture cannot be certified by one offset. Do not silently promote lowered-pitch diagnostic.
2. H3 audio VAE roundtrip and latent padding: KSH3LipSyncLatent encodes input then trims/pads audio tokens, audio mask zero alone doesn't prove sample/event timing. Measure with same fixture.
3. Immutable source/master/control/clip fingerprints at consumption to prevent stale provenance or preflight/use races; current gate is point-in-time exact PCM, not immutable delivery receipt.
4. Only then isolated H3 rendering and consecutive observed fingertip/key ownership/strike validation. No clock or source-data check substitutes for actual-output visible execution.
