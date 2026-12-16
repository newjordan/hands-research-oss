# Piano review evidence gate

`lab/piano_review_gate.py` reconciles **saved results** and optionally verifies a one-minute review export. It is not a solver, a new geometric classifier, or a replacement for independent continuous replay.

## Command

From `rig_realism`:

```sh
PYTHONPATH=. ../mv_tools/.venv/bin/python lab/piano_review_gate.py \
  --out artifacts/realism/YOUR_NEW_REVIEW_NAME.json \
  --video artifacts/realism/piano_review_20261016_iteration45_v1/PIANO_REVIEW_60S.mp4
```

The output path must not already exist. This prevents a rerun from overwriting recorded evidence. Omit `--video` for saved-result reconciliation without media verification. The currently pinned inputs are the iteration-43-v2 centered cover, its summary and independent point audit, iteration-42 dense joint replay, iteration-30 inventory, and the older strict minute baseline. Updating these pins requires an explicit source change and fresh evidence; arbitrary unbound candidates are not accepted.

## Scope and invariants

- Direct source/result hashes must match for active local result bindings. Historical protocol drift is separately reported rather than treated as current code identity.
- Saved covering cells must tile `[0,1]` exactly using exact binary64 fractions, be certified, and contain finite nonnegative lower margins for both wrist predicates and all 12 mechanical-bed section predicates. Four span boundaries must correspond to saved input knots. This checks the recorded cover structure, **not the derivation of each interval bound**.
- Summary, partition audit and primary cover leaf counts must agree. The independent 60-point/840-margin replay is supporting evidence, not a second complete continuous proof.
- Duplicate historical inventory paths are permitted only with identical hashes; claim rows and unique-file counts are both reported.
- Onset-started note holds, all source holds overlapping the clip, and firm controller phases are different populations. The gate does not replace one population's denominator with another.
- Missing whole-performance gates are unresolved; a witnessed failure vetoes the conjunction. Thumb-only joint certificates cannot promote whole-hand kinematics. Export success cannot promote performance safety. No smoothness average can offset a failed hard constraint.
- Optional movie checks require exactly 1,440 decoded video frames, 24 fps, H.264 1280×720, one audio stream, 60-second video/audio/container duration, a clean full decode, and matching compressed audio packet content with the source timestamped baseline.
- Movie verification cannot establish visual approval, audible correctness from simulated contacts, physical sound generation, audio/kinematic causality, native hardware robustness, or new local-motion integration. Those claims remain false/pending.

## Canonical iteration-45 evidence

`artifacts/realism/piano_review_20261016_iteration45_v1/EVIDENCE_REVIEW_V2.json`

The source note has 30 ms approach followed by 98.684 ms held duty. The four certified spans end at 43 ms from approach start: **13 ms held covered**, **85.684 ms source held interval remaining**. Earlier `EVIDENCE_REVIEW.json` predates the final approach/held duration accounting; retain it as noncanonical, do not use its shortfall field.

Results are worker research claims: `status=reported`, media `export_verified_only`, latest whole-performance grade `unresolved`, `performance_accepted=false`. Only external, explicitly bound acceptance could change the complete-performance status.
