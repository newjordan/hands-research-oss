# Handoff — iteration28: actual sampler C4 default-root fix and rendered PCM gate

## Mandatory status

Perfect timing/execution of H3/Comfy outputs **NOT_ESTABLISHED**. This iteration generated FOUR real diagnostic sampler WAVs, not H3/Comfy video/render acceptance. No existing output was replaced/promoted, no full-performance acceptance bound. Previous impact/damper/repetition defects remain open.

## Installed change (unlike prior diagnostic-only clones)

`/home/frosty40/h3b_pkg/blockout/sampler.py`: two-site minimal patch admits sample regions without explicit pitch_keycenter and defaults the integer root to60. SFZ reference https://sfzformat.com/opcodes/pitch_keycenter/ HTTP200 says default60. No filename inference, input SFZ edit, clock shift or general SFZ expansion.

Before SHA256 `94924704bbf1c8d186628df5ad95d76e969a140d8baf32336ca66f4927839d20`.
After SHA256 `363ebfbf74b719fabf916bafd795fec5b0521ac21fc92ca29a2627d17de42744`.
New target tests `tests/test_sampler_sfz_defaults.py`. Existing user/research changes elsewhere retained; repo was already dirty. Action.py unchanged SHA256 `c100649742b4c7852f7f85f8323fdad5ce96a91d05af7764500f5a0cf2499399`.

## New concrete finding

All16 local Salamander C4 attack regions omit pitch_keycenter; old loader silently skipped them. Actual pitch60/velocity80 selected A3v11 root57/lovel81–88, then repitched by1.189207115. Fixed chooses native C4v10 root60/lovel73–80. Actual11,176 combinations (88keys21–108 x127velocities):381 unmatched/fallback before,0after; only pitches59–61 change,remaining10,795 identical. Regions464->484:16C4+4disabled pedal-noise entries with keyrange-1; exhaustive supported grid confirms no selection effect from latter.

## Actual audio gate

Directory `results/skeleton_piano/review_20261021_sampler28/`. FOUR actual `blockout.sampler.render` calls before/afterC4 and before/afterA3control,3s48kstereo float WAV, wet0/pedaloff/normfalse. Independent reconstruction directly reads hardcoded known native FLAC, applies sampler velocity/release/resampling convention, inserts at independent floorindices. Does NOT use note()/sample()/region()/renderer to construct reference. MaxPCM error0 in all4,actualWAV readback exact,peaks<1,controls identical hash. C4 difference peak.3398761749,RMS.0495542384 (not listening quality score).

Same existing keypath event engine provides2strikes. Independent ballistic let-off plus linear damper-down confirm onsets .26880196973685977/1.5188019697368598 and ends .4525/1.7025. Fixture is prescribed key path,not real contact physics. Render floor insertion12902/72902,10.303070us early vs continuous event; unique zero-lagtemplate MSE0 vs +/-1/2. Native first nonzero1sample; descriptive1%peakattack393samples oldC4fallback vs436fixedC4:43sample/.895833ms difference with SAME scheduled events. Not physical/perceptual attack oracle,DO NOT shift events to match threshold. Fix doesn't change insertion convention.

## Actual canonical checkpoint

```
bash results/skeleton_piano/review_20261021_sampler28/canonical_check.sh
```
Actual EXIT0:5focusedtests-O;11,176fresh selections;4fresh actual renders;22,786experiment+319source/receiptchecks=23,105;248priorreceiptentries21/22/23/24/26/27 rehashedunchanged. `canonical.log`/`.exit`,`checkpoint.json`,`canonical_receipt.json` sealed. Evidencebindings currentproduction/snapshots,SFZ,FLAC,eventengine,tests,measurements,WAVs. No further overlapping broad test required.

Evidence scripts `experiment.py`,`verify_checkpoint.py`,fixtures,source_snapshot,measured.json,exactpatch,reference,red/greenlogs. First test red3fail/5thenallgreen. First analytic formula omitted division .0089/.5; verifier rejected before WAV generation; corrected formula, initial failure preserved `measurement_initial.log`. No measured event corrected to fit.

Use PYTHONPATH=/home/frosty40/h3b_pkg and `/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python`. SFZ `/home/frosty40/h3_band_TFCV/models/piano_dl/SalamanderGrandPiano-SFZ+FLAC-V3+20200602/SalamanderGrandPiano-V3+20200602.sfz`. Source paths sibling require shell (read_file confinedh3). rg absent,usegrep;grep no-match exit1 not evidence failure. Read-only spawn discovered APIs/loader risk,all claims independently measured here.

Report `reports/research-671292e2416696ee8cfe959cdcc8ad4f-28.md`; optional immutablemanifest28 explicit report/measured/handoff/patch statusreported only. Host sync/admission separate notclaimed. Keep earlier and published evidence unchanged.

NEXT: reconcile continuous SAME-clock impact/damper order,not block reorder; preserve illegalcatch26 and load24. Sampler patch not generalSFZ (note names/samplemetadata/keyshorthand/global/control inheritance unsupported). Validate full instrument/pedal/room and realcontact scoreonset/duration/velocity,render actualH3/Comfy audiovisual,bind independent acceptance. `_dry` action path still has reverb unless wetexplicitly0. Neither nativeaudio samplecorrectness nor count-only tests certify graceful hand execution.
