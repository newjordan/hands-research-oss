# Handoff — cut-context and fractional audio latent-grid phase

Read `reports/research-671292e2416696ee8cfe959cdcc8ad4f-6.md` (new findings, exact data, commands and caveats). Prior reports -1..-5 unchanged. No H3 sampler/render, service reload, GPU lease changes, production config promotion or existing media replacement. This iteration added only six new source/test files in `/home/frosty40/h3b_pkg` (listed below).

## New facts (beyond prior crop/tail fixes)

- All 40 suite runs S4X use length124/overlap9/firstdense0. Hop115 video frames =575/3 audio tokens. Start lattice phases cycle0,2/3,1/3 at40Hz. Exact PCM does not imply exact codec lattice. These phases ARE NOT measured onset shifts.
- Actual corrected real-weight fully frozen lock/decode boundary fixture (9 independent groups, singles/chords at -10,-2,+2,+10ms relative retained cuts plus5interior controls) differs from continuous encode near cuts, even with actual9-frame overlap.
- 40ms-cut-window relative RMS difference overlap route:29.676%,52.790%,1.587%,95.765%. Last high-note denominator veryquiet -78.58dBFS, absoluteRMSdiff .00011274; must not claim95%audible note destroyed. First two absoluteRMSdiff .00723434,.01428124. All full event window metrics saved.
- Onset errors actualoverlap across9groups at5%RMS threshold -1.1042..+.5625ms; these are native-rate fixture samples, NOT time-stretched production audio or H3 finger timing.
- Paired once-resampled diagnostic distinguishes phase from missinghistory: reset/zero-padmasterlattice/realcontext0/200ms/1s. Phase pad improves three fractional cuts, aligned thirdnegativecontrolunchanged; 1scontext residuals .600%,.724%,.922%,2.200%, NOTzero. Codec has causalattentionprefix in preblock; cannot promise finitehaloexact. Diagnostic crops AFTERdecode; not a drop-in joint latent implementation.
- Exactframe/audio intersection every3videoframes=5tokens. Valid H3 lengths in124..362 with exactaudio span:141,192,243,294,345. Withfirstandov multiples3, startsalsoalign. 141/9 ->hop132frames=220tokens. Actual correctedrealweight141lockdecode:282000@48k->235tokens->188000@32k,0padding,0unfrozen. No H3 motion test or production RUNS edits. Existing294case predates this but alignment audit/pairedmeasurements new.

## Files / evidence

Root `results/skeleton_piano/review_20261021_boundary/`:
- fixture_v1 (contiguous), fixture_overlap_v1 (9-frameoverlap). Both master1240000@48k float, Salamander raw samples. Independentinputevents/hashes.
- codec_v1: corrected actualcodec nonoverlap full+5clip arrays,207steps frozen perclip.
- codec_overlap_v1,v2: correctedactualcodec overlap full+5clips; all6repeatarrays bitidenticalCPU. v2throughfinalcleanprobe.
- context_v2: threecontextsettings; context_v3:fivepairedsettings(-2reset,-1zeropad,0nearestlattice,8tokenshalo,40tokenshalo). v2/v3matching15arrays bitidentical.
- codec_grid141_v1: realweights235token/span test.
- boundary_analysis_v2.json,overlap_analysis_v2.json finalfullmetrics; v1kept unchanged.
- clip_plans_v1.json plannerCLI; actual_temporal_grid_v1.log verifiesactualComfyshape funcs; actual_run_plans_v1.json comparesall40RUNSwithproductionclip_frames().
- verification_canonical_v1.json (43KiB)152assertions,hashesactualweights,usedsamples,sourceSFZ,inputs,decodedarrays,sourcecode; source_snapshot final6files.
- canonical_check.sh,canonical_check_v1.log (successful). Freshoutpathsrequired: nooverwrite forpreviousreceipts. Script expects liveOLDserver stale rejection; after authorizedreload updateexpectation.

Source additions only this iteration:
`h3_tools/piano_clip_clock.py` exact Fraction planner/CLI, diagnosticnotproductionwired;
`piano_vae_boundary.py` fixture/clockassembly/analysis;
`piano_vae_context_probe.py` isolatedCPUactualcodec;
`piano_vae_overlap_probe.py` parameterized actualfrozenlock/decode, sufficientinputchecked;
`piano_vae_boundary_check.py` exhaustive saveddatarepro + exactsourcePCMregeneration andallinputevents;
`tests/test_piano_vae_boundary.py`7newregressions.

Executed canonical `bash .../canonical_check.sh`:55/55repo tests,8/8actualComfyregressions,152evidenceassertions,lint/format/compile/bothgitwhitespace,deployedcopycmp,sourcematch,staleserverrejectionandqueueidleallpass. ONLYlocalcodec/clockevidence,notexecutionacceptance. Actualrunplanscheck laterpassedall40; no sourcechanges aftersnapshot/canonical.

Failures retained: optionalreviewer180stimeout; contextv1helperargorder; initialevidencechecks optionaloverlapmetadata, falseallcutsphaseimproveclaimcorrectedwithnegativecontrol; WAVbytehash regeneration includesnondeterministiccontainerheaderbutPCMexact; JSONshadowPathfixed. Finalcanonical supersedesfailedversions,neverdeleteoriginals.

## Operational blockers unchanged

Comfy live at127.0.0.1:18191 stillOLD importedmodules/modelcache. On-disk priorcrop/nodefixes exist but liveNOTreloaded. Dispatch stillrejectsstaleserverbeforeprompt. Donotbypass. CoordinateGPUlease/serviceowner forrestart,thenrealaudio-onlylivevalidation. Original mixedactionsource guard stillblockswrongsourcecontrols. Event-conditioned candidate from prioriteration isolatednotdefault. Fulljointmodel timing/execution notapproved; persistentfingertip/keyownershipandcontact/release remainsunverified.

Next: alignedlength+explicitcontext design onheldouteventdrivenmaterial; nofractionaltokenpaste; thenjointH3outputandfinger/contactaudit. Nooverallloopcompletionoracceptancecommandbound.
