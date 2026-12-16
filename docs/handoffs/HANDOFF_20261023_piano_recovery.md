# Piano recovery — 23 Oct 2026

## Outcome
Runtime recovered; two fresh 124-frame controlled-H3 inferences completed. Neither satisfies skeletal appearance AND accurate piano execution. No full-suite launch, no acceptance claim. Review: https://toymaker.tail2d8af4.ts.net/band/#recovery-23 . New section preserves historical sections.

## Reproduced blockers
- suite4_chain.sh process is waiting for suite4.go, not rendering. Left untouched.
- Native ov_rach_s2_ov action_preflight rejects 112/156 frames; s4x_s00 rejects 155/249: show edit keys differ from TAKE_SOUND-adjacent physics.
- h3audio-comfy was stopped (exit137, OOMKilled=false); restarted existing container, localhost18191. No new backend image/environment.
- Stale h3-skeleton lease named an old ov_rach_s2_bgc job, with no active owner process. Recovery used existing same-owner lease mechanism.

## Files changed this session
/home/frosty40/h3b_pkg is extensively dirty from earlier work. Preserve it.
- NEW h3_tools/piano_recovery.py: isolated source hashes, opt-in key-depth reconciliation, fresh run/cache names; prepare/inputs/render/final plus geometry-render/geometry-final.
- h3_tools/skeleton_piano.py: ONE new line change in job(): video_strength now RUNS[run].get('video_strength',0.88), preserving all legacy defaults. Earlier large diff belongs to prior work.
- NEW tests/test_piano_recovery_strength.py: test failed before fix (0.88 !=0.25), passed after fix.
- Review site manifest/index/new media updated; backup manifest in recovery directory.
No git commit or push; no other preexisting dirty work reverted.

## Fresh experiment
NAME=recovery_20261023_contact, source1137..1167, 31 original frames, density4, 124 generated frames. First fixed bundle action preflight PASS with 0/32 mismatches including next endpoint. Reconciliation changes KEY DEPTHS ONLY, not fingers, not WAV provenance. Source WAV hashed, no written-score replacement. Fresh standard-hand Blender plate/control, no skeletal look geometry fed to H3.

Baseline: hand-free plate, posekeys, strength0.88, seed7,20 steps,1280x704. Success1180s. Motion correlation to plate0.02; median source-edge distance5.48px; source edges within3px0.37. Visual review: malformed fan-like skeletal hands, unclear fingertip ownership/contact. FAILED.

Geometry variant: same source/audio/seed, stock-hand plate, normal-edge control, strength0.25. Success1170s. Motion correlation0.91; median source-edge distance0.96px; source edges within3px0.67. Visual review: compact solid gray human hands; skeleton appearance NOT achieved. FAILED appearance, not a perfect performance.

Each delivery: H2641280x704,31frames24fps,1.291667s,AAC. Final mux uses original TAKE_SOUND at normal speed. A/B and triptychs published. Comparison is multiple settings changed, not causal isolation of strength alone. Edge/motion proxies do NOT certify contact, notes, sync, or grace.

Paths:
~/h3/results/skeleton_piano/recovery_20261023_contact/
~/h3/results/skeleton_piano/recovery_20261023_contact_geometry/
First dir contains sources.json, result.json, logs, source/dense edits, comparison.mp4, reference.png, site backup.
Site media: ~/h3/results/band_site/web/media/recovery23/

## Verification
12 existing action-source tests passed. New strength regression red then green. Both actual renders completed successfully and both delivery files ffprobed. Live comparison and result.json HTTP200. Vision reviewed 5 frames per generated clip, not every contact/event.

## Operational caveats
Geometry run requests90GB free +12GB floor; resident Comfy weights caused waiting at66GB. Queue was verified empty, backend restarted to release resident memory, then cold free114GB passed normal gate. Do not lower/bypass guard just to force a run. Runtime progress is buffered: lack of visible step count was NOT a deadlock. Sampler ~36s/step, ~20min end-to-end per124frames.
At handoff both jobs complete, backend queue verified empty, h3audio-comfy stopped to return memory, h3-skeleton lease released. Studio local web service left alone. Historical suite waiter unchanged.

## Remaining engineering
1. Physical source has known missed/extra blows; earlier 107-onset audit matched103 with4 missed and12 unmatched blows. Key reconciliation does not fix these trajectories.
2. Need skeletal appearance conditioned independently of geometry without repainting finger trajectories. Prior hand_looks docs report Ref2VA ignores Fun ControlNet; don't assume it solves the issue. Preserve stock-hand-input constraint; no unauthorized substitution of skeletal Blender geometry.
3. Conditioning pitch-preserving stretch remains event-alignment UNVERIFIED.
4. Need exact generated fingertip/key ownership, press/release/acoustic-event measurement and seams after a short shot meets both appearance/motion requirements. Full suite remains stopped.
