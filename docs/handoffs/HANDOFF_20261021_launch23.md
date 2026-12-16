# Iteration 23 — smooth contact versus polyline first detachment / chatter

## Required scope
The operator requires perfect timing/execution in H3/Comfy. This iteration does NOT establish that. No rendered video/audio/Blender/H3/Comfy output produced or promoted. Production `/home/frosty40/h3b_pkg/blockout/action.py` remains byte-identical, SHA256 `c100649742b4c7852f7f85f8323fdad5ce96a91d05af7764500f5a0cf2499399`. Existing `piano_keypath_events.py` unchanged. No bound global acceptance command; do not declare completion.

## New finding: event topology and state convergence differ
An exact force-driven first-launch model now lives at `/home/frosty40/h3b_pkg/h3_tools/piano_contact_launch.py`, tests `/home/frosty40/h3b_pkg/tests/test_piano_contact_launch.py`.
- One admitted front pad demand a(t)=-.001+s*t, independent of solver/state. K=1000, DW=.49, on-jack mass=.2, ratio=5, g=9.81. Top stop to breakaway, then exact harmonic moving-down branch. Stops at first smooth throw/let-off; no post-launch key law or mass policy.
- Smooth throw is zero normal support: R*u''+g=0, NOT first velocity decline.
- At s=.1 m/s, smooth first launch 63.305009 ms; polyline first-throw limit 59.328829 ms (velocity maximum), a persistent 3.976180 ms gap. At s=.075, gap 5.359362 ms.
- 144 polyline first-detachment replays 1–128kHz/two phases plus 12 exact-collinear controls prove this is a different represented curve, not same-polyline partition drift.
- IMPORTANT COUNTER-CONTROL: continuing the key path only until smooth launch shows premature throws are recaptured by rising jack. At .075 and 128kHz, 438 throws/437 catches; hammer h residual only 1.192 nm. At .1, 327/326 and 2.170 nm. 20 continued controls/two phases. Event history grows with rate while state approaches reference. One coarse phase ends on jack, not flight. Do NOT claim missed notes or wrong eventual strike counts.
- Conditional no-recapture ballistic sensitivity: .075 smooth apex47.304215mm versus first-launch-limit45.330536mm. Unimpeded thresholds .074691080 versus .076677483m/s. These are NOT actual note thresholds, because recapture occurs.
- 24 actual unmodified production action.simulate calls (geometry replaced by fixed continuous demand, no inverse force): first launch approaches smooth reference. .1 residual endpoint +1.694991ms at1k, +.069991ms16k, +.038741ms32k. .075 +1.345142,+.095142,+.032642ms. Thus don't wholesale substitute polyline first-detachment rule for production. Existing production timing defects not repaired.

## Evidence/reproduction
Directory `/home/frosty40/h3/results/skeleton_piano/review_20261021_launch23/`:
- `run_probe.py`: independent DOP853 event crosschecks, sampling/refinement, chatter continuation, actual production calls.
- `measured_chatter_v4/evidence.json` + `sources.json`: FINAL evidence. Earlier measured_v1/measured_final* are retained intermediate results, not canonical.
- `summary.json`: compact final evidence, <=64KiB.
- `verify_checkpoint.py --recompute`: exact force/support checks, analytic root alternatives, independent ODE roots, recapture continuity, counts/state residuals, chunk/phase controls, 144 prior bindings, reruns actual experiment.
- `source_snapshot/`, `evidence_bindings.json`: exact sources and report binding.
- `canonical_check.sh`: 17 new +15 keypath+6 ballistic tests under -O; previous iteration22 recomputation52,010 checks; new checkpoint64,783 checks. Final canonical_check.log exit0. Production unchanged; prior receipts144/144 rehash unchanged.
- `checkpoint.json`, `canonical_receipt.json` are written after final canonical command.

Report: `reports/research-671292e2416696ee8cfe959cdcc8ad4f-23.md`.
Manifest publication is exact named iteration23, reported only; host deposit/admission remains separate.

## Next necessary experiment
Implement smooth force/contact hybrid integration with unilateral support reaction/root-located detachment, continue post-launch key state and explicit mass/impulse policy, moving jack/check catches, reset/damper/repetition. Determine whether polyline mode chatter feeds back into effective mass/contact and produces finite coupled timing/momentum error. This iteration stops at smooth first launch, so cannot settle it. Then replay fixed real contact demands, preserve prior source paths/receipts, and bind score/sample audio/video/output acceptance. Do not mistake manufactured convergence for accepted H3 output.
