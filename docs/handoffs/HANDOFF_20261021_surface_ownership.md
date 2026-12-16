# Iteration 10 handoff — source-surface/ownership gate, NOT accepted output

Read `reports/research-671292e2416696ee8cfe959cdcc8ad4f-10.md` and fresh evidence `results/skeleton_piano/review_20261021_contact_path` (R). Package is sibling `/home/frosty40/h3b_pkg` (shell only; read_file outside workspace denied). Python `/home/frosty40/h3/mv_tools/.venv/bin/python`. Blender `/usr/bin/blender` 4.0.2. Existing dirty package changes are cumulative history; do not revert blindly.

## Final implementation

New `blockout/triangle_box.py`: six-halfspace triangle clipping, exact planar polygon area, all-triangle mesh/AABB surface intersections, vertex-blind witnesses, per-label area partitions, finite-footprint triangle top gaps. New `blockout/piano_surface.py`: actual render-level2 skin evaluation, actual posed key-box local transforms for 88 keys, all-triangle area/contact measurements. Adds explicit `--surfaceqa REPORT.json` diagnostic branch to `blockout/blender_piano.py`, no image render. New `h3_tools/piano_surface_check.py`: immutable report paths, all blockout Python/JSON + blend/driver hashes (51 files INCLUDING rig/furelise_cal.json), before/after source/input stability, exact frame/assignment/time coverage, Blender version. Explicit RuntimeErrors not asserts for operational checks: works under PYTHONOPTIMIZE=1. Optional inset-area gate and paired min/max assigned-contact gap limits. Measurement-only success IS NOT take acceptance. New tests `test_triangle_box.py`8, `test_piano_surface.py`4. Doc `docs/piano_surface_audit.md`.

## Measured new findings

Actual C19 `hands_loop/action_20261017/suite_c19/cand/render_take.json`, frame1152 at relative48/absolute87.9: render-level2 =56,338verts/112,512tris. Three colliding actual key volumes with 1mm inset on ALL SIX faces:
- key52 L2 assigned/L2 penetrating:332.679816mm2,878tris. Prior412normalmargin>1mmverts and8.252537136mm max minimum normalmargin EXACT reproduced.
- key53 unassigned/L2 penetrating:18.914136mm2,78tris. Four triangles have all original vertices outside SAME insetbox yet positive clipped patch, combined.286463470mm2. Checkpoint independently reclips3storedwitnesses.
- key63 assignedR3 but R4penetrates10.180968mm2,64tris. R3minimum top gap+.829840mm. Labels approximate unanimous dominant evaluated bone groups, mixed separate.
7frame1149–1155 original areasmm2:104.982166,0,250.810202,361.774921,14.944525,0,0. Clear frames are NOT contact/timing acceptance. Saved decimal timestamps retained.

Tested rigid+10mm BOTHhands control in separate R/candidate_rigid10mm.json,7framewindow; wrist/elbow/rootpos/plan/pads/fingerpoints consistent, unchangedangles/rot/times/keys/press/allotherfields. WindowedgesDISCONTINUOUS,NOTproductioncandidate. At1152 clearsALLinsetarea but all5assignedfingersfloat gapmm10.743932,1.739480,11.038980,10.828099,11.853045. Area-only earlydiagnosticpasses; FINALpairedcontactgate[-1,+1]mmrejectsALL5. ContactgapWHOLEtrianglesclippedfullXYfootprint,notvertexmin. Tolerance explicitly diagnosticNOTphysiological/perfectioncalibration.

## Verification

R/canonical_check.sh/log executed once successfully:8triangletests+4optimizedgates+5priorkeygeometrytests=17targeted. Actualframe1150area-onlypositivecontrol; actualoriginal7framesUNDERPYTHONOPTIMIZE=1rejectexit1; actuallifted1152zerointersectionbut5contactrejectexit1. Saved final canonical_original.json/canonical_lifted.json/canonical_clear.json; R/checkpoint.json generatedbyR/verify_checkpoint.py verifiesexactpriorwitness,newallkeyareas/provenance/clippedwitnesses,clearandfloatingcontrols,sourcehashes. OuterPASS EXPECTS take rejection,not H3 approval. Afterwards17historicalfilespreservedhashes+7finalsourcesnapshots receiptR/preservation_and_snapshots.json; no edits to target sources after checkpoint. Historical action.py,piano.py,key_geometry.py unchanged this iteration. Early surface_*.json measurements precede final contact gate/provenance/calibrationhash corrections; retain unchanged/usecanonicalforfinalclaims. Independentreviewdroveoptimizationassertfix,missingcalibrationbinding,triangle-levelcontactgap,andfloatgate.

## Limits / next

SourcegeometryONLY,notH3pixelsorcontinuous-time. No correction promoted, noComfyqueue/restart/render, noaudioactionrerun (historicalactionstillprivatefingerlift/PCHIP), nofullsuite/lint/GPUclaim. Allaxesinsetexcludesedges; surfaceintersectionmissesenclosedbox; wrongownerzero-depthcontactNOTgated,labelsapproximate; positivesoftareaallowancecanadmitwrongowners; self/interhand/case/nails/stylesoutsideadapter. Need SMOOTHlegalARTICULATEDSAVEDposes preservingassignedcontacts,clearneighbours/wrongowners; matchingcontinuousaction/audio/controls; descent/release/ownership/timing/grareaudit; guardedalignedACTUALH3/ComfyPIXELvalidation. Nooverallacceptancebound,doNOTdeclareperfectorLOOP_DONE.

Report10 and immutable named manifest are published by this iteration; check R/publication_receipt.json. Host deposit/ledger sync not claimed. Preserve all earlier reports/sources.
