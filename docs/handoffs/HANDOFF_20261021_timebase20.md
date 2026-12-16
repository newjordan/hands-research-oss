# Iteration 20 — numerical event-time sensitivity

Read `reports/research-671292e2416696ee8cfe959cdcc8ad4f-20.md`. Evidence root `results/skeleton_piano/review_20261021_timebase20/`.

Goal still strict H3/Comfy timing/execution. PERFORMANCE REJECTED; no output generated/promoted. No acceptance command bound. Do not confuse numerical stability with score/audio/output accuracy.

New work: 28 isolated action-model replays of same source and iteration-19 sampled-root surrogate. 1/2/4/8/16 kHz, shifted numerical phases at 1k/8k, whole-clock translation, earlier-reset and batch7ms controls. No action.py change; temporary SIM_HZ process values only. Added diagnostic helper/tests in sibling /home/frosty40/h3b_pkg/h3_tools/piano_timing_convergence.py and tests/test_piano_timing_convergence.py (bound in evidence_bindings).

Compared 12 events in [87.8,88.3), reset start87.4. Whole per-pitch multiplicity matching not global event-array zip; all main runs22 blows. Earlier-reset87.0 controls32 blows but same12 selected events.

Findings:
* 1->16k onset drift up to1.750ms in BOTH arms; release max0.4375ms original/0.875ms corrected; hammer relative max1.0211%. Same counts/launch attribution.
* Corrected pair pitch48/51 at phase-zero1k88.053/88.054; 1k shifted+0.5ms becomes simultaneous88.0535. At16k88.0544375/88.0551875:0.750ms stagger. Coarse single-phase simultaneity unreliable.
* Max sampled phase onset/release range0.750ms at1k,0.09375ms at8k. Adjacent8->16k shifts max0.125ms, not a rigorous error bound.
* Relabel all endpoints t+dt reduces max onset drift to0.8125ms but increases release drift to1.375ms. Uniform offset not fix.
* At16k intervention persists: pitch48 delay15ms, speed-20.3803%; pitch51 delay13.625ms, speed-24.5525%. Preceding pitch57/63/66 modeled releases later7.875/3.1875/3.750ms. Not just coarse-clock quantization.
* Clock translation+10.123456789s gives same on/off, speed relative diff1.52e-14. Earlier-reset16k on/off within1.43e-14s/speed1.29e-13relative; geometry20->7ms batches exact event equality. Only local controls, not full-take16k equivalence; phases shift reset too.

Verification:
`bash results/skeleton_piano/review_20261021_timebase20/canonical_check.sh`
initial26322 explicit checks; recheck26323 including stored checkpoint equality. 6focused tests +10 regression tests under -O. Canonical receipt binds14 files incl report; evidence_bindings62; source manifests15/16. Historical864/864 and944/944 unchanged; iteration18 receipt17/17 and19receipt13/13 unchanged. Checkpoint performance REJECTED/output NOT_ESTABLISHED. Background1246/1247 exited0, actual canonical checks run.

Sources snapshots in evidence root. All earlier reports/evidence untouched. First analysis calculation pre float-slack kept separately; helper has1picosecond subtraction slack to avoid binary float false >1ms at exactly1ms. Same main finding.

Next: design explicit event-time convention + localized transition/reference check for strike/let-off/reset/damper. Action code lines435-495 updates key and escaped hammer then moves new flight again in same sample; investigate rigorously rather than blindly install dt shift. Need continuous integration reference and history/phase controls, action-aware smooth/collision-safe trajectory, independent score/audio targets before render. Do not merely raise production SIM_HZ or optimize a selected coarse phase. Prior geometry/private-lift/model limitations remain.
