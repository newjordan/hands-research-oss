# Rest-start endpoint exclusion, not a playable handoff

Research-only API: `blockout.rig.interval_reach.ReachIntervals.rest_start_contact`.
This opt-in classifier can certify **infeasibility**, never permission to emit a note.
No production policy, source times, fingering, physical limits or tolerances change.

## Interface and assumptions

```python
from blockout.rig.interval_reach import ReachIntervals

ci = ReachIntervals(g.rig, g.rotation, g.keyboard)
r = ci.rest_start_contact(
    q0, start, end, finger=1, pitch=71,
    hitpad=g.piano.hitpad(71, 1, False),
    minimum_depth=g.spec.minimum_hold_depth,
    contact_tolerance=g.spec.contact_tolerance,
    limits=g.limits, max_cells=1023, max_depth=24,
)
```

The caller must justify **exactly zero initial velocity**, fixed root rotation,
fixed wrist, and every coordinate outside the selected digit locked to `q0`.
The implementation supports non-thumb digits 1–4 only. It validates a complete
finite starting pose and limit arrays, ordered finite times, positive rates,
contact parameters and finite integer subdivision budgets. It does not inspect
a path to establish those assumptions. No terminal velocity or acceleration is
required; ignoring those and environment/self gates enlarges the endpoint set.

For each selected coordinate and `h=end-start`, every admissible endpoint lies
within `q0 ± radius`, intersected with position bounds, where

```
radius = A*h*h/2                  if h <= V/A
         V*h - V*V/(2*A)         otherwise
```

This follows by integrating `|v(t)| <= min(A*t, V)`. A conservative fallback
handles uncertainty at the switching time. Supplied binary64 constants and
poses are treated as exact reals. The duration is their **exact-real time
difference**, outward enclosed, not a frozen rounded duration from a trajectory.
This program does not model a polynomial, so it does not use quintic refitting.

The natural normalized softmin interval pad can explode even for a small joint
box. `support_hull` instead bounds the native non-thumb pad by the coordinatewise
hull of its four elliptical support points. Native normalized softmin weights
are positive and sum to one; dropping their values retains enclosure. FK and
support arithmetic use the inherited outward interval context at 30 dps.

For each box, any strictly negative **upper bound** on a necessary native held
contact margin excludes the entire box. Complete black-key occlusion also
excludes it. Otherwise the widest selected-coordinate interval is bisected;
children overlap at an outward interval midpoint. There is no sample-witness
shortcut. Results:

- `certified_infeasible`: every endpoint box is excluded; this is **not** a pass.
- `unresolved`: any box remains at budget/depth exhaustion. No feasible path,
  onset or contact is thereby established.

Displayed initial and excluded-leaf boxes are rounded outward to binary64;
displayed margin uppers are also rounded upward. Unresolved leaves are not a
complete independently executable partition receipt. This API supplies a
program-computed certificate, not a standalone proof assistant artifact.

## Reproduction

From `rig_realism/`, using a **fresh** output directory:

```bash
HAND_SCALE=.7284 PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages \
 /home/frosty40/h3_band_TFCV/.venv_blockout/bin/python \
 -m lab.piano_handoff_trial --out artifacts/realism/handoff_REPRO_fresh

HAND_SCALE=.7284 PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages \
 /home/frosty40/h3_band_TFCV/.venv_blockout/bin/python \
 -m lab.piano_handoff_replay --candidate artifacts/realism/handoff_REPRO_fresh
```

The trial refuses `RIG_*`, `PIANO_OVR` and `HAND_MODEL` environment overrides.
It records scale, Python and numerical package versions, archives local imported
Python modules plus blockout Python/JSON model data, and hash-binds inputs and
measured results. The replay is created after this source manifest and records
its own source digest plus the manifest digest. It refuses overwriting its result.

Canonical measured output:
`artifacts/realism/piano_handoff_20261015_iteration26_v3/`.
The saved iteration-24 motion is unchanged. The saved index posture, from rest,
cannot meet source16 MIDI71 held contact after 21.316, 30, 40 or 50 ms under this
fixed-wrist/locked-other-coordinate scope. The 60-ms case is **unresolved**.
The lead sweep reanchors the same saved posture at each proposed start; it does
not extend the previously certified motion backward or certify an earlier path.

A separately optimized stationary two-finger target passes the existing entry
bundle at the exact source15/source16 boundary and for 1 ms afterward: 291/291
subchecks. That is a **static target**, not a transition certificate. A rushed
rest-to-rest quintic to it is rejected by the existing kinematic classifier.

Independent Decimal radius checking and native/emitter replay cover 5,697 pose
evaluations with zero diagnostic-contract failures. Sampling is not the proof
of all-box exclusion. The earlier key-threshold/onset obstruction remains; full
handoff, exact physical note onset, exterior splice, uncertainty, full skin,
interhand geometry, sound and perceptual grace are still unverified.
