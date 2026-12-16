# Iteration 24 — load and recapture impulse consistency

Required status: perfect timing/execution and H3/Comfy output NOT_ESTABLISHED. No video/audio/Blender/H3/Comfy generated or promoted. Production /home/frosty40/h3b_pkg/blockout/action.py unchanged c100649742b4c7852f7f85f8323fdad5ce96a91d05af7764500f5a0cf2499399. No bound global acceptance command; do not declare completion.

## Concrete new finding

New source /home/frosty40/h3b_pkg/h3_tools/piano_coupled_stroke.py + tests/test_piano_coupled_stroke.py. First-downstroke diagnostic, NOT production replacement. Assumed onmass .2, keymass .05, R5 implies ideal point hammer .006kg. IF supported DW=.49 includes its gravity, reflected weight .2943 and free effective key load .1957. On support-zero crossing force .0976N, unloaded acceleration -1.962m/s² vs retained-DW -7.848. Effective load isn't key_mass*g; point hammer/gravity decomposition is a hypothesis, not instrument calibration.

Actual unmodified action.simulate under mass-enabled .2kg override and independent continuous compliant input a=-.001+s*t: production armed recapture keeps key v and next supported update snaps hammer hv=R*v. No equal/opposite capture impulse on key. Two-step generalized momentum residual EXACTLY m_h*R*(R*v_c-hv_c) after subtracting actual force/load/gravity impulses (verifier proves update identities and excludes stops/clamps/ideal actuator). At64kHz, s=.04/.05 residual .013186905/.011930817 Ns, energy residual .474312/.509143mJ. Second phase similar; does not vanish 1–64kHz. 20 actual calls incl4 chunk controls. No blows in tested low-speed .18s windows, no missed-note claim. Mass branch enabled explicitly; default KEY_MASS=None is NOT tested by this claim.

Coupled candidate uses DOP853 root events, smooth release, moving catch, momentum-conserving inelastic impact, independent work/loss states. Inelastic capture v+=(m_k*v+R*m_h*hv)/M. 24 strokes (6 speeds,2policies,2step caps),4 independent Radau checks. Load-consistent s=.04/.05 catches129.049366/128.312359ms with key slowing .06281->.01356/.09320->.02466m/s. Maxstep event residual3.357e-11s; independent max catch-clock2.267e-12s; sampled energy closure2.186e-16J. These are manufactured numerical closure, NOT physical uncertainty or output accuracy.

## Scope boundaries / remaining work

Stops first strike or key reversal. Constant-DW reaches reversal before some flight strikes; DO NOT call that missed notes. .06/.07 immediate unsupported recapture and .074 nonholding bed explicitly raise; valid physical regimes unsupported by candidate. No return/hysteresis/reset/repetition/damper/ownership/lateral/audio. Polyline feedback question not globally solved. Need calibrated mass/load/friction/impulse policy, then extend boundaries and replay fixed real contact input, then score/sample audio/video/output acceptance. Do not promote this source into production automatically.

## Evidence

Report reports/research-671292e2416696ee8cfe959cdcc8ad4f-24.md.
results/skeleton_piano/review_20261021_load24/: measured_final/evidence.json + sources.json canonical; measured_v1 preserved preliminary. summary_compact.json44807bytes is bounded deposit source; larger summary.json retained intermediate. run_probe.py + explore_production.py implement actual experiments. verify_checkpoint.py --recompute repeats20calls, binds sources and proves impulse/work/analytic/Radau controls.19 focused optimized-Python tests pass focused_final.log. canonical_check.sh validates test receipt and recomputes.166 previous receipt entries/164distinctpaths21–23 rehash unchanged. source_snapshot and evidence_bindings bind report/source/test receipts. Final canonical_check.log, checkpoint.json, canonical_receipt.json saved after actual exit. Pre-binding recomputation15,241checks; final count in log.

One direct review supports algebra with caveats; earlier spawned review timed out, not verdict. One failed verifier algebra control corrected: external impulse already includes supported acceleration, so no extra acceleration term belongs in reset identity. Failure log preserved. Final diagnostics green.

Named iteration24 manifest worker-reported only, host admission separate; no reward/completion claim. Earlier evidence unchanged.
