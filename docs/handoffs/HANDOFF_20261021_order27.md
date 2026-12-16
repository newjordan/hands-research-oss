# Handoff — iteration27: damper/impact order selects wrong duration branch

## Mandatory status

Perfect timing/execution of H3/Comfy outputs **NOT_ESTABLISHED**. No output render/audio/video/Blender/H3/Comfy was generated or promoted. No global acceptance command is bound. This is a completed LOCAL DIAGNOSTIC checkpoint, not completion of the standing goal.

Production `/home/frosty40/h3b_pkg/blockout/action.py` unchanged SHA256 `c100649742b4c7852f7f85f8323fdad5ce96a91d05af7764500f5a0cf2499399`. Do not promote the damper-first clone. Older evidence and diagnostic sources unchanged.

## New result, not iteration26 repeated

Iteration26 was illegal airborne re-catch -> false strike. Iteration27 has ONE legitimate strike in EVERY call, but damper/impact order changes `damped_at_blow` and `t_off` by ~95ms. Source hit code uses previous sample damper state; damper block updates afterward. An exact-source module with only that whole block moved BEFORE hammer changes15 paired duration branches including controls; all key/hammer history hashes/onset/speed/damper trajectory unchanged. Yet moving the block is not a general fix and creates opposite-side regression.

Fixed pad demand, one front pitch60/leverage1/source17 R1, no state/force feedback. Demand -.001 to.02604, ramp.25 to.00249 at.04 ->2mm key,hammer h=.01,v1.25. Hold throws. Second rise.2 crosses key damper-up4.5mm at analytic impact+offset; hold4.6mm key,contact removed at.18 with declared1ns transition,free return. Whole input shifted phase/hz. Every sampled pre-release key path matches algebraic demand balance (max residual0m).

Independent ballistic strike `.0741858776927353s`, speed`.9146365398342666m/s`,apex89.638124mm safely beyond47mm string. No pre-impact re-catch. Independent quadratic root and existing `piano_keypath_events` agree on pre-release strike/damper order. Free return down `.19914854215512676+phase/hz`;1ns contact-removal qualification, not physical calibration. Note-off reference uses current source policy: impact+30ms when damped,otherwise return. Tie policy up-first within1ps,not real piano uncertainty.

Key NON-TIE witnesses, signed measured t_off minus conditional continuous-model t_off:
- Production64k/.37,up1us BEFORE impact: damped true vs ref false, **-94.951198ms**. Clone correct branch, +.001927ms.
- Production64k/0,up1us AFTER impact: false vs ref true, **+94.970372ms**. Clone also wrong: shared finite-step timing error.
- Production128k/.37,-1us: **-94.963933ms**, refinement not sufficient in tested case.
- At1k/0,+200us original correct duration branch; clone wrongly extends by94.814122ms. Reorder creates regression.
- At1k/.37,-200us original-94.518542ms,clone fixes branch.

Separate paired block-order effect from shared finite-step numerical impact error; not every analytic mismatch is old-damper-state causation. Each arm32 distinct cases: original12 mismatches,clone7 INCLUDING8exact-tie controls. NON-TIE24 cases/arm:6mismatches EACH. Selected stress grid,not field error rates/promotion score. Source action.py writes played.json and feeds t_on/t_off directly to sampler notes,so output-path duration risk exists; no acoustic audibility measured.

## Evidence / actual green checkpoint

Directory `results/skeleton_piano/review_20261021_order27/`:
- `explore_order.py`: actual action fixed-input harness,restores globals in finally.
- `event_order.py`: bounded analytic scenario clock,not general integrator.
- `experiment.py`: exact-source block-move ablation,full grid,whole mechanical hashes.
- `test_event_order.py`,`verify_checkpoint.py`,`evidence_bindings.json`,`source_snapshot/`.
- `measured.json`, `summary_compact.json`40,223bytes, `measurement.log`.
- canonical log/exit/checkpoint/receipt,finalize.py publication/readback.

Executed command:
```
bash results/skeleton_piano/review_20261021_order27/canonical_check.sh
```
ACTUAL EXIT0:8focused tests-O;14,738source-bound checks;36actual production+36clone calls freshly recomputed;218prior receipt entries21/22/23/24/26 rehashed unchanged. Each arm32distinct+4chunk controls. Main grid1/4/16/64k phases0/.37 offsets-200/0/+200us;64/128k +/-1us;chunk7/20ms invariance. Verifier requires local bindings and confirms source old/current damper reads,full mechanics,branch note-offs,independent roots,event-path order,positive-strike and chunk controls. Checkpoint is DIAGNOSTIC only.

Initial focused failure retained in focused_initial.log: keypath fixture launch slope was inconsistent (.028 zero-depth knot); corrected to.032 for2mm/8ms matching declared .25m/s. Measured production data not changed by fixture correction. Initial narrower grid retained initial_grid.json/.log. Tool `rg` unavailable;use grep. grep no-match exit1 after mv was discovery failure,moves succeeded. `proc_run` invokes sh;use explicit bash -c for pipefail. Workspace read tools confined h3;explicit shell for sibling h3b_pkg.

Report `reports/research-671292e2416696ee8cfe959cdcc8ad4f-27.md`. Immutable named manifest27 explicit report/summary/handoff is worker `reported` only; finalizer validates actual checkpoint/source hashes and publishes create-only. Host deposit/admission separate after receipt sync,not claimed. Keep published files immutable;new versioned filenames for changes.

## Next necessary action

1. Localize damper-up/down and impact against SAME continuous state/time representation; explicit event order/ties. Neither global timestamp shift nor sampled block reorder is sufficient. Candidate must preserve legal/illegal catch guards and impulse/load semantics from26/24.
2. Extend both mass settings,whole-history release/repetition,dampers,ownership. Analytic scenario clock here is not a production solver/hand classifier.
3. Replay fixed real contacts and compare score onsets,release/duration and hammer velocity—not count alone.
4. Render actual H3/Comfy audio/video and bind independent performance/output acceptance before claiming mandatory perfect execution.
