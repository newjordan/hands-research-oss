# Handoff — iteration 7 final suite/delivery clock checkpoint

## Read first

- `reports/research-671292e2416696ee8cfe959cdcc8ad4f-7.md` (full findings, failed versions, blockers).
- Evidence root `results/skeleton_piano/review_20261021_delivery`.
- Final canonical receipt `canonical_check_v4.log`, script `canonical_check_v4.sh`, hash receipt `verification_canonical_v4.json`, actual asset `real_assets_canonical_v4/audit.json`.

Target `/home/frosty40/h3b_pkg`; Comfy `/home/frosty40/comfyui-h3-audio`; workspace `/home/frosty40/h3`. Earlier dirty edits/docs/media kept. No historical output/site replacement, Comfy prompt, sampler, GPU lease/reload, or shell restart.

## New substantive finding

Actual existing two-shot `suite_skeleton_final.mp4` has463 video frames, EVERY PTS offset +21/512sec=41.015625ms vs intended i/24, audio starts0; exactly reproduced current shell concat complete per-shotMP4/AAC inputs. Historical/reproduced audio presented926896 vs intended926000. Paired same concat/encoder: output-an AFTERdemux retains start_pts504@1/12288; stripaudio BEFOREdemux produces start0. Not just adding-an! Corrected video-only filterconcat thenONE continuous original soundtrack interval gives463frames atPTS0,i/24;926000presented samples; decodedAAC926720 withpacketpadding. Corrected fullstereo decodedwaveform bitidentical to continuousAACreference. Historical/reproduced normalizedlags vscontinuousAACreference seven8192samplewindows±3072: first3at48000,192000,432000 all+1024samples; next4at462000,480000,600000,840000 all+1872; corr>.998,RMS>1e-5. Correctedall0,corr1. No offset applied; NOT hand/contact latency. Single globaloffset cannotfix changeatcut. V1rawcorrelation biasedquietnonstationarywindow, v2normalizedfixed and embeddedcanonicalaudit.

Oldprimaryfinal_shotmovie_timescaledefect ALREADYknowniteration1, notnewfinding. Nowinventory26configuredshotfinals:expectedvideocountall26;23audiopresentationshort16..896samples,3clockpass(narrowonly). No attributionofallhistorytoonecommand. Fresh realH3paireds01x4p/suite_s01 nominaldefaulttimescale61968/463968vs62000/464000;fine48000matchesguardeddecodedAACexact. Historical61440/463872differsfromfresh.

## Source changes

New h3_tools/piano_delivery.py (rationalframePTS/count/end, shortsourceexactPCMtrim, densecoverage, temporaryencode/presentationvalidate/atomicreplace, contiguoussuitevideoonly+onecontinuousoriginalsoundtrack), piano_delivery_audit.py (realassetrepro+controls+lags+hashes), tests/test_piano_delivery.py(11tests), docs/piano_delivery_clock.md. skeleton_piano.py join/final_shot/legacyfinalusegate;legacyfinalrequiresallclips;_catvideoonlyfilterevenov0; suite_final and CLI `suite-join OUTPUT KIND RUN...` (final/triptych/inside),actionpreflightbeforenewmux. pre-existingtests/test_skeleton_piano_timing.py mockboundarynarrowedonly,exactsource/duration/decodedcoverage/zerolagassertionspreserved.

Workspace suite_chain.sh and suite4_chain.sh on-diskjoinsnewCLI;contiguouscompletedprefixonly;stoponreject.Oldcopies shell_before/. Actualfunctions testedfakecommandrecorder shell_wiring_v1.json, no publication. No-reloadwarningbelow.

Verifiedfaults beforepatch:31framefixture shortaudio46000vs62000;shortvideoaccepted59392vs62000. Newguardrejects;sentinelpreserved+tempcleanupaftershortsources/video/forcedpostencodebadspan. Lastframeendchecked(oneframe1secondnegative),origins/non24reject. 5x124ov9codedframes=>584dense=>146retainedidentitiesexact0,4..580. Muxall40S4Xlengths35unique+5extra=40distinctrealFFmpegcases,NOT40H3renders.

## Final receipts

66/66repositorytests;actualComfy8/8freshactual_comfy_regressions_v1.log;previousboundary152assertionsreproducedinprevious_boundary_canonical_v4.json. Priorunverifiedclaimmapandfreshall40configs previous_claims_revalidation_index_v1.json(20KB);fullplansv1larger133KB. Canonicalv4lint/formatnewfiles,compileprod/test,gitdiffcheck,bash-nbothscripts,source_snapshot_v4exactdocs/code/tests/shells,input/outputhashes&26historicalfilesunchanged,liveComfystalegateblocks,queueidle. final_preservation_check_v1.json no codechangedaftercanonicalv4. canonicalv1failedexistingglobal-subprocessmock,newlengthtestNoneAPIassumptionresolved;canonicalv2/v3greenintermediatesonly. Optionalreviewtimedout;partiallastframedurationfindingindependentlytested,no fullreviewclaim.

## Hard blockers / next

production_gate_v1.log actualnewCLIrejectsfirst2shots BEFOREmux:actionsource149/243mismatchtake0;nooutputcreated. CorrectedisolatedsuiteNOTproductionreplacement. Needcorrectaction/controlassets,coordinatedComfyreload/liveaudioonlycheck,jointmodelboundarypersistentfingerkeycontact/releaseaudit. Codec/muxclockaloneNOTperfectplayingorgrace.

**Live shell process4063292 `bash .../suite4_chain.sh`, startedOct20, alreadyloadedOLDfunctions. On-diskeditdoesNOTreloadit. suite4.goabsentatfinalobservation. Coordinate safe restart/reloadbeforeusingchain;didnotkill/restart.** LiveComfystilloldimportedclocknodes/dispatchblocked;didnotreload. NewCLIretainsactiongate.

Report+explicit16artifactmanifest intended atomicallyno-clobber .angelX/settlement-exhibits/research-671292e2416696ee8cfe959cdcc8ad4f-7.json,allreported(workerclaimonly). Hostdepositonlyaftercanonicalcheckpointreceiptledgersync;nohostdepositclaim. Noacceptancebound,nogoalcompletion/LOOP_DONEunlessoperatorstops.
