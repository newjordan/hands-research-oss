# Handoff — event-scheduled piano conditioning, 2026-10-21

## Read first / scope

Standing requirement: perfect timing and actual execution on h3/Comfy outputs; do not declare approval from audio/container tests. The task is still incomplete. New iteration report: `reports/research-671292e2416696ee8cfe959cdcc8ad4f-4.md`. Actual repo is `/home/frosty40/h3b_pkg`, outside top-level `/home/frosty40/h3` (not a git repo). Python: `/home/frosty40/h3/mv_tools/.venv/bin/python`. `uvx` and `rg` unavailable; `uv tool run ruff` works. Read prior `HANDOFF_20261021_conditioning.md` if necessary. Existing dirty docs/media, earlier action-source/conditioning fixes untouched.

## This iteration's new source

Three new files only:

- `h3_tools/piano_event_conditioning.py`
- `h3_tools/piano_event_conditioning_audit.py`
- `tests/test_piano_event_conditioning.py`

`render_events` is an ISOLATED renderer, deliberately NOT connected to production `skeleton_piano.py`. Requires explicit pedal list; scales onsets and pedal-resolved damper times onto a global 48kHz dense sample grid (Decimal nearest half-even) and subtracts requested exact dense frame boundaries only afterward. Native sample playback/pitch, attacks, decay, release and room IR remain native-time. Fixed gain, no per-clip normalization. Includes dry and finite causal reverb history before crop. Preserves source events, including wrong/missed action, no score repair. Reports exhaustion in future separately from exhaustion inside output.

## Verified new findings

1. `played.json` stores physical key-damper ends, not full sustain-pedal ends. Existing `blockout/action.py` applies `sampler.harmony_pedal` (or auto), then first change >= release +40ms / afterlast +3s, then native-time note+release and .16 room reverb. Historical report doesn't store schedule. Audit tries harmony, auto, off against actual `action_km02_audio/model.wav` tested interval. Independent original arithmetic includes truncating sample insertion, fractional native duration and exact finite IR preroll. ONE scalar gain fitted per alternative, NO timing fit. Harmony gain0.33991683113479204, residual0.5772798603 PCM16 counts RMS, max1.0004554, mean-0.4997966, corr.999999983615. Auto RMS290.35548, off420.75752. Strong interval-level PCM provenance support, NOT bit identity/full take provenance/score approval.
2. Candidate master1,240,000 samples48kHzstereo. Dense origin39.9+1081/24=84.941666666666...; density4;620denseframes=155source frame intervals (wider than delivered146-frame shot). Five crops248000 each with zero PCM differences relative master. All146 contributing event memberships/insertion samples independently checked:122onsets inside+24preroll;9direct drycarry at0,15only roomcarry. Last count differs from prior deliveredshot note counts due different range. Each clip independently rendered with full prehistory differs fullmaster by max1.49e-8 float. Fixture preroll max3.73e-9.
3. Same7real piano fixture pitches53,56,59,62,65,68,71 vel78 as prior audit. First3840samples of each scheduled attack bit-identical native notes. Native-prefix threshold timing0error across2/5/10/20%; native5%latency9.729..13.854ms after insertion. DOES NOT imply acoustic envelope times4. Matched dense detector (same36000search384RMSwindow as atempo): at5% scheduled vs4xsource acoustic onset -44.520833..-31.5625 densems; bestglobaloffset minimax6.479167 densems. Previous atempo same rerun -141.583..-117.188 densems,12.198minimax. All fixture, NOT H3 contact/transcription. Native-window alternate metric -41.563..-29.188 retained separately, don't substitute for matched detector.
4. Three notes future-exhaust before scheduled dense damper(p57,59,69), but all exhaustion AFTER output ends25.833333dense s:32.073979,30.749625,30.635042s. No in-output exhaustion endpoints. Don't claim current shot dropouts. Limit for longer conditioning/no loops implemented.

## Verification/evidence

FINAL canonical: `results/skeleton_piano/review_20261021_events/canonical_check_v2.log` has7/7newtargetedtestsPASS + full realasset audit PASS. No full suite rerun (prior33tests unchanged). New files Ruff F passed before final last audit metric addition, formatted final. Don't claim final full lint/full suite. No launchH3/Blender.

Final evidence dir `results/skeleton_piano/review_20261021_events/verified_audit_v2/`:
- `event_audit.json`47.9KB has code/input/sample hashes, complete membership proof, pedal fit, crops and both metrics.
- `event_receipt.json`78.6KB all146events (too big for settlement manifest source limit64KiB; referenced by audit normal filesystem only).
- `pedal_candidates.json`14.5KB explicit schedules.
- `event_master.wav`,5event_c{k}.wav candidates isolated only.
- `fixture_native_scheduled.wav`.

`verification.json`checks153hashes including prior realComfy inputs/master, current/previous code and piano samples, PASS. `event_conditioning_incremental.patch`27.4KB contains just3newfiles. Existing inputs/media and older report/evidence unchanged. Earlier first_audit,verified_audit kept unchanged; final use v2.

Reproduce into FRESH dir (audit refuses overwrite):
```
cd /home/frosty40/h3b_pkg
PY=/home/frosty40/h3/mv_tools/.venv/bin/python
$PY -m unittest discover -s tests -p test_piano_event_conditioning.py -v
$PY -m h3_tools.piano_event_conditioning_audit --sfz /home/frosty40/h3_band_TFCV/models/piano_dl/SalamanderGrandPiano-SFZ+FLAC-V3+20200602/SalamanderGrandPiano-V3+20200602.sfz --out /home/frosty40/h3/results/skeleton_piano/review_20261021_events/FRESH_REPRO
```

## Next

Resolve acoustic onset clock (physicalhammer vs4xwaveform envelope) and native latency with explicit tests heldout pitch/velocities, no false global-offset cure. Measure H3 audioVAE roundtrip, dispatch immutable provenance, only then corrected render/consecutive finger-key ownership and strike identity. Prior wrong/missed source musical action still blocks perfect playing. Candidate is not production replacement or H3 approval. Optional independent reviewer spawned twice but both timedout; no substantive review claimed.

Manifest `research-671292e2416696ee8cfe959cdcc8ad4f-4` is intended to reference report, finalaudit, patch, canonicalcheck,verification using immutable atomic no-clobber. No host deposit claim. Do not emit LOOP_DONE unless operator stops/wraps task.
