# Handoff 2026-10-20: action-source mismatch in H3/Comfy piano

Read this after `HANDOFF_20261020_piano_clock.md`. User requires perfect timing AND execution in actual h3/Comfy output. Loop not complete; no acceptance command bound. Full new report: `reports/research-671292e2416696ee8cfe959cdcc8ad4f-2.md`.

## New measured facts

- `SHOW_EDIT` in `/home/frosty40/h3b_pkg/h3_tools/skeleton_piano.py` selects C19 `render/edit_show.json`, whose all 8415 `frame.keys` exactly match baseline `cand/action/keys_phys.json` using the production depth>0.005 cutoff.
- `TAKE_SOUND` selects `cand/action_km02_audio/model.wav`, whose adjacent action differs on **4585/8415 source frames, 108/146 delivered orbit frames**. Baseline is documented massless, km02 mass0.2. `action_km02` vs `action_km02_audio` keys_phys AND played JSON are byte-identical.
- Same pitch53 F3/contact `L3/finger3-3:v1090` blow shifts absolute86.450→86.498, **48ms** (1.152 delivered frame intervals), dense4×192ms/4.608 frame intervals BEFORE stretcher. Also velocity79→56, hammer1.983→.561m/s. This is a wrong pitch event, not a valid written note. Not measured per-note WAV lag and not justification for global offset.
- Production `blockout.action.match` full-suite matching, cropped [84.9416666667,91.025): **107 score onsets,103 matched,4 missed,12 unmatched extras,5 extras without same-pitch score onset within400ms**; matched abs timing p50 19.795ms p90 32.563ms. Source synthesis records, not waveform transcription or visible H3 execution. Misses61@87.717762,56@88.923962,49@89.033997,52@89.037225. Full report + metrics JSON.
- New actual output sheet `event_soundtrack_f3_37.jpg` frames35..39 from unchanged native v2. Vision review: whole-hand broad placement persists, individual finger/key identities and press/release UNKNOWN; specific F3 cannot be distinguished. More curled/clustered digit chains35→36,38→39. No execution approval.

## Implemented code, current operational consequence

Repo `/home/frosty40/h3b_pkg`, baseline `e22a227`. Added `h3_tools/piano_action_source.py`, `tests/test_piano_action_source.py`; modified skeleton_piano. New `action_preflight` rejects source action mismatches, absent ranges, stale dense keys (every interpolant incl next endpoint), invalid key values. Wired shot_edit,passes,job,run_all,join,final_shot. Uses input owner's coordinates for reused assets. Adjacent physics from TAKE_SOUND, no-shot legacy skipped/un-certified. Original orbit now BLOCKS112/156 conditioning source frames, deliberately fail closed. Doesn't fingerprint rendered PNG/MP4 caches or cryptographically bind WAV to JSON. Don't delete guard or silently bypass to run old inputs.

Isolated correction (NOT default-wired, no H3 render):
- `results/skeleton_piano/edit_c19_show_km02_action_consistent.json`: all8415 keys replaced by selected mass action depths. Every non-key frame field and all top metadata identical. Does NOT change fingers, so does NOT fix missed/wrong playing.
- `results/skeleton_piano/edit_c19_show_km02_rach_s2_dense.json`:620frames,96fps,K4,source1081,n155. Last camera held after dense583 as production. All620 key frames checked,156 source endpoint coverage; isolated preflight PASS.
- Must use NEW run/COMFY names/caches if building inputs. Existing caches remain mixed-source. Pitch-preserving atempo is still not event-certified. No new generator jobs, suite4_OKGO NOT issued.

## Verification and reproduction

Python `/home/frosty40/h3/mv_tools/.venv/bin/python` (resolves Python3.13).
Final absent-range hardening added one more test:12 targeted source tests passed (`action_source_final_tests.log`). Then ALL24 piano tests passed together on final code,0.822s (`action_source_final_integration.log`); py_compile and git diff --check pass, final reproduction PASS again.

```
cd /home/frosty40/h3b_pkg
PY=/home/frosty40/h3/mv_tools/.venv/bin/python
$PY -m unittest discover -s tests -p test_piano_action_source.py -v
PYTHONPATH=. $PY /home/frosty40/h3/results/skeleton_piano/review_20261020/reproduce_action_source.py
```

Reproduction script saves JSON/hash evidence, asserts full comparisons, immutable non-key fields,620dense frames, native block+isolated pass, production matching,48ms event. PASS. Reports in `results/skeleton_piano/review_20261020/action_source*` and `shot2_soundtrack_action_score.json`. `action_source.patch` contains all3source files. Local commit attempt failed missing Git author identity; no config changed, then unstaged those files. Source working edits remain, no push. README/docs/media preexisting changes untouched.

Earlier tests/commands failures: missing rg on PATH; initial compare used>0 cutoff instead of correct>.005 then fixed; script initially lacked PYTHONPATH=. then fixed. Report records final truthful results, not those discarded claims.

## Next

1. Fix four missed and wrong/repeated action blows in short shot, including hold/release/velocity, not written-MIDI soundtrack substitution.
2. Bind visual action and synthesized soundtrack in one provenance bundle; isolated fresh cache build. Existing source edit key-only correction cannot improve physical fingers.
3. Event-level conditioning-stretcher measurement.
4. Targeted short H3 probe only, then observed fingertip/key tracking/contact and neighbouring seam. Unknown cannot pass. Do not release full suite or mark complete.
