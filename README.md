# Hands Research (`hands-research-oss`)

Open-source research repository for **articulated piano hand kinematics, continuous interval-contact planning, realistic skin-pad deformation, and empirical hand-motion evaluation**.

This repository packages the complete hands research codebase, test suite, experimental notebooks, hand model definitions, literature reviews, chronological research handoffs, and curated visual previews under the **MITNC-1.0 License** (MIT + NO CLAUDE).

![Short-fingers-v1 model comparison](media/previews/short_fingers_v1_model_comparison.png)

## Repository Structure

| Path | Contents |
| --- | --- |
| [`blockout/`](blockout/) | Core piano & articulated hand rig engine (`blockout/rig/` — 80 modules covering IK, C2/shared-jet/native-joint paths, interval contact, skin footprint/pad actuation, thumb compensation, composure, and hand-order planning) plus `blockout/hand_model/` (`mpfb_hands.blend`, `skeleton.json`, `skin_bind.npz`). |
| [`lab/`](lab/) | 573 experimental, audit, and visualization scripts; 96 API specs, protocols, and measured result writeups (`lab/*.md`, `lab/NOTEBOOK.md`); literature reviews (`lab/lit/`); and diagnostic plots (`lab/plots/`). |
| [`tests/`](tests/) | 35 pytest modules validating hand constraints, hand order, skin parity, physical key plans, composure, contact stops, interval contact duty coverage, and native joint paths. |
| [`hands_loop/`](hands_loop/) | Iterative hands research ledger ([`LEDGER.md`](hands_loop/LEDGER.md)), [`HANDOFF.md`](hands_loop/HANDOFF.md), span/thumb/chord/tremor diagnostics (`span_20261109/`), `handmodel_20261110/` human-hand geometry & joint tools, pedal/hold evaluation (`holds_20261018/`), and left-hand/grace-note studies. |
| [`docs/`](docs/) | Organized [Research Index](docs/INDEX.md), 44 chronological research handoffs (`docs/handoffs/`, Oct 8 – Oct 23, 2026), and the archived [`rig_realism` README](docs/rig_realism_README.md). |
| [`examples/`](examples/) | Piano MIDI repertoire examples (Beethoven *Für Elise*, Burgmüller Op. 100 No. 2, Clementi Op. 36 No. 1, Czerny Op. 840 No. 3, and related test fixtures). |
| [`h3band/`](h3band/), [`h3_tools/`](h3_tools/), [`comfy_nodes/`](comfy_nodes/) | Supporting band/pipeline utilities and ComfyUI node bindings. |
| [`media/previews/`](media/previews/) | Curated lightweight comparison videos and model view diagrams (4.3 MB total). |

## Key Research Threads

1. **Anatomical Hand Proportions & Skin Parity (`short-fingers-v1` & `handmodel_20261110`)**
   - Corrected finger proportions (18% shorter index–little fingers, 12% shorter thumb phalanges while preserving palm/metacarpal widths) with sub-millimetre (< 0.001 mm) numerical-to-Blender subdivided skin parity.
   - Follow-on human-hand mesh flattening and joint calibration experiments in `hands_loop/handmodel_20261110/`.
2. **Continuous Interval-Contact & C2 Hand Planning (`blockout/rig/`)**
   - Formalized interval-contact kinematics, keybed/threshold/transversality geometry, finite skin footprints, tangent landing, endpoint braking, coordinated free-digit paths, and thumb envelopes.
   - API specifications and empirical result reports live alongside the code in `lab/HAND_*_API.md` and `lab/HAND_*_RESULTS_*.md`.
3. **Physical Key Holds, Pedal Recovery & Composure**
   - Separation of sounding MIDI durations from recovered-pedal physical key holds, strict fingering search preserving historical held contacts, and composure/hand-order evaluation across classical repertoire.
4. **Span, Thumb Clearance, Chords & Tremor Diagnostics (`hands_loop/span_20261109/`)**
   - Targeted diagnostic scripts for chord spans, thumb clearance/footing/direction, micro-tremor, and finger-shake measurement.

## Quickstart

### 1. Environment Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-blockout.txt
pip install -r requirements-interval-contact.txt
```

Optional extras for scoring and separation scripts:

```bash
pip install -r requirements-score.txt
pip install -r requirements-sep.txt
```

### 2. Run the Test Suite

```bash
pytest tests/
```

## Curated Visual Previews

Lightweight previews are included in [`media/previews/`](media/previews/):

- `short_fingers_v1_model_comparison.png` & `short_fingers_v1_model_change.json` — proportion update and skin parity verification
- `handmodel_flat_views.png` & `handmodel_libhand_views.png` — multi-view hand geometry inspection
- `composure_comparison.mp4`, `continuous_plan_comparison.mp4`, `formation_comparison.mp4`, `hand_order_comparison.mp4`, `hierarchy_holdout_20261015_comparison.mp4`, `orientation_comparison.mp4`, `physical_key_comparison.mp4`

## License & Notices

- Licensed under the [MITNC-1.0 License](LICENSE) (MIT + NO CLAUDE).
- See [NOTICE_FurElise.md](NOTICE_FurElise.md) for third-party musical score attribution.
- Heavy raw renders, video caches, and third-party reference PDFs/papers are intentionally excluded from this repository to keep it lightweight and clean for open-source distribution.
