# Handoff — Comfy audio VAE center crop and falsely frozen tail

Read `reports/research-671292e2416696ee8cfe959cdcc8ad4f-5.md` for new findings, exact numbers, scope, reproduction. Earlier -1..-4 reports/inputs/outputs unchanged. No H3 sampler, video generation, Blender, service restart/hotpatch or existing-media replacement.

## Current state / mandatory cautions

Actual repo `/home/frosty40/h3b_pkg`; Comfy repo `/home/frosty40/comfyui-h3-audio`. Preserve earlier dirty docs/media/skeleton/action/conditioning. This iteration modified only tracked h3_tools/h3audio_run.py and ks_h3_lipsync.py in h3b, plus 6 new piano_vae*.py modules and tests/test_piano_vae_clock.py; Comfy comfy/sd.py and ignored custom-node source. Also deployed runner `/home/frosty40/h3audio/h3audio_run.py` matches repo exactly. Node source matches too.

**Live service still has OLD modules/model cache. Not reloaded.** Updated runner checks object_info clock_policy sample_preserving_v1 and REFUSES stale service before /prompt. Actual rejection recorded in canonical log. Do not bypass this to render. Need controlled restart coordinated with GPU lease/service owner then audio-only roundtrip verification; not performed here. A manual graph can bypass client capability guard; not server-wide or attested. Original action-source disagreement remains independent blocker.

Comfy GPU server at 127.0.0.1:18191. Queue was idle for audio-only audits and is idle at checkpoint. GPU lease was h3-skeleton; no second GPU model loaded. Corrected realweights probes CPU only. No need to steal/release owner's lease.

## New root cause

VAE defaults crop_input=True; H3 AUDIO branch downscale800, latent_dim2 failed to turn it off. Generic encode crop happens BEFORE inner audio encoder's own right-pad. exact248000@48k ->165334@32k ->164800, losing267leading=8.34375ms and267trailing ->206encodedsteps vs207target. Historical248002 yields165335 ->same164800 left267. KSH3LipSyncLatent zero-pads last step and mask1 despite audio_denoise0 ->1unfrozen25mslatent step. Not a measured25msgenerated sound.

Full1,240,000 master ->826667@32k ->826400, left133, encoded1033. Master-only codec validation misses clip-specific early shift. Corrected crop_inputFalse preserves prefix, inner rightpad ->master827200/1034, clips165600/207; no missingtail.

124frames/24 vs207steps/40 differs+8.333333ms. Hypothetical audio concat adds33.333ms at5thclip start, but final-shot discardsclipaudio/remuxestake: NOT observedfinaldrift.

## Source changes

Comfy sd.py H3 audio branch sets crop_inputFalse ONLY there. Node adds versionedclock_policy, requires crop_inputFalse for audio_denoise0, rejects short encoded audio in frozen mode instead of mask1tail. Explicit nonzero generation modes unchanged. Runner includes policy in nodegraph and queries object_info before frozen dispatch; --dump remains non-dispatching. No automatic reload.

New modules clock_audit(liveaudioonly), fixture(30realnotes+analysis), wrapper_probe(actualshapeonly), nocrop_probe(realweightsCPUstdin), regression_check(8actualComfytests), evidence_check(CPUonlysavedreproduction). New8unittestsclock/dispatch. Scripts neverreplaceproduction files; fresh out dirs.

## Evidence

R=`results/skeleton_piano/review_20261021_vae`.
Actual live event-master audit events_v2 prompt bb976d66-57d8-4069-9ecb-b4daa92796d4 4.617s. Live fixture fixture_v1 prompt2e164e74-fc84-43dc-b3bc-7485cf4aec06 4.428s. 6audiooutputs each masterVAEEncodeAudio plus5 actualKSH3LipSync124framenodes, tinyempty32x32video,no sampler. Histories saved. fixture_source_v1 30isolatedSalamandernotes7pitches3velocities inclnearjoins; exactrawsourceisattackoracle. RMS2mscentered±75mswindow thresholds2/5/10/20%, separatecorrelation±640samples32k. No lag/gainfit changesaudio.
Liveclip5%error -10.6041667..-5.2395833ms median-8.28125;20%-8.541667..-8.1875;corr-267..-266samples. Master5%-6.0625..-1.09375;corr-133..-132.
CorrectedCPUclip5%-0.7604167..+2.6666667ms median-.0052083;bestoffsetworstresidual1.7135417.2%-2.1354..6.2083ms,20%±.166667;corr0..+1sample. Notperfect, notcontacts.
PairedlegacyCPUrestorescrop only, usesnonzero mask to bypass shortguard butNOsampler thereforeoldzerotaillatentidentical. LiveGPUvslegacyCPUcorridentical;onset maxdiff.90625ms acrossall30x4 (notbitidentical). CorrectedCPU repeated3timesrawPCMbitidentical acrossall6outputs: nocrop_v5,corrected_disk_v1,corrected_final_v1 (finalpolicyguards).

Canonical `R/canonical_check_v1.log`:48/48repository tests,8/8actualComfyregressions,113explicit evidenceassertions, RuffF+formatnewcode, compile, bothgitdiffcheck, deployedcopycmp,snapshotmatch,staleserverrejection. `R/verification_canonical_v1.json`30KBcompact summary+hashes. `R/clock_fix_h3b.patch`42KB and comfy.patch869B incremental; excludes earlierdirty work. source_snapshot saved. Detailedanalysis~65KBmayexceedsettlement64KiBlimit; usecompactsummary.

Canonical script is no-clobber and expects old server state. Re-run with fresh verification output name; don'tdeletehistoricalevidence; afterrestart replace staleexpectation withreallivefixedrouteverification.

Failures retained: backgroundlaunchesinconclusive; initialCPUprobe soundfilemissing then replacedwithactualComfyPyAVloader; UnboundLocalError fixed; MKLDNN groupedconv ARM Xbyakerror disablesMKLDNNCPUonly; counterfactual initially countednonzeromask mistakenly fixedto==1; first evidencecheck wronglydemandedGPUCPUonsetsbitidentical revisedtoactualmeasured<=1ms andcorridentical. Optional reviewer timedout noapprovalclaimed.

No overall timing/execution approval. Source wrong/missednotes, attackreference definition, heldoutchords/pitches/boundarytails, persistentfinger/keyidentity/contact and newH3footage stillrequired. Do NOT call loop complete; no acceptance bound.
