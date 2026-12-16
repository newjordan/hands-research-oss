# Iteration22 — prescribed-key event-resolution candidate

Read `reports/research-671292e2416696ee8cfe959cdcc8ad4f-22.md` and `results/skeleton_piano/review_20261021_event22/checkpoint.json`.

## Verified result

Canonical command:

`bash results/skeleton_piano/review_20261021_event22/canonical_check.sh`

Actual run completed exit0; log `canonical_check.log`. 15 focused tests under -O pass. Checkpoint creation 52,009 explicit checks; recomputation52,010 including checkpoint equality. 335 manufactured replays +24 local frozen take key-path replays; 27 source/evidence binding checks; prior iteration21 receipt115/115 hashes freshly recomputed unchanged. No fresh old geometry/full-history tests; earlier artifacts preserved.

## Source

NEW diagnostic `/home/frosty40/h3b_pkg/h3_tools/piano_keypath_events.py` SHA b5e95b765dccc35bcb22bd13d6b4a5bf90b0d06798042be59d1eae73b1350f20 . Tests `/home/frosty40/h3b_pkg/tests/test_piano_keypath_events.py` SHA62f7076c34a19b9ce3849d0d9ebe255d1fe0b41f78fbc2ca94a255f32412ad8f . Production `action.py` UNCHANGED c100649742b4c7852f7f85f8323fdad5ce96a91d05af7764500f5a0cf2499399.

Prescribed continuous piecewise-linear one-key depth -> exact event-clock hybrid model; NOT contact integration or score oracle. Events: on-jack, slowdown throw, let-off, ballistic impact/restitution, moving jack/check catch, reset only after catch, damper hysteresis. Separate flight anchor. Numerical grazing band32ulp plus knot-subtraction speed-error budget => explicit ambiguous, not strike; NOT formal interval certification. Equivalent straight slopes compare propagated subtraction error so subdivision does not manufacture throws.

Important newly found guard: if early-thrown hammer is airborne while armed jack crosses key let-off, disarm jack without touching hammer flight. Missing guard caused Random531 path to catch armed at .046396m, then follow through string and fail. Reproducer `failed_catch_seed31.json`; regression in focused tests. Exact interception/let-off tie disarms first. Damper/strike tie damper first. No airborne reset.

## Concrete measurements

Final evidence ONLY `manufactured_final/` and `take_final_v3/`. Older exploratory dirs retained but excluded final canonical bindings. Source snapshots under source_snapshot/. 100 mixed paths unsplit/sevenfold split same ordered kinds; max time diff2.22e-15s; speed6.626e-13m/s. Subcritical .22m/s no false strike at1/2/4/8/16k knot rates. Critical plus neighboring floats => ambiguous. Resolved ramp independent timing residual2.668e-12s.

Frozen real input: iteration21 traces, target pitches48/51 exact zero initial state. Shift legacy labels to physical endpoints t+dt and declare linear u between; DO NOT call this coupled replay. Two rates/two arms/two pitches each parts1/2/7. 1k vs16k conditional onsets differ .222–5.511us vs legacy1.188–1.563ms. Corrections still delay48 by14.9827–14.9838ms,51 by13.5628–13.5721ms;16k speed reductions20.37%/24.54%. Corrected pair gap.711004ms1k/.715654ms16k. Same-path strike partition max3.553e-13s; all-event max1.592e-12s. Speeds STILL rate-dependent .22–.79% (up to .02544m/s). This experiment only8local paths, no whole-take345strike comparison, no actual target return/release window. Take source ids placeholders0, no finger ownership proof.

## Status and next

PERFORMANCE and OUTPUT NOT_ESTABLISHED. No rendering/audio/Blender/H3/Comfy generated or promoted. Candidate diagnostic only. No acceptance command bound. Next implement separate coupled contact+hybrid reference with physical clock, phase/full-history controls and preserve production default. Then action-aware collision-safe correction and independent score/audio clock acceptance. Tiny conditional onset error is not physical millisecond guarantee, execution equivalence or musical accuracy.

All prior reports/evidence unchanged. Canonical receipt binds current report, checkpoint, logs, scripts, evidence, source+tests and snapshot. Named local settlement manifest for22 is only local reported evidence, not host admission or reward. Review consultation confirmed event-order risk; broad spawn timed out and is not a review verdict. Do not edit published report/evidence/source without fresh filenames/version; later changes invalidate current bindings.
