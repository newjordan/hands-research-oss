# 20 Oct 2026 — primary delivery clock fixed, piano execution still not passed

Repo /home/frosty40/h3b_pkg branch comfy-plugin, local commit e22a227. Full report
reports/research-671292e2416696ee8cfe959cdcc8ad4f-1.md. Do not confuse this with a working pianist.
User mandatory: perfect timing/execution ACTUAL H3/Comfy outputs. No bound acceptance command; not complete.

New source: overlap-aware join fixes repeated9-frame clip heads (red72 vs54 frames, then green),
final_shot sample-index original-audio trim avoids four-decimal seek +2sample error; movie_timescale48000
avoids16sample rounding off declared playback. Diagnostic exact clock helper pitch lowers4x, STANDALONE,
NOT wired to production/H3, caches/recipe unchanged. Default conditioning still atempo, length short80.104ms
in dense time vs exact4x, not a per-note lag measurement; no global timing offset justified.

Native path candidate (existing5 H3 UN clips mapped under temporary RUNS namespace, no new H3 generation):
results/skeleton_piano/ov_rach_s2_clock_exact_v2/ov_rach_s2_clock_exact_v2_final.mp4
146frames24fps1280x704, exact292000 declared audio samples, decoded292864 incl AAC padding, 7 windows zero lag.
Evidence results/skeleton_piano/review_20261020/native_final_clock_audit_v2.json. Strict clock PASS only.
New audit cli `python -m h3_tools.piano_clock_audit ov_rach_s2_un --video <candidate> --output <fresh.json>`.
Actual orig source clip frame selection correct global4*i. 9overlap phases 0,9,10,11,12 correct; don't restart local.
New sheet cli `python -m h3_tools.piano_event_sheet ov_rach_s2_un 31 --radius 2 --video <candidate> --output <fresh.jpg>`.

Actual reviewed execution sheet results/skeleton_piano/review_20261020/event_1112.jpg + JSON:
final29..33 = take1110..1114; plan final30 R60/66/69 -> final31 L54/51. H3 final30->31 resets hand geometry,
keyboard presentation AND background; no reliable finger ownership/contact tracking. Temporal FAIL,
contact/note UNKNOWN/not passed. Source plan labels explicitly not output detections. bg_corrected_c1 fresh
six-sample review also stiff/hooks/hover/untrackable fingers. No per-note sync or graceful motion pass.
See prior HANDOFF_20261020_skeleton_overlay.md for full original overlay recipe/history.

Verification: 12unittests PASS, compileall, Ruff F, diff whitespace. Logs timing_final_verification.log,
native_final_path_v2.log in review dir. LSP unset. Review subagent timed out, not approval; noticed coverage gap
fixed audit with audio tail duration checks + rejection tests. Legacy nonshot and composite muxers NOT
sample-clock-certified. Video_look only sampled stills, not normal-speed/aural signoff.

No new generator job, queue empty last22:56; suite4_chain.sh still waits; never create suite4_OKGO based on this.
Other README/docs/media edits preexisting left unchanged, no push. Next required: annotated output event dataset
at failed boundary, persistent fingers+rigid keys, contact/key identity gates with UNKNOWN for occluded skeletons;
then targeted continuity/contact repair. Do not launch full suite on edge/clock score.

Immutable reported local manifest .angelX/settlement-exhibits/research-671292e2416696ee8cfe959cdcc8ad4f-1.json
references report only. No host deposit invoked; admission/checkpoint operator handled separately.
