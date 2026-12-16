# Continuous native-pad key-depth threshold diagnostic

Research-only API: `blockout/rig/interval_key_threshold.py`.
No production controller, motion, score, onset, fingering, threshold or tolerance
is changed. This is **not** a hammer, MIDI note-on, audio or performance gate.

## Interface

```python
from blockout.rig.interval_key_threshold import (
    KeyThresholdIntervals, threshold_event,
)

# g is the frozen fixed-root NativeMatrix; candidate contains times, roles,
# coordinates, velocities, accelerations (complete native knot jets).
r = threshold_event(g, candidate, source=15, finger=0, threshold=.5,
                    bracket=(1.5603739172628448, 1.5603759172628446),
                    max_depth=24, max_cells=8191)
```

A threshold must be explicitly supplied and strictly between zero and one.
No default musical threshold or timing tolerance is provided. Inputs require
finite ordered times, complete quintic jets, bit-identical wrist translation,
zero wrist jets, and a declared known source/digit. This is a **one-role
diagnostic**, not source-duty coverage or full-path admission; conjunct it with
the separate existing entry-path bundle if interpreting geometry safety.

`KeyThresholdIntervals.classify(B, finger, pitch, threshold, relation, ...)`
accepts native interval Bernstein controls and relations `below`, `above`,
`engaged`. All checks cover a **closed** time interval. Engagement is sufficient
all-points `contact.on_key`: actual exposed footprint, closed x/front edges,
open rear edge, adjacent-black occlusion with closed x and half-open y.
This deliberately differs from QA's expanded 10-micrometre footprint.
Uncertain engagement is unresolved, never an opposite-depth witness.

For a continuously engaged pad, positive lever
`L = (key.y0 + key.l - pad.y) / key.l`, and explicit `0 < theta < 1`,

```
F = key.top - pad.z - theta * .010 * L
```

has the sign of `contact.key_depth(..., travel=.010) - theta`.
The actual production `contact.key_depth` divides by `travel * L` with **no
lever floor**. The literal travel matches the frozen production value, not a
configurable travel contract. Frozen binary64 geometry/bases/controls/durations
are treated as exact reals; 30-dps interval operations enclose subsequent FK,
normalized soft-min pad evaluation, and signed-depth arithmetic. Natural and
mean-value pad bounds are intersected, using the previously installed method.
This does **not** prove every native binary64 rounding path.

## Status and coverage

- `certified`: sufficient strict sign AND engagement everywhere in each leaf.
- `witnessed_violation`: an engaged midpoint has rigorously opposite sign;
  it is not a claim that the whole leaf violates.
- `unresolved`: budget exhaustion, equality, or engagement/sign ambiguity.

A grade is never accepted on budget exhaustion. `max_cells` is per subgrade.

`threshold_event` restricts the **original** quintics (no refitting) to all
intersections with a proposed prefix, bracket and suffix. It certifies the
whole prefix strictly below, whole suffix strictly above, and whole bracket
engaged. Adjacent pieces share knot positions. Continuity therefore implies
at least one crossing strictly inside the bracket, and **all** crossings on
the requested horizon are inside it. It does not certify unique crossing,
monotonicity, physical strike, gating schedules, or full duty/phrase coverage.
Both ends of the bracket are inside the full requested horizon; the whole
prefix/bracket/suffix partition must be present and certify.

## Reproduce the measured experiment

From `rig_realism/`, using the existing virtual environment and a **fresh output
name** (tools refuse replacement):

```bash
HAND_SCALE=.7284 \
PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages \
/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python \
  -m lab.piano_key_threshold_trial \
  --out artifacts/realism/piano_key_threshold_20261015_iteration25_fresh
```

Canonical complete artifacts are in
`artifacts/realism/piano_key_threshold_20261015_iteration25_v2/`:
`EVENT_0.2.json`, `EVENT_0.5.json`, `EVENT_0.8.json`, `NO_EARLY_HALF.json`,
`MISPLACED.json`, `BUDGET.json`, `SUMMARY.json`, `SOURCES.json`, and `sources/`.
The native bisection only suggests brackets; complete interval classification
is required to certify them. `v1` is retained as an incomplete failed trial.

`lab.piano_key_threshold_replay` independently checks hashes/partitions and
replays native FK and the **actual** strict/posture-gated emitter with an
independently solved power polynomial. Its canonical destination is fixed to
v2 and it refuses to overwrite its output; run in an isolated workspace to
reproduce. This is sampled independent checking, **not** a mathematical
soundness proof. See `INDEPENDENT.json` and the iteration-25 report.

## Timing contract that must not be hidden

This experiment finds early **geometric threshold crossings**, not early
hammer events. Exact no-early-half-travel is incompatible with a continuously
engaged depth of at least .8 at onset: continuity forces earlier half travel.
Even the existing 1-nm height allowance leaves an onset lower depth of
.7999998875 for this pad/lever. The new no-early-half diagnostic correctly
rejects this candidate; the previously certified geometric entry remains
unchanged and is not promoted to musical correctness.

Do not solve the conflict by relaxing the onset/hold tolerance. Specify and
validate the physical or explicitly synthetic key-to-note action model, then
use its genuine onset observable and an explicit evidence-based timing policy.
Full skin, uncertainty robustness, interhand geometry, entire duties,
source15-to16 handoff, exterior splice, sound and perceptual grace remain open.
