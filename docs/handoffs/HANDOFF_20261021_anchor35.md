# Iteration35 handoff — exact saved-MP4 chain endpoint

## Direct result

Changed `/home/frosty40/h3b_pkg/h3_tools/skeleton_piano.py`, ONLY `last_frame()` relative to iteration34. New target regression file `tests/test_piano_chain_anchor.py` (5 methods). Prior terminal34 changes preserved.

Legacy MP4 fallback `-sseof -0.1 -frames:v 1` selected zero-based **122**, not final **123**, on five actual 124-frame H3 videos. Fixed helper checks the MP4's full 24-fps decoded clock/count then selects exact presentation frame n-1. Keeps complete PNG batches lossless, validates consecutive numeric counters/count, rejects partial PNG batches, atomic candidate-to-destination replacement. Missing/incomplete MP4 preserves old destination. Main chain/job path regression uses a stub runner and verifies image123.

Fresh focused suite `-OO`: **5 tests passed**, exit0. Paired final-fixture process-local old-helper negative control: **6 assertion failures**, exit1 (five methods, three length subtests). Initial red fixture had missing nested input dir, explicitly excluded as definitive baseline. No full suite.

Actual-source measurement `experiment.py`: five actual H3 MP4s sequentially decoded entirely into independent RGB reference, legacy/fixed selected images uniquely match122/123 respectively. All runs K=4; selected-pose difference 41.6667ms dense clock /10.4167ms restored clock is NOT measured acoustic error. All five ordinary PNG controls byte-identical. All625 historical bindings unchanged. **All five historical runs HAVE complete PNG directories**, so no evidence those runs used broken fallback; do not claim otherwise. No new inference, audio, action or classifier change/certificate.

## Paths

- report `reports/research-671292e2416696ee8cfe959cdcc8ad4f-35.md`
- evidence `results/skeleton_piano/review_20261021_anchor35/`
- `measured.json` ~157k: full decoded-frame hashes+625bindings, NOT deposition source (too large)
- `summary.json` bounded, explicit report data
- per-source sk_* dirs: actual legacy/fixed/normal PNGs+independently decoded references122/123
- prechange/live snapshots and minimal patch
- `checkpoint.json` and `verify_checkpoint.py`: own evidence/live target hashes; rehash29prior34 evidence +4target bindings (intentional helper replacement bound to saved prechange),625actualinput hashes,5x5image checks; runs focused5tests on live source. `canonical.log/exit` records actual result; inspect, don't assume exit0.

Reproduce source check:
```
cd /home/frosty40/h3
PYTHONPATH=/home/frosty40/h3b_pkg:/home/frosty40/h3b_pkg/tests mv_tools/.venv/bin/python -OO results/skeleton_piano/review_20261021_anchor35/verify_checkpoint.py
```
Do NOT rerun experiment in-place; it intentionally refuses existing per-source output dirs. Use a new isolated copy if measuring anew. Do not overwrite older reports.

No bound acceptance check. Perfect timing/execution NOT_ESTABLISHED. No Comfy prompt launched. Shared GB10 has active LLM workloads; no allocations/stops done. Source mismatch/action dynamics/stretcher onset/first-frame-guide correctness remain separate blockers. Next necessary step: explicitly reconciled-source isolated production run then independent frame/event/owner/contact/audio onset/release measurements. Operator notes performance theater honored by showing exact actual-source regression, never claiming stage prep or this fix establishes performance. No stop request; no LOOP_DONE.
