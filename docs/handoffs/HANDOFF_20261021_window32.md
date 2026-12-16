# Handoff — iteration32: pre-window sampler repair, real score witness, wet-history blocker

## Mandatory status

Actual perfect H3/Comfy timing/execution **NOT_ESTABLISHED**. Direct production audio-window repair installed; no new trajectory, full action.main replay, Blender/Comfy video, or performance accepted. Diagnostic WAVs only. No global acceptance command bound.

## Direct target edits

- `/home/frosty40/h3b_pkg/blockout/sampler.py`, `render()`: negative onset floor-grid placement with source/destination intersection. Synthesizes original age/pedal duration, mixes only visible suffix. No waveform restart at zero. Before sampler SHA268a56ed888396b254ce9440a7f5076460ac2c31b95b79adbea859b0d1813fe0; after **d735f0f5a8c4d12a5b0b188737c68e188af5d71baff4681c6bcbac3170723657**. Exact doc+placement-only delta checked. Retain28SFZ default root and29runtime48k guard.
- New `/home/frosty40/h3b_pkg/tests/test_sampler_window_contract.py`,13tests.
- Production action unchanged **c100649742b4c7852f7f85f8323fdad5ce96a91d05af7764500f5a0cf2499399**. No mass/guard/reorder promotion.

## New concrete findings

1. `action.main` admits score starts from t0−.05 then subtracts t0. Old negative NumPy destination indices crash admitted pre-window notes. Initial9tests old:5errors+1failure. Fixed13focused pass; source phase/release age/multi-note mix/pedal/right boundary/silent-past/both-boundary/translation controls.
2.40render attempts **per replay**:27completed+13expected old-version ValueErrors.6native cases (pitches60/57/61 × dry/timedpedal) alloldfail,newfloat32exactindependentreference. Nonnegative dry/wet controls bitidenticalbefore/after and to retained29decodedPCM.9phase cases:6olderrors,1oldsubsamplemismatch,2oldsilentcontrols. Native dry binary-exact translation/crop equal.
3. Actual Knight's Suite MIDI witness using exact action50ms selection rule (NOTfullaction.mainrun): t0=1.2249999999999999,t1=1.3499999999999999; rebasednote[-.02499999999999991,.355,52,70,2]. Oldraises,new6000framesmatchesindependentrealbankPCM. `score_window_dry.wav` PCM73a351d14fa42927576b04339a7681dd53d58f1b4c80385793d685b3a24a9a52.
4. **Wet-history remains false.** Pre-window480-frame impulse at−31.25ms is dry-over but still excites room. Clipping first makes shortwetexactzero,whilelongrendercropnonzero. Peakdiff.00010839952595871518,RMS.00002439131299366667. `wet_cold_start.wav`/`wet_history_crop.wav`. Not a perceptual claim; no room fix installed. Normfalseallcomparison.

## Actual verification

```
bash results/skeleton_piano/review_20261021_window32/canonical_check.sh
```

Actual final EXIT0 in canonical.log/.exit; create-only checkpoint.json.13freshfocused−O; **244freshfullregression−O** in separately source-bound regression.log/.exit; additional25sampler−OOtests. Earlier240testlogretained.83experimentpredicates/replay,697verifierpredicates;467/467priorreceiptentriesunchanged,458distinctpaths,15receipts(421through29+25audit30+21passive31). Counts not musicalaccuracy.

Canonical does2actual40attemptreplays(experiment then verifierrecompute)=80attempts54completed26expectedolderrors; not80independentcases. Full244suite genuinely run this iteration; canonical hashes133entries(log/exits+131Python sources) rather than rerunsfullsuite. Exactliveafterhash/delta/snapshots,11actualinputhashes,stored/freshmeasuredequality,WAVbyteanddecodedPCMbindings.

## Evidence

Report: `reports/research-671292e2416696ee8cfe959cdcc8ad4f-32.md`.
Directory`results/skeleton_piano/review_20261021_window32/`: experiment.py,verify_checkpoint.py,canonical_check.sh,source_before/,source_snapshot/,sampler.patch,target_bindings.json,regression_bindings.json,measured_final.json,summary_compact.json,fixtures/,diagnosticWAVs,logs/exits,checkpoint,canonical_receipt.json. measured.json/experiment_initial.py/measurement_initial.* are earlierfullyrealrun beforeexpandinginputbindings; finalsourceusesmeasured_final.json only. Oldfailedtests retainedred.log,green_attempt1.*,tests_attempt1.py;firstgreenpedaloracleforgotrightcrop;fixedtestonlynotproduction.

Directsecondaryreview supportedclippingalgebra andfinitepositiveequivalence,requestedaddededgecontrols;advisorynotacceptance. Sibling package outsideworkspaceuseshell. Do not modify oldpublishedreports/evidence/receipts. Namedmanifest32workerreportedonly;hostsync/deposit/admissionNOT_CLAIMED.

## Necessary next work

- Declare output-window state contract: include older held/releasing notes, preserve absolute pedal and sample age, warm room/reverb state or explicitly coldstart, gain. Current action lookback only50ms omitsolderheldnotes; NOTfixed. Actualcoupledmodelandactioninitializationnotaccepted.
- Floor-grid timing only, nofractionaldelay; floatingtranslationneargrid/envelopelengthboundariesnotuniversallyinvariant. Demonstratedbinaryexacttranslationonly. Generatesdiscardedprefixbeforecropping;nooptimization.
- Continuoussharedclockforhammer/jack/damper/reset/release remainsnecessary;preserve26catchpositivecontrols/24loadsemantics/bothmassmodes/history/chunks. Earlier31passivecalibrationobstructionstillconditional,notrealpianodisproof.
- Fixedrealcontactscore/owner/onset/release/velocityreplay,collision-safegracefularticulatedtrajectory,actualH3/Comfysound+pixelsandindependentacceptancebeforeclaimingperfectexecution.
