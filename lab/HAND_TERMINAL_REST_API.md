# Reverse-time terminal-rest exclusion (research only)

`blockout.rig.interval_reach.ReachIntervals.terminal_rest_forbidden` is an opt-in
**infeasibility** classifier. It never permits actuation or certifies a handoff.
The existing rest-start API is retained. No production defaults are changed.

## Contract

Inputs: a complete finite `target` pose; finite ordered `time < end`; non-thumb
`finger` (1–4); a known `pitch`; finite, ordered position limits and positive
componentwise speed and acceleration limits. The caller must justify:

- fixed wrist translation and root rotation;
- **exactly zero selected-digit velocity at `end`**, with target pose at `end`;
- `pitch` is forbidden for the selected digit at `time`;
- in upper-key mode, the selected digit has **no key permission** at `time`;
- `possible_other_pitches` includes **every key any other digit may depress**
  at that time. The implementation allows each of those depths anywhere in [0,1].

Other digits may move; this is a digit-local necessary-condition argument, not
an all-hand gate. The method does not inspect a trajectory to establish these
assumptions. A static target alone does not establish arrival velocity.

For h = end − time, every possible selected coordinate at `time` lies in
`target ± radius`, intersected with its position bounds, where

```
radius = A*h*h/2                h <= V/A
         V*h - V*V/(2*A)        h >= V/A
```

This follows by time reversal and integration of `|v(end-s)| <= min(A*s,V)`.
Switch uncertainty enlarges the radius conservatively. Binary64 inputs/model
constants are frozen exact reals; interval arithmetic is outward at 30 dps.
This is not a proof of every native floating-point operation.

In upper-key mode, a box is excluded if its native **bone 2, u=1** upper-key
section margin has strictly negative upper bound. A single residual exceeding
`environment_tolerance` suffices; other sections are not certified safe. The
native soft environment must be enabled. The selected digit has no compression
give; other permitted keys are freely lowered in [0,1]. If this predicate cannot
exclude, forbidden QA half-depth depression is tried using the intersection of
the support-hull and natural native pad enclosures. Pad-only mode uses the latter
predicate alone. QA footprint/depth policy is not physical hammer onset.

The widest joint coordinate is bisected with outward-overlapping children.
A complete excluded covering returns `certified_infeasible`. Any unexcluded box
at cell/depth exhaustion returns `unresolved`. Neither is a performance pass.
Receipts contain outward initial/leaf boxes, tree routes and split brackets;
independent Decimal replay checks the exact envelope and covering topology.

## Example

```python
from blockout import piano
from blockout.rig.interval_reach import ReachIntervals
ci = ReachIntervals(g.rig, g.rotation, g.keyboard)
r = ci.terminal_rest_forbidden(
    target, time, end, 1, 71, g.limits,
    piano=piano,
    environment_tolerance=g.spec.environment_tolerance,
    possible_other_pitches=(69,),
    max_cells=4095, max_depth=24,
)
```

Other-key iterables are materialized once, including generators. Omitting a key
that another digit may press invalidates the caller's assumptions. Input errors
raise `ValueError`; disjoint purported pad enclosures raise `ArithmeticError`.

## Reproduction

From `rig_realism/`, with a **fresh** output directory:

```bash
HAND_SCALE=.7284 PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages \
 /home/frosty40/h3_band_TFCV/.venv_blockout/bin/python \
 -m lab.piano_terminal_rest_trial --out artifacts/realism/terminal_REPRO_fresh

HAND_SCALE=.7284 PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages \
 /home/frosty40/h3_band_TFCV/.venv_blockout/bin/python \
 -m lab.piano_terminal_rest_replay --candidate artifacts/realism/terminal_REPRO_fresh
```

Canonical results: `artifacts/realism/piano_terminal_rest_20261015_iteration27_v4/`.
The trial refuses rig/model overrides, records the environment, and archives
124 hash-bound source/result references. Replay checks current and archived bytes
and refuses to replace its own output. A tuple/generator-equivalence control,
budget control, hover counter-target, six invalid-input controls, native/emitter
replay, and an existing closed-duty regression are recorded. They do not replace
independent formal verification of interval soundness.

Measured exclusions: 30.001 ms before arrival (83 cells, 42 excluded leaves),
35 ms before arrival (425 cells, 213 leaves), no unresolved leaves. The saved
stationary target cannot be reached **at rest** without prior forbidden contact
under these assumptions, regardless of how early preparation begins. Moving
terminal jets, different endpoints or moving wrists are **not** excluded.
Full handoff, outside-horizon splice, physical action/onset, full skin,
uncertainty and perceived grace remain unverified.
