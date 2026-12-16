# Handoff — iteration26: default-production false strike after airborne let-off

## Mandatory scope

Operator requirement: perfect timing/execution in H3/Comfy outputs. **NOT_ESTABLISHED.** No audio/video/Blender/H3/Comfy output generated or promoted. No global acceptance command is bound; do not declare the long-horizon objective complete.

Production `/home/frosty40/h3b_pkg/blockout/action.py` unchanged, SHA256 `c100649742b4c7852f7f85f8323fdad5ce96a91d05af7764500f5a0cf2499399`. No production guard was installed. Existing diagnostic modules from earlier iterations unchanged.

## First recover the failed chain — done this iteration

Actual fresh commands, with `PYTHONPATH=/home/frosty40/h3b_pkg` and `mv_tools/.venv/bin/python`:

- `python -O results/skeleton_piano/review_20261021_launch23/verify_checkpoint.py --recompute`: 64,783 checks,24 actual action calls,144 prior bindings; diagnostic pass.
- `bash results/skeleton_piano/review_20261021_load24/canonical_check.sh`:15,264 checks,20 actual calls,166 prior bindings; diagnostic pass.

Logs saved in iteration26 directory as `recovered_launch23.log`, `recovered_load24.log`. Prior published files were not edited. Earlier advisory suspected a launch23 verifier failure, but current source-bound recomputation is green: do not blindly apply the recalled string-slicing patch.

Tool workflow caveats: `proc_run` invokes `sh`; use explicit `bash -c` when needing `pipefail`. First launch exited2 from unsupported shell option; explicit bash rerun exited0. Workspace read/list tools cannot access sibling `/home/frosty40/h3b_pkg`; use ordinary `shell` for that explicit local source. `find ... -iname '*repeat*'` is safe discovery; a missing glob under `ls` is not a physics failure.

## Material new result

**Actual default production (`KEY_MASS=None`) generates false strikes in fixed monotone input patterns because it fails to disarm an airborne jack at key let-off.** Earlier iteration22 found/guarded this risk inside its prescribed-key candidate, not this default-production counterexample or causal grid. This result is different from iteration23 first-launch/chatter and iteration24 mass-enabled missing-capture impulse.

Demand is fixed, continuous, independent of state: `a=-.001` until `.02s`, rise `.11m/s` to `.00649`, hold delay d, then rise `.2m/s` another `.004`, hold. One front pad pitch60,leverage1,source17; geometry mocked, no inverse force. Default key depth is independently known and monotone; sampled residual max3.47e-18m.

At first slowdown `tL=.0880909090909091`, hammer h=.03,hv=.55. Free apex .045417940876656474m is **1.582059mm below string**. For delays .035/.045/.055, key reaches .0089 let-off with hammer-jack gaps +706.52375/+860.07375/+32.62375µm. Concave positive gap endpoints exclude legal prior catch. Backcheck occurs later, is passive, no continuing-press reset. Therefore zero strikes under declared let-off mechanics. Separately coded `piano_keypath_events` agrees with independent analytic inequalities/clocks.

Production only disarms `on` state0; flying state1 remains armed beyond let-off, recatches above .0089, gets clamped to .0425, then next update jumps onto jack with new hv≈1 and strikes. Grid:1/4/16/64kHz,phases0/.37,four delays,two chunk controls/arm =34 original+34 diagnostic-clone calls. All three invalid cases strike once in every unmodified call (25 invalid catches total). Isolated source clone inserts only BEFORE `back`:

```python
armed[fl & armed & (RATIO * u >= BLOW - LETOFF)] = False
```

All false strikes disappear, without changing key input/path. Positive delay .065 catches at key8.609540782mm BEFORE let-off; both arms preserve its one legitimate strike (exact .170122341055834s,speed .975166652424087m/s), including identical source event records. Chunk controls unchanged.

This clone is **causal ablation only**, not promoted fix or fully event-localized integrator. Not physical calibration, real-take count, ownership proof, mass-enabled validation, general score/output acceptance or all-grid guarantee. Direct review supported narrow argument and emphasized passive check/no reset; not general correctness endorsement.

## Exact local evidence / successful checkpoint

Directory `results/skeleton_piano/review_20261021_repetition26/`:

- `probe_airborne.py`: actual production harness and traces, globals restored in finally.
- `experiment.py`: analytic reference, existing keypath crosscheck, exact-source clone, grid/chunk controls.
- `measured.json` full evidence; `summary_compact.json`35,496bytes bounded derivative.
- `test_airborne.py`, `verify_checkpoint.py`, `source_snapshot/`, `evidence_bindings.json` (20 current bindings).
- `canonical_check.sh`, `canonical_check.log`, `canonical_exit.txt` (=0), `checkpoint.json`, `canonical_receipt.json`.
- Preliminary `failed_prebinding_rebound.log` retained: coarse1kHz launch+hit happens same update, so trace hv is negative rebound. Verifier now proves same-step blow/rebound identity instead of demanding an unavailable pre-impact trace. Measured data unchanged.

Canonical command (already executed exit0):

```sh
bash results/skeleton_piano/review_20261021_repetition26/canonical_check.sh
```

Result: **8 focused +51 regression tests** under `-O` passed; **9,577 source-bound checks**; **34 unmodified +34 clone calls freshly recomputed**; **192 prior receipt entries** across21–24 rehashed unchanged. Production hash unchanged. This command is a DIAGNOSTIC checkpoint only.

Report: `reports/research-671292e2416696ee8cfe959cdcc8ad4f-26.md`.

Local named manifest26 publishes explicit report/summary/handoff sources with `reported` worker claims only. Host `/dungeon deposit research-671292e2416696ee8cfe959cdcc8ad4f-26` is separate and only after saved checkpoint receipt sync; no admission/reward/acceptance claim.

## Next necessary work

1. Do not promote a sampled guard alone. Make explicit continuous event ordering for airborne jack disarm/catch/impact/reset, including ties; determine catch eligibility before positional clamps. Preserve default source until independent regression is established.
2. Add two/three-press repetition with actual release/return, damper/ownership and both mass settings. Calibrate load/gravity/friction/impulse policy; iteration24 candidate still stops at first strike or reversal and has unsupported regimes.
3. Replay fixed real contacts with whole history and real finger ownership, not just frozen key paths or this manufactured pad. Resolve score/sample-clock onset AND release/speed, not counts alone.
4. Only then solve hand trajectory, render H3/Comfy, inspect actual audio/video timing and execution against independently bound acceptance. No production output acceptance exists yet.

Earlier iteration reports/receipts remain immutable; changing previously bound diagnostic source paths also breaks historical evidence. Prefer fresh versioned files/directories for further candidates.
