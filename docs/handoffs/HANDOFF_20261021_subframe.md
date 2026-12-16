# Handoff — iteration 13 subframe geometry / ownership gate

Standing objective: develop hand classifiers and perfect/graceful piano execution; operator requires perfect timing/execution on h3/Comfy outputs. NO output accepted or promoted.

## New result

Report: `reports/research-671292e2416696ee8cfe959cdcc8ad4f-13.md`.
Evidence root: `results/skeleton_piano/review_20261021_subframe/`.
Canonical command: `bash results/skeleton_piano/review_20261021_subframe/canonical_check.sh`.
Saved command exit 0: `canonical_check.log`, `canonical_receipt.json`, immutable `checkpoint.json`.
112/112 normal repo tests, 9/9 optimized targeted tests, 807 evidence checks, 15 source/driver bindings.

1. Original and articulated delta paths from frames 1154→1155, absolute 87.9833→88.0250 s, 17 render samples each: ZERO intersection for both PCHIP and linear key-depth interpolation. This kills the suspected between-clear-knot collision lead only at tested resolution/context, NOT continuous or full-take clearance.
2. Four of five assigned endpoint gaps still exceed +1mm (original: R1/57 2.132324, R3/63 2.788591, R5/66 1.424528; next L5/48 .910292, L3/51 1.302643 mm). Zero collision does not certify pressing.
3. Found/reproduced vacuous contact gate: unresolved interior assignment with empty contact list used to pass. New diagnostic sampler marks interior ownership unresolved. Renderer carries status. Contact gate rejects non-saved-knot status explicitly. Actual midpoint Blender exits1 with ONLY contact_assignment_unresolved and zero collision. Before-fix 2 failures / 4 tests recorded; fixed tests pass under -O.
4. Independent lifted control translates hands+elbows +.3m: evaluated entire mesh AABB remains >=226.927543mm above all moving key boxes throughout 17 samples, zero area, but endpoint contact limits reject hover. Original frame1152 positive collision control still rejects479.425099mm².

## Code (in sibling `/home/frosty40/h3b_pkg`, use shell for outside workspace)

NEW `h3_tools/piano_subframe.py`, `tests/test_piano_subframe.py`, `tests/test_piano_subframe_gate.py`.
MODIFIED `blockout/piano_surface.py`: carries categorical contact status, records world mesh AABB/key maxZ/separation.
MODIFIED `h3_tools/piano_surface_check.py`: checks renderer preserved categorical status, contact limits reject unresolved/unknown statuses.
Sampler: explicit root canonicalization; PCHIP joints/translation + SLERP root; linear elbows; body left-held; rebuild FK; no joint-channel changes. Context [1056,1240) exactly matches prior motion-path crop, not only two knots. All 88 normalized depth channels expanded with absent saved depth=rest; rejects invalid values, no clamping. Interior press={} and unresolved status. API rejects contact request for interior/lifted path. Times retain original start=39.9, t=query-start.
`source_snapshot/`, pre-change source snapshots and source_manifest preserve actual source versions.

## Limitations / preservation

Legacy no-status empty-contact rows STILL default saved-knot for compatibility; does NOT solve universal event/phase provenance. Independent expected phase/ownership coverage is next. Saved-key interpolants aren't re-simulated action dynamics. Geometry only, not H3/Comfy pixels/audio. No continuous collision proof.
864 historical artifact hashes unchanged. Earlier 879 mixed source/artifact ledger:878 unchanged; only intentionally edited QA source blockout/piano_surface.py differs. Old exact source preserved as piano_surface_before.py; old gate saved piano_surface_check_before.py. Do not claim all879 unchanged.
Initial thumb fixture/NumPy JSON/exit-file suffix development failures fixed and retained separate from final evidence.
Canonical validates saved hash-bound live Blender receipts + live take regeneration, does not overwrite/relaunch all Blender. run_blender.sh/run_delta.sh/run_final_surfaces.sh/run_lift_full.sh retain actual creation commands; use fresh output names for future runs.

## Next worthwhile direction

Dense event/action-consistent key trajectory AND independently derived categorical contact phase schedule. Audit all phases, no empty-contact-list success. Solve continuous noncollision+assigned-key contact, replay action/audio, then measure corresponding H3/Comfy outputs. Do not revisit this narrow sampled clear-to-clear lead as established hidden collision; it was negative.

Settlement manifest iteration13 will be atomically created under `.angelX/settlement-exhibits/research-671292e2416696ee8cfe959cdcc8ad4f-13.json` after canonical exit0. Host sync/deposit not performed by assistant.
