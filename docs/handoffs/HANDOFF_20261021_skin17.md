# Iteration 17 — actual mesh compliance diagnostic, execution REJECTED

Read `reports/research-671292e2416696ee8cfe959cdcc8ad4f-17.md`.
Evidence: `results/skeleton_piano/review_20261021_skin17/` (R).
Python: `/home/frosty40/h3/mv_tools/.venv/bin/python`.
Sibling source package: `/home/frosty40/h3b_pkg` (P), use shell for that path.

## New ground

Actually evaluated prior scalar skin-only hypothesis on production Blender
subdivision2 meshes, not just action contact points. 17 captures, 56,338 verts,
112,512 tris each, same topology/owner weights, all 88 actual posed key transforms.
`capture_mesh.py` monkeypatches `blockout.piano_surface.audit_frame` only in its
own Blender process, calls unmodified production checker and saves mesh_00..16
NPZ + control_raw.json. No renderer/rig/action/source trajectory modified.
Control matches archived phase control area <1e-12 m² each sample. Query times
87.984..88.025 s, 19 owner/key observations; 4 owners L3/L5/R1/R5. Offsets taken
from iteration16 `coupling_measurements.json`, not newly fit to surface gaps.

NEW P source `h3_tools/piano_skin_compliance.py`, test
`tests/test_piano_skin_compliance.py`, docs `docs/piano_skin_compliance.md`.
Post-skinning group-normal blend, optional isotropic3DGaussian about posed proxy.
Action compression reference deliberately UNDEFORMED. Isolated numpy triangles,
NOT actual installed Blender modifier or renderable deformed animation.
5/5 focused unit tests observed green under -O; recorded focused_test_receipt.json.
No full repo-suite claim. Existing P files untouched.

`evaluate_mesh.py`: four fields all REJECTED despite all19 contact gaps +/-1mm.
weighted: max abs gap .101453mm; 7/17 key intersections max5.163784mm²;3samples
normal-rotation warnings, max9 at88.025;edge ratios .094889..1.673765. Gaussian12
maxarea28.965870mm², gap.317040mm; Gaussian24 area8.859958 gap.153075;neither
>90normalwarnings. Hard-owner seam stress control max69 normals >90, edge up7.8988.
>90 original-world-normal warning is NOT itself topological inversion proof.
Independent box replay reproduces baseline allkeys. 122 explicit evaluator guards.
Initial verify_initial.py 39 bound checks. Two first evaluator startup failures
preserved logs: float key normals strict1e-10 reject; keyword-only triangle_labels
miscalled. Fixed eval normalizes only after <1e-6norm check. Successful run exit0.

`test_clearance.py` RETROSPECTIVE candidate Gaussian24mm +0.4mm activeowner
normalmargin selected AFTER firstfields;NOTindependent/preregistered data.
clearance_00..16.npz saved. All88keys clear atall17times exactmeasuredarea0,
19gap+.243004..+.438334mm, no >90normal or collapsedtriangles.
BUT `check_self_intersections.py` Blender zeroepsilon BVHTree all triangles,
exclude pairs sharingANYvertex, baseline subtract same IDs =>NEW L3:L4 crossings
131/160/226/158/101 at indices11..15 (88.012/.015/.017/.020/.022),TOTAL776pair
OBSERVATIONS,NOTuniqueovertime/episodes. Baseline already has intersections.
Totalscanhide:sample11 542->538 total but131new;endpoint16 61->61 and0new.
`verify_intersections.py` independentfloat64 noncoplanar segment/triangle solves
ALL776strictinterior candidate crossings, none strictfororiginalsamepairs;
2analyticpositive/separatedcontrols. Concrete sample13 triangles64661/91538,
edgefraction.5255345578,bary[.2905811504,.3009645100,.4084543395],point
[-.1441577317,.0454424824,.0442552261]m. Witness coordsandIDs saved.
Thus keyclearanceSUCCESSISNOTexecutionacceptance;fullcandidateREJECTED.

`measure_material_strain.py` pertriangle QRchart/SVD exactprincipalstretches
relativeoriginalPOSEDsurface,NOTphysiologicalrestmaterial. 2analyticcontrols.
Edges .861603..1.037382 but principal stretches .819704..1.107237;
4645endpointtrianglesoutside[.9,1.1];noapprovedmaterialthreshold. Area.858806..1.030374.
Maxsampledaddedfieldvelocity.834448m/s88.012->88.015;supportoffintervalR
87.989->87.992 .372583m/s. FinitedifferenceNOTcontinuousjerkproof/graceacceptance.

## Canonical saved result / preservation / publication

`bash R/canonical_check.sh` exit0; **3341 bound diagnostic checks**, checkpoint.json
exclusivecreated,canonical_check.log saved. 117 explicit source_manifest bindings;
canonical_receipt.json 22SHAfiles independently rechecked. Includes reconstructed
clearancefield,originaltopology,19contacts,allkeycoverage,crossingwitness equations,
verdictseparation,hashesandpreservation. Read-only recheck `python -O R/verify_checkpoint.py`
(nooutputarg). DoNOT reruncanonicalintosamecheckpointpathorregenerateNPZ/results.
result_summary.json compactUTF8deposition with keyfindings+witnesses.
Historical:subframe864/864,phase944/944,iteration16receipt17/17unchanged.
Older motion877/879 same two later changes action.py+piano_surface.py,nomissing.
Reports1..16 unchanged. No action replay/audio/image/video generation/Comfy request/
service probe/outputpromotion. Two diagnostic Blender processes (capture + BVH).
Optional reviewer timed out; no unreturned reviewer claims adopted.

Immutable manifest `research-671292e2416696ee8cfe959cdcc8ad4f-17` planned/published
with four explicit UTF8 artifacts report/result_summary/checkpoint/receipt, all
reportedONLY. Host deposit/ledger sync NOT performed by worker.

## Next

Do NOT deliver independent owner-normal compliance: it exchanges key penetration
for inter-finger crossing at intermediates even when endpoint looks clean.
Not proof all compliant models impossible. Next constrained contact solve needs
joint all-key + inter-finger nonpenetration + spatial material regularization +
support-aware temporal continuity; change joints/root if field alone infeasible,
then replay action consistently. After local mesh pass: intended score-phase,
fullhistoryaction/audio,actualdeformedsequence,H3/Comfypixels/soundtrack/grace.
Timing/gracebudgetsandacceptancecommandstillunbound. ExecutionREJECTED.
