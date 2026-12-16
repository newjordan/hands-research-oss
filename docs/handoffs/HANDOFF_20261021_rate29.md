# Handoff — iteration 29: optimized-Python sampler rate contract

## Mandatory status

Perfect timing/execution of H3/Comfy outputs **NOT_ESTABLISHED**. No real performance, hand-trajectory solution, or H3/Comfy render was accepted. No global acceptance command is bound. This iteration installed a narrow direct production sampler guard and completed a LOCAL DIAGNOSTIC checkpoint.

## Direct target edit

`/home/frosty40/h3b_pkg/blockout/sampler.py`, in `Piano.sample()`: replace the removable `assert sr == SR` with an explicit `if sr != SR: raise ValueError(...)` before caching. Message identifies file, actual rate and required 48000 Hz. No resampling was introduced. Ordinary-mode exception type intentionally changes from AssertionError to ValueError. All other source bytes match the iteration28 production archive.

- Before sampler SHA256: `363ebfbf74b719fabf916bafd795fec5b0521ac21fc92ca29a2627d17de42744`.
- After sampler SHA256: `268a56ed888396b254ce9440a7f5076460ac2c31b95b79adbea859b0d1813fe0`.
- Unchanged action SHA256: `c100649742b4c7852f7f85f8323fdad5ce96a91d05af7764500f5a0cf2499399`.

Keep iteration28's default-root patch. Do not promote earlier damper-block reorder or airborne diagnostic clones as general solvers.

## New verified result

Original sample-rate assertion vanishes under -O/-OO. `note()` still assumes source rate48000, so unsupported samples play at the wrong clock/pitch. Actual fixed stereo WAV/SFZ fixtures have native100ms impulses and300ms total length. At root pitch/velocity127/held500ms:

- 44.1kHz input: old actual impulse91.875ms, error -8.125ms.
- 24kHz:50ms, error -50ms.
- 96kHz:200ms, error +100ms.
- Also tested8k,22.05k,32k. All six actual old render paths accept/misclock under -O. Patched sample/note/render fail closed with ValueError, rejected samples not cached.

Fresh subprocess probes: ordinary before AssertionError/after ValueError; -O and -OO before accepted/after ValueError. New test file `/home/frosty40/h3b_pkg/tests/test_sampler_rate_contract.py` has7tests. Initial -O red run:7tests,10failure records including6rate subtests. Green after:7passed. Ordinary sampler tests:12passed.

All641 installed Salamander FLACs scanned/hashed are48000Hz stereo. Thus this bug is NOT evidenced in the current bank; it is an unsupported-input contract failure. All11176key/velocity selections unchanged. Actual native dry/wet controls before/after have bit-identical decoded PCM; dry additionally matches independent native-FLAC reconstruction. Current production also freshly reproduces iteration28's corrected C4 and A3 WAV PCM exactly.

## Actual checkpoint

```
bash results/skeleton_piano/review_20261021_rate29/canonical_check.sh
```

ACTUAL EXIT0. Uses `PYTHONPATH=/home/frosty40/h3b_pkg` and `mv_tools/.venv/bin/python -O`. All224unit/regression tests pass,11919experiment checks,373verifier checks. Freshly recomputed18render attempts=12completed+6rejected;11176region cases;641bank files. Rehashed275prior receipt entries21/22/23/24/26/27/28unchanged. `checkpoint.json` records local diagnostic status only.

Directory: `results/skeleton_piano/review_20261021_rate29/`. Sources:experiment.py,verify_checkpoint.py,canonical_check.sh,source_snapshot/. Results:measured.json(full146KB),summary_compact.json(bounded),before/reference/native/preserved28WAVs,fixtures/,red/green/normal/regression/canonical logs,canonical.exit/checkpoint.json/canonical_receipt.json.

Report:`reports/research-671292e2416696ee8cfe959cdcc8ad4f-29.md`.

## Workflow caveats / retained failures

- `.venv_blockout` lacks cv2: full discovery214entries had2import errors. Existing `mv_tools/.venv` has required dependencies and passes224. Do not install/skip/rewrite tests to hide this; canonical uses complete environment.
- Wet output is float64; FLOAT WAV encodesfloat32. Readback equality must compare encodedfloat32.
- libsndfile FLOAT WAV includes wall-clock timestamp in PEAK chunk. Whole-file hashes can differ despite PCM identity. Do not compare fresh WAV whole hashes across time or rewrite earlier artifacts. Bind actual files separately and compare decodedPCM. Failed old/prior C4 comparison differed only timestamp bytes61–62.
- Earlier receipts have differing exit keys:transition21observed_exit_code;22–27exit_code;28canonical_exit. First new canonical failed on a schema assumption; corrected new verifier only. Earlier receipts/sources untouched.
- Parallel review timed out; narrower direct review supported the narrow fix with exception-type and scope caveats. This is advice, not execution acceptance.
- Historical verifiers that demand their previous live sampler hash are historical snapshot gates, not current-version gates. New checkpoint proves exact successor delta and replays prior audio instead of mutating old bindings.

## Necessary next work

Return to continuous event localization: same time/state representation for key/jack disarm/catch, hammer impact, damper-up/down, release/reset, explicit ties. Iteration27 block reorder is insufficient and creates an opposite-side regression. Preserve iteration26 legal/illegal catch and iteration24 load/impulse semantics; test full history and both mass modes.

Then fixed real-contact replay against score onsets/releases/hammer velocity/ownership, followed by actual H3/Comfy audio/video render and independently bound acceptance. No perfect execution claim is justified yet.

Named local manifest29 publishes only explicit report/summary/handoff as worker `reported`. Host deposit/admission remains separate after saved receipt sync; not claimed. Keep published sources and earlier evidence immutable; use new versioned paths for future changes.
