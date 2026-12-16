# Iteration 9: key geometry corrected; real subdivided hand still collides

Read `reports/research-671292e2416696ee8cfe959cdcc8ad4f-9.md`. Target is sibling
`/home/frosty40/h3b_pkg`; use shell there. Evidence:
`results/skeleton_piano/review_20261021_pose_path/` (R).

## Reproduced prior claims before new work

Copied prior canonical action-feedback verifier to R/prior_claims_check.sh,
changed only evidence directory, ran it. Five action tests, original simulator
behavioral negative control, actual C19 1/7/20ms 148-blow exact equality, private
lift witness/pedal distinction and 13 preservation hashes pass. R/verification_canonical.json.
Also independently reran original real20/1ms source with installed mesh resource:
R/replay_original.py, original_real_replay.json/log. Exactly matches saved raw
original, including 209ms/2ms changes and21depths max.127. First run missing mesh
failed; corrected explicit MESH_JSON resource, archived bytes unchanged.

## New source changes and evidence

Action balance rail=.25m but old Blender keys pivot=.15m. New
blockout/key_geometry.py supplies BALANCE,key_pivot,key_rotation,key_rest_yz.
renderer pivots=(x,.25,top), theta=atan(depth*.01/(.25-y0)); black pivot includes top.
Action imports identical BALANCE (comments adjusted); no action behavior change.
Renderer QA now inverse-rotates into actual boxes incl white gaps, not old top/AABB.
New tests/test_piano_key_geometry.py5tests (production AST for build/pose/KB/QA,
inverse, invaliddepth, fixture binding). New h3_tools/piano_key_geometry_check.py
CPU prepare fixture/directmodule orscript; actual Blender check/no graphics via
pose2d; archivedresource negative; optional C19 collision rejection. New docs.

Original production numeric regression170failedsubcases. Actual Blender4.0.2
/usr/bin/blender (not PATH) all88keys17points=1496 at render_take frame1152:
original max.0039999998391604934m;fixed4.808495580876926e-10m. At old witness y
.0465221181511879 original top1.230351mm above physics. No time-offset meaning.

NEW hardblocker: old sphereL2/finger2-3:v140 maps actual meshv1909 resterror.474um;
posedcenters match1.016um. Actual armaturevertex normal key52 penetration8.73918mm.
Real SUBSURF renderlevel2 (56,338verts)460samplesinsidekey52;412 >1mm from BOTH
top/bottom;maxminimum8.252537mm. nearestsurface towitness570.730umaway,
normalpenetration8.228852mm. Oneframe/key,topologycountsnotarea,NOTH3pixels.
Actual collision gate maxallowed0 rejects with specific geometry assertion.
Green wrapper is EXPECTED REJECTION, NOT collision acceptance.

## Final checkpoint

R/canonical_check.sh/log, R/checkpoint.json (5newtests, actualBlenderfixed/original,
specificcollisionrejection, realactionunchangedvsfreshbaseline,13preservation,
6finalsnapshots). R/blender_fixed_canonical.json,blender_original_canonical.json,
collision_rejection_canonical.json. Final sources match snapshots, noeditsafter.
Fixture~300KiB/rawaction~880KiB localnotmanifest. No fullsuite/Comfy/lint/GPU/H3
rerunclaims; nohistoricalaudio/pose/media/reportedit, noqueue/service restart.
FailedSciPyinsideBlenderfixedCPUprep;wrong>5mmguesskilledactual4mm;missingarchive
meshresourcefixed. Reviewerfoundreportonly/stalefixture/bypassedKBbugs now fixed
and targetedtested. Preliminary logs retained.

## Next required

Do NOT approve current take. Need legal articulated saved poses against actual
subdivisions/bed, not contact-onlylift; newmatchingcontinuousaction/audio/controls;
persistentownership/contact/descent/release audits; H3/Comfy actualpixelvalidation.
PCHIPvsFK/horizontalfootprints remain followups,not fixed. Existing earlier
production mismatch guards, liveComfy stale-source and live chainshell warnings
stillapply. Noacceptancebound;don'tdeclareloopdone/perfect.

Publication, if done, is only worker report. Named iteration9manifest is immutable;
check its existence/receipt for publication status. Host ledger/deposit notclaimed.
