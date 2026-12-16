# Iteration 16 handoff — no performance acceptance

Report: `reports/research-671292e2416696ee8cfe959cdcc8ad4f-16.md`.
Evidence R=`results/skeleton_piano/review_20261021_gate16`.
Package sibling `/home/frosty40/h3b_pkg`; Python `/home/frosty40/h3/mv_tools/.venv/bin/python`.

## New code and evidence

1. FIXED `h3_tools/piano_key_geometry_check.py`: all removable assertions replaced with explicit `require` runtime checks preserving AssertionError caller contract. NEW finding beyond known fixture hole: final geometry/negative-control/collision verdicts also removed by -O. Isolated old final-verdict AST reproduced FOUR invalid accepts under optimization (all reject unoptimized). `probe_old_verdict.py/json/log`; NOT actual new Blender scene. New `validate_verdict` unit-testable outside bpy; checks finite/match/negative-control and collision witness/count/bound. Keyboard exactly pitches21..108. Pre-change checker/tests saved `source_before/`. Modified tests file: 8/8 optimized geometry tests green, including formerly5failure fixture regression. NO full repository suite rerun; do not claim full -O green. Tests log saved.

2. NEW `h3_tools/piano_contact_coupling.py`, tests(5/5 under-O), docs/piano_contact_coupling.md. Exact local normal-shift equation F'=K'*max(delta-h/cos(theta),0)*(lambda+h*sin(theta)/L). Interval solver checks monotonicity and unclipped lever. Experiment driver R/run_coupling.py queries SAME saved-context canonical joint/FK/LBS path at17archivedtimes87.984..88.025; DOES NOT replay action. 19ownerpatchobservations; verifies v2/v3 support+keys+renderinputs+clocks, interiorproxyfootprints,zero private lifts, independent force arithmetic<1e-10N,direct translatedforce identity. 224explicitguards. Synchronous expected source v3 selected; surface raw v2 livekeys actual archived.

3. NEW FEASIBILITY REJECTION: even per-owner CONSTANT linear stiffness cannot preserve recorded same-support forces+keys while BOTH proxy and associated rigid skin patch are normally displaced into existing +/-1mmgapband. L5 interval intersection requires K>=2920.349N/m but <=1475.898; L3 >=2546.469 but <=733.044. Lowerwitness endpoint88.025; upperwitnessL5=88.010,L3=88.012. Restricted common-normal, same-support, fixedstate model ONLY; not general articulated/nonlinear/dynamic impossibility. Endpoint with existing K1000 and exactvisiblealignment forceL5falls6.674017->1.409454N,L3 6.432433->1.631368; static arithmetic NOT changed simulation/events.

4. PROMISING BUT UNREALIZED: keep action proxy undeformed as compression reference, apply skin-only h=delta*cos(theta)-b_owner; b calibrated from earliest observed gap+normalcompression.4calibrationrows,15remaining ownerpatchobservations max predictedgap .101453mm (L5 .050919,L3 .101453,R1 .012542,R5 .030280mm). Retrospective neighboring temporal holdout NOT independentpreregistereddata. Unmodifiednegativecontrolstill>5mmgap. No deformation field, actualmesh test, continuity, collision, strain/anatomy or scoreintent certification. L5 proposedskinshift-.734413..+6.062578mm;L3-1.246850..+5.266004mm (not justhover). Need small actualevaluatedmesh deformation experiment before generation.

## Checkpoint / preservation

Canonical `bash R/canonical_check.sh` exit0,130boundevidencechecks,13targetedoptimizedtests receipts,executionREJECTED. Writescheckpoint EXCLUSIVELY; DON'Trerunscriptintoexistingcheckpoint. Readonlyrecheck: python-O R/verify_checkpoint.py (nooutputarg). Canonicalreceipt17SHA bindings checked, includes report, sources, logs/checkpoint. Source_manifest binds inputs/code/results before finalchecker. No new action replay, Blender, Comfy,codec,media,servicequery,dispatch/deploy done. Action/skin/render trajectory/audio source untouched.

Currenthistoricrehash motion877/879 same2laterchanges(action.py,piano_surface.py);subframe864/864;phase944/944;nomissing. Newlyrepairedkeychecker absentfromthese3sets;prechangebytesseparatelysaved. Earlierreports/resultsunchanged. Canonical uses existingtestreceipts, nooverlappingbroadsuite.

Immutable atomic noclobbermanifest `.angelX/settlement-exhibits/research-671292e2416696ee8cfe959cdcc8ad4f-16.json` published4explicitUTF8sources report/couplingmeasurements/checkpoint/receipt, statusreportedONLY. Hostdeposit/ledgersyncNOTperformed. Never declareloopcomplete.

NEXT: versioned diagnostic actual evaluatedmesh compliance with explicitundeformedproxy-vs-skinreference semantics; independent all-key+hand contact/collision, pressure/spatial/continuity/strain checks. Or coupledarticulatedsolver iffieldfails. Then samecontrols fullhistory action+audio, intendedscoreclock/fingerphase, actualh3/Comfypixels+soundtrack andgrace. Digital surrogateQA is not outputacceptance; no timing/gracebudget bound.
