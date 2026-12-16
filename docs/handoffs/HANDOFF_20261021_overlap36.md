# Iteration 36 handoff — overlap-context integrity + live review-site update

## State / acceptance

Perfect generated H3/Comfy piano timing, execution and grace are **NOT_ESTABLISHED**. No new diffusion inference, no accepted performance, no stop request. Do not mark the long-horizon objective complete. The operator additionally asked: **“update the website i need to review work.”** That request was fulfilled on the existing tailnet site, not the unrelated `chefs-son-site` project or the README's nonworking GitHub Pages URL.

**Review:** https://toymaker.tail2d8af4.ts.net/band/#review-36

`tailscale serve status` maps `/band/` to `/home/frosty40/h3/results/band_site/web`. Final checkpoint fetched the live HTTPS page (200), required exact local/served HTML equality, and fetched/hashed the new summary and comparison image. No server restart or new daemon was needed. The site build tool is `mv_tools/band_site.py`; rerun it after editing the site's `manifest.json`.

## New finding / production change

Target sibling package `/home/frosty40/h3b_pkg` has many pre-existing dirty/untracked files. This iteration changed **only `overlap_plate()`** in `h3_tools/skeleton_piano.py`; preserved iteration35's exact `last_frame()` fix and all other production functions. Saved prechange source, final source and patch in evidence directory below. Tests changed/new: `tests/test_skeleton_piano_overlap.py`, `tests/test_piano_overlap_context.py`.

Old overlap path blindly selected `sorted(glob)[-O:]`. A missing middle-tail PNG silently shifted older poses into the held prefix; an eight-PNG tail silently left the ninth frame fresh although job lock/delivery used nine. Fixed helper requires positive valid overlap/clip, full numeric consecutive previous PNG batch, expected 24-fps input/decode count, readable selected PNGs; encodes to same-directory temp, reaps encoder even after broken-pipe/close error, validates result clock/count, atomically replaces destination. Existing complete destination survives errors. Return remains first held PNG for `run_all()`.

## Actual-input measurement

`measure_actual.py` uses three real H3 clip0 batches (`ov_rach_s2_ov`, `_bg`, `_bgc`), each 124 PNGs, actual clip1 hand-free plate and actual pose-derived fresh box in two bg cases. Historical files referenced only, defects introduced in isolated symlink collections. No historical outputs were missing: **not proof historical renders suffered this hazard.**

- Three valid old/new complete MP4 compositions **byte-identical**, all 124 frames at rational 24fps, source prefix begins `frame_00116_.png`.
- Six isolated defect cases reject pre-encode and preserve prior destination. Missing middle-tail alters raw indices0–4 under old helper; eight-only tail alters0–8.
- 382 distinct actual-input/source bindings unchanged after measurement, including action/sampler/conditioning/delivery. CPU-only, no GPU workload touched.

## Verification

Evidence: `results/skeleton_piano/review_20261021_overlap36/`
Report: `reports/research-671292e2416696ee8cfe959cdcc8ad4f-36.md`

Final canonical verifier **exit0**, **1508 checks**, **10 fresh focused test methods passed** under `-OO`. Scope includes own31 evidence+6 live targets, prior35 evidence/targets (production source intentionally changed, matched against saved before),625 prior historical MP4/PNG bindings,382 current input bindings, compatibility and defect results, site asset hashes/local links,57 prior section media preserved, and HTTPS equality. **Not a fullsuite/performance claim.**

Reproduce from `/home/frosty40/h3`:

```sh
PYTHONPATH=/home/frosty40/h3b_pkg:/home/frosty40/h3b_pkg/tests \
  mv_tools/.venv/bin/python -OO \
  results/skeleton_piano/review_20261021_overlap36/verify_checkpoint.py
```

Final `negative_control_final.*`: same final eight-method new regression fixture with prior helper process-locally substituted: **exit1,16 failures+3 errors**. Controlled job sentinel prevents real launch/poll. Earlier negative attempt `negative_control.log` polled a mocked lease and was stopped as job1266; **NOT** a completed test verdict. First corrected attempt had 1 tolerance failure (actual BGR/H264 lossy max3 vs test atol2); test documented atol4 while exact pre-encode composition remains separately checked. Production fix was not relaxed for it. Job1265 measurement completed exit0. No pending worker jobs.

## Site changes

Live site now58 sections, all57 previous section media retained. First section has existing13.4s H3 opening with sound + inside view, actual old122/fixed123 MP4-fallback frame image from35, new overlap result table,2 silent existing-input context compositions, report/JSON/test/diff links. Explicitly says no new H3 render and not accepted. Old status notes collapsed as historical; prominent stale suite-rendering title corrected. `mv_tools/band_site.py` now builds HTML atomically and labels nav reviews/experiments. Per-iteration source_before has site manifest/index/builder snapshots; source_snapshot has final builder. `update_site.py` can rebuild36 review from saved evidence but would replace later site status, so use intentionally, not blindly. Two extra copied canonical files exist in `web/media/review36/` beyond the original11asset binding.

## Publication / next

Immutable16-entry local research manifest prepared at `.angelX/settlement-exhibits/research-671292e2416696ee8cfe959cdcc8ad4f-36.json`. Worker claims only `reported`; host handles named deposit after canonical checkpoint receipt ledger sync. Do not mutate earlier iteration evidence/reports/manifests. Do not claim deposit/admission happened.

Next necessary objective work: reconciled-source isolated Comfy inference, then independent generated fingertip/key ownership, contact, press/release, acoustic-event and continuity measurements. Source/frame integrity fixes cannot certify this. Shared GB10 inference workloads untouched. GPU lease/preflights remain mandatory; do not bypass historical source mismatch.
