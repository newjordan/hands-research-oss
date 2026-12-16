# Iteration 11 handoff — articulated centre feasible, transitions/action feedback REJECT

Read report `reports/research-671292e2416696ee8cfe959cdcc8ad4f-11.md`. Evidence R=`results/skeleton_piano/review_20261021_articulated`. Package `/home/frosty40/h3b_pkg` (sibling, shell only). PY `/home/frosty40/h3/mv_tools/.venv/bin/python`. Blender4.0.2.

## Real change and new evidence

New package `h3_tools/piano_pose_candidate.py`, `tests/test_piano_pose_candidate.py`, `docs/piano_articulated_experiment.md`. Updated existing `h3_tools/piano_surface_check.py` + renderer explicit surfaceQA branch to forward `--inset-m` (default still .001; new canonical=0 full boxes) and verify exact requested inset. Added inset test to existing `tests/test_piano_surface.py`. Historical action.py/piano.py/key_geometry.py UNCHANGED. Do not revert existing dirty package cumulative changes.

Articulated centre frame1152 rel48 abs87.9: left root shift(-1.924,+.010,+.864)mm, replace L2/L4/R1/R4/R5 four-DOF blocks stored in generator. Both root rotations/elbows/plans unchanged; all saved wrist/points/pads rebuilt via rig. Instantiate joint limits incl shifted abduction. Scalar w=(1-u²)^3, radius1/6s modifies ONLY1149–1155. Original take/all non-hand fields/keys/time/press outside-support exact. Target candidateR/candidate_c2.json blends joints toward centre targets; distinct deltaR/candidate_delta.json adds centre deltas to each baseline frame, clips changedjoints. Underlying motion NOT certified C2; clamp interior nonsmooth possible. Thumb-axis mismatch refused, finite positions/limits guarded.

At1152 ACTUALsubdiv2 mesh56338v112512tri/all88 FULL keyboxes area original479.425099mm2 vs BOTHcandidatesZERO. Both fiveassigned gapmm L4/key49 .349814,L2/key52 .349609,R1/key57 .288979,R3/key63 .829813,R5/key66 .199775. Thus sample geometry/proximity±1mm passes conditional ORIGINALkeydepths, not actualforce/contact/perfect tolerance.

Window BOTHFAIL. Target1150 R4 assigned64 floats7.086032mm AND R4penetratesUNASSIGNED63 53.049802mm2;target1153 total425.193907mm2 vs original46.162136 (L4/key49 315.725652,L2/key53 63.305780,R3/key63 rest);originalclear1154 becomes27.021449mm2; delta1150 L2floats4.741540mm. Full table report. R4's role changes across window: cannot blindly extend centre-freefinger posture to pressing64.

## New action feedback evidence

R/action_compare.py unchangedhistoricalmesh action, 0.2kg,1000Hz,chunk.020,cropped1140:1165 RESETSTATE NOTfullproduction. Original/target/delta each24blows. Target21changeddepthrecords max8.99mm, maxmatchedattack16ms/damperrelease56ms. Delta15records max3.54mm,maxattack19ms/release20ms. Match per-pitch occurrence NOTglobalindex (delta reverses L4/key49 vsL2/key52 strikeorder). No score-error claim/audio rerun. Rawactionoriginal/target/delta JSONs;action_comparison JSON34KiB.

R/apply_cropped_action.py makes derived candidate_target_actionkeys.json/candidate_delta_actionkeys.json replacingONLYlocalkeys+explicitmetadata. At SAME1152hands formerlyclear become target66.503308mm2 (R3gap-1.567550mm,R1+2.214584mm,bothR3/R4inkey63),delta290.701180mm2(R1-3.964688,R3-2.184575,R4againkey63). Matching keyaction cannot be frozen; oldaudio reuse unsupported. Historical action uses private fingerlift/PCHIP and coarsemesh contacts; not repaired/identicalto actualsubdivskin, no continuous/fulltake assertion.

## Final verification

R/canonical_check.sh/log GREEN 10targeted optimizedtests(5candidate+5surface), fiveexpectedBlender exits1, independent263explicitfindings. Initial command DIDexecute actualBlender fivejobs PYTHONOPTIMIZE=1 (canonical_initial.log). Finalcommand clearlyREPLAYS immutable source/input/rawbound Blenderreceipts, verifies equality againstpriorindependentaudits, noconflationwith freshjobs/outputapproval. Final R/checkpoint.json fixedexplicit evidence selection; R/verify_checkpoint.py idempotent recheck, noassert statements.

Failed helpers retained: list.tolist serialization; unbounded delta joint violation->separatetarget andclampeddelta; crosscandidate centre dict equals failedfloatnoise->1e-14comparison whileeachcandidateexactregen; firstcheckpointgloballJSONselfreference->fixedexplicitinputlist. *_initial/*_replay retained, notoverwritehistory.

R/preservation_and_snapshots.json binds sixfinalsources R/source_final plusfinalcheckpoint/log/verificationhelpers. 17olderhistoricalfiles + report10/checkpoint10/log10 threehashes preserved. No source edits after finalcanonical. No broad suite/lint/GPU/Comfy generation/queue/restart/media modifications/actualH3pixels claimed. Current take andboth candidates REJECTED; no promotion. Triangleownersapprox, contacttoleranceadmitshover, surfaceintersectionsnotsolid/continuous, self/interhand/case/nails/stylesoutsideaudit.

Next: ASSIGNMENT/PHASE-aware articulated trajectory coupled to moving-key action incl intended attackorder,descent/hold/release, thencontinuous-statefulltakeaudio andmatchingcontrolsalignedactualH3/ComfyPIXELS. No overallacceptancebound; doNOTdeclareperfectorLOOP_DONE unlessoperatorstop.

Publication target immutable named manifest iteration11: .angelX/settlement-exhibits/research-671292e2416696ee8cfe959cdcc8ad4f-11.json. See R/publication_receipt.json once published. Host deposit/ledger sync NOTclaimed.
