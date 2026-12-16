# Signed terminal-velocity exclusion — research API

Implementation: `blockout/rig/interval_arrival.py`, `ArrivalIntervals.terminal_velocity_forbidden`.
This is an opt-in nominal-proxy **necessary-condition classifier**, not an actuator or performance admission.

## Query and meaning

For an exact frozen binary64 target at `end`, give a selected non-thumb digit's componentwise terminal velocity interval `velocity_lower <= v(end) <= velocity_upper`. Bounds are **digit-local**, in the same joint order as the rig, in rad/s. They must be finite, ordered, correctly shaped, and within the unchanged joint speed limits. Full target/limit arrays are required.

Assumptions: fixed wrist/root and rotation; original joint position/speed/acceleration bounds; absolutely continuous velocity with acceleration bounded almost everywhere; selected digit has **no permission for any key at the queried earlier time** in upper-key mode. Declare **all** possibly depressed other keys in `possible_other_pitches`; each is conservatively free in `[0,1]`. The caller must establish the permission/time assumptions. Other digits' trajectories are not certified or required to be fixed by this necessary condition.

The result `certified_infeasible` excludes the entire supplied terminal-velocity class under these assumptions. It does not certify a feasible path, musical onset, continuation, physical execution, or native floating-point roundoff. `unresolved` means just that, including budget exhaustion. No status is a performance pass.

## Signed reverse envelope

For each joint, let `h = end - time`, speed bound `V > 0`, acceleration bound `A > 0`:

```
F(v,h) = integral_0^h min(V, v + A*s) ds
       = v*h + A*h*h/2                         if h <= (V-v)/A
       = V*h - (V-v)**2/(2*A)                  otherwise
q(end) - F(velocity_upper,h) <= q(time)
q(time) <= q(end) + F(-velocity_lower,h)
```

`F` can be **negative**. These are shifted bounds, not nonnegative radii. Exact-real duration is built by subtracting singleton interval representations of the two binary64 clock values. All subsequent operations are outward interval operations. If the speed-switch comparison is uncertain, both formula enclosures are hulled.

Intersect with position limits. A provably empty intersection is returned explicitly as `exclusion_kind='rate_position_empty'`, with no geometry leaves, rather than constructing an invalid interval or claiming collision. Otherwise the existing native distal-section upper-key enclosure and forbidden QA half-depression enclosure are used. Subdivision overlaps at an outward midpoint. A leaf is excluded only by a strict violation enclosure; unresolved/depth/budget leaves cannot produce complete exclusion.

At an **exact** joint-limit endpoint of a differentiable two-sided continuation, that component's velocity is zero. Do not infer this from approximate equality: the frozen index target used here is **one binary64 step below** its upper bound (gap `5.551115123125783e-17` rad). This experiment makes no joint-limit-based zero-velocity inference and changes no target coordinates.

## Reproduce iteration 28

Working directory `rig_realism`, environment:

```
HAND_SCALE=.7284
PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages
```

Interpreter `/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python`.
Create fresh output directories; the drivers refuse overwrite.

```
python -m lab.piano_arrival_trial --out artifacts/realism/<fresh-arrival>
python -m lab.piano_arrival_refine --candidate artifacts/realism/<fresh-arrival> --out artifacts/realism/<fresh-refined>
python -m lab.piano_arrival_replay_v2 --candidate artifacts/realism/<fresh-arrival>
python -m lab.piano_arrival_replay_v2 --candidate artifacts/realism/<fresh-refined>
```

Canonical candidate bundles:

- `artifacts/realism/piano_arrival_20261015_iteration28_v2`
- `artifacts/realism/piano_arrival_20261015_iteration28_refined_v1`

The second query changes **only the subdivision budget** for the original unresolved `[-2.5,2.5]^4` velocity class, from 4,095 to 8,191 cells. The initial box, endpoint, time, limits, and geometry contract must match exactly. Output preserves the prior attempt and names it as the refinement source.

The replay does not import the arrival implementation. It checks archived/live source hashes, reconstructs the initial envelope with 90-digit Decimal arithmetic, checks the complete binary subdivision topology and enclosure coverage, diagnoses native geometry at leaf corners/centres and random initial-box poses, and calls the actual gated key-depth emitter. Decimal and dense replay are independent diagnostics, **not replacement all-real or hardware-roundoff proofs**. Each replay writes `INDEPENDENT.json` once and records its own source hash.

Controls: exactly zero terminal bounds reproduce the preceding terminal-rest box/tree; invalid velocity intervals are refused; a signed negative terminal velocity produces an explicitly empty position intersection; a one-cell low-speed budget, broad-speed query and high-hover query remain unresolved; a broad-speed native-safe distal-section counterpose prevents extrapolating the slow-class exclusion to every approach. None of these controls proves full-hand feasibility.

The first trial directory stopped on an overstrong exact-bound assertion before any certificate; that assertion was corrected without rounding or changing the target, and a fresh output name was used. The archived completed driver still has a descriptive comment saying “at its upper bound” for the empty-box control: the actual query and metadata use the unchanged one-ULP-below value; emptiness does not rely on equality. The original replay stopped on tuple fancy-indexing before any native result. Its failed source is preserved; `piano_arrival_replay_v2.py` performs the explicit tuple-to-array conversion. Report provenance distinguishes these failures from the completed runs.
