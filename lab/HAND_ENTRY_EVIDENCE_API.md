# Complete evidence before smoothness ranking

This research-only gate strengthens `lab/piano_motion_gradecard.py` and therefore
its existing v2 wrapper. It emits no actuation and changes no motion, score,
fingering, limits, tolerances or production defaults.

## Entry evidence contract

`blockout/rig/entry_evidence.py:validate_entry_evidence` consumes a candidate and a
`native-proxy-entry-path/v1` result, plus context reconstructed from the original
protocol/native rig. This implementation supports **fixed-wrist, mean-value-contact
receipts with distinct source/digit/pitch roles**. An unsupported contract is
rejected, not approximated. The role set must equal the original selected duties
intersecting the closed candidate horizon. This is not a claim that the protocol
selected every note in the score.

The validator requires:

- finite, strictly increasing knot times and complete finite q/v/a arrays;
- bitwise identical root coordinates and zero root derivatives;
- original duty and permission schedules, including closed singleton boundaries;
- every polynomial segment, temporal cell and boundary;
- exactly one of every required contact/ownership, thumb-facing, upper surface,
  keybed, unintended-depression, native self-pair and kinematics subgrade;
- nonempty exact-rational partitions of normalized `[0,1]`, without gaps or overlaps;
- agreement of leaf grades, partition fractions, all nested aggregate grades and
  evaluated-cell counts;
- explicit false scope-promotion flags; numeric zero is not a boolean attestation.

Three outcomes are preserved: witnessed violation dominates unresolved, which
dominates certified. Missing/malformed evidence raises `ValueError`; callers must
not interpret an exception as a pass.

The gradecard separately binds candidate/result/protocol filenames, checks every
current and archived source digest, checks audit grade/leaf/source counts and a
positive replay count, and retains audit/result/candidate hashes. A stale binding
or mismatch aborts output. Run from the `rig_realism` root. The CLI output parent
must already exist; previous output paths must not be reused for historical work.

**This is structural consistency, not a new geometry proof or trusted attestation.**
It cannot establish that a predicate implementation is correct, that submitted
hashes came from an independent authority, that a replay actually ran, or that
native floating-point hardware, full skin, tracking error, acoustics, and grace
are certified. `geometry_reproved=false` and `performance_accepted=false` remain
explicit. The v2 gradecard still rejects the optional early-depth contract when
its independent witness receipt reports a violation.

## Reproduction of the bounded review

Use an existing environment with NumPy/SciPy/mpmath, not the blockout venv missing
mpmath. Measured commands for this iteration used `../mv_tools/.venv/bin/python`.

```sh
cd rig_realism
PYTHONPATH=. ../mv_tools/.venv/bin/python -m unittest \
  tests.test_entry_evidence tests.test_interval_contact_duty_coverage -v
# Recorded: 11 tests, OK. The existing duty suite contributes eight tests.

mkdir -p artifacts/realism/<fresh-evidence-output>
HAND_SCALE=.7284 PYTHONPATH=. ../mv_tools/.venv/bin/python \
  -m lab.piano_motion_gradecard \
  --candidate artifacts/realism/piano_moving_arrival_20261015_iteration28_smoothed_v1 \
  --audit artifacts/realism/piano_moving_arrival_20261015_iteration28_smoothed_audit_v1 \
  --out artifacts/realism/<fresh-evidence-output>/GRADECARD.json

HAND_SCALE=.7284 PYTHONPATH=. ../mv_tools/.venv/bin/python \
  -m lab.piano_evidence_review --out artifacts/realism/<fresh-review-output>
```

The final review inventories 86 explicit primary files. Its raw nested status counts
include parents, leaves and controls; **they must not be summed as unique grades**.
The first iteration30 inventory named a nonexistent release directory and is
retained honestly with one `missing_primary` row. The corrected source names
`piano_moving_release_20261015_iteration28_followup_v1/RESULT.json`.
`EVIDENCE_REVIEW_CORRECTED.json` contains the corrected 76-file initial inventory.
`EVIDENCE_REVIEW_FINAL.json` adds ten supporting scope/negative-result files and
contains 86 actual files, zero missing. The final expansion also corrects the
iteration29 controls filename to `SUMMARY.json`; its failed prepublication check
is recorded in the report. `BACKGROUND_LOGS.json` hashes eight retained job logs.
The review's 25 structural controls mutate in-memory copies of the real saved
smoothed receipt and reject all 25. This tests evidence structure, not geometric
soundness. Existing earlier source/result bundles remain untouched.
