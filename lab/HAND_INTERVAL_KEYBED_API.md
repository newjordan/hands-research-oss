# Continuous mechanical-keybed subgrade API

`blockout/rig/interval_keybed.py` is an **opt-in research classifier**, not a
production motion synthesizer, complete collision detector or performance gate.
It subclasses the optional `ContactIntervals` implementation and uses the same
`mpmath==1.3.0` pinned in `requirements-interval-contact.txt`.

## Native predicate and units

For each digit it encloses `Chain.samples` at three bones × section parameters
`(.2,.5,.8,1.)`. Each sample includes its native off-centre ellipse's true lowest
z (not its centre, fingertip, or nominal radius). It reproduces the native
mechanical-bed suffix emitted by `piano._key_env`:

```
r = sqrt(KEYBED_STOP_W) * max(floor - low - KEYBED_COMPLIANCE, 0)
r <= environment_tolerance
```

Here `floor` is `surface_under_soft_v` with every white and black key depth set to
one. The five native heightfield probes have offsets `(0,0)`, `(±.64*w,0)`, and
`(0,±.64*w)` because the caller and `_DISC` each contribute a factor of .8.
These are **not continuous discs or complete skin coverage**. All white-key
neighbor mixing vanishes algebraically at equal depth. Black-key searchsorted
branches are enumerated and hulled, including every branch possible within an
interval; sigmoid clipping, rail and fallboard blends are retained. A branch
may be over-enclosed at its boundary, causing unresolved rather than acceptance.

The interval margin is

```
m = low + KEYBED_COMPLIANCE + environment_tolerance/sqrt(KEYBED_STOP_W) - floor
```

With the measured constants, `KEYBED_STOP_W=400`, `KEYBED_COMPLIANCE=.0003 m`,
and residual tolerance `.0005`, the allowed geometric overlap is **.000325 m**.
A positive margin means the existing tolerated residual is satisfied. **It does
not mean zero penetration or force feasibility**. No pad or pressing exemption
applies to this suffix, and the upper-surface `low>.02` shortcut does not apply.

## Contract

```python
classifier = KeybedIntervals(rig, root_rotation, keyboard_by_pitch, piano)
controls = classifier.bernstein(q0, v0, a0, q1, v1, a1, duration)
grade = classifier.classify(controls, finger, environment_tolerance,
                            max_depth=18, max_cells=8191)
```

Coordinates are wrist xyz followed by all native digit angles. Root rotation is
fixed during each curve; the measurement runner explicitly uses zero root Euler
coordinates. Joint, speed, contact and upper-key grades must be performed
separately. Inputs/rig are the **currently reconstructed model**, not a claim
that the patch's historical producer ran identical model code.

Each binary64 constant, model-construction output, endpoint and duration is
frozen and interpreted as an exact real. Subsequent arithmetic uses a local
outward-rounded interval context (default 30 decimal digits). It certifies that
mathematical proxy, **not every rounding path of native binary64 execution**.

The trajectory is quintic Hermite, enclosed with Bernstein control hulls and de
Casteljau subdivision. The return includes a contiguous partition of `[0,1]`:

* `certified`: every section margin's lower endpoint is nonnegative on the cell.
* `witnessed_violation`: an exact dyadic midpoint has a margin whose upper
  endpoint is negative; its fraction and failing section bounds are recorded.
* `unresolved`: depth or computation budget exhausted without either proof.

Overall status prioritizes a definite witness, then unresolved, then certified.
**Witness-containing cell widths do not measure failure duration.** Budget is
per `classify` call and counts processed subdivision cells, not every FK or
margin evaluation. A depth-zero/cell-one probe cannot pass unless its complete
box is already proved safe. Returned lower bounds are rounded down to float64
for display. Witness interval endpoint display uses ordinary float conversion;
the native interval decision was made before that conversion.

Inputs must include all coordinates and six finite interval controls per row,
a native digit 0–4, a finite nonnegative residual tolerance, and finite positive
native stop weight with soft environment enabled. Invalid shape/policy/budget
raises `ValueError`. Endpoints are included. A queue that exhausts its budget
retains all remaining partition cells as unresolved; no unprocessed domain is
dropped or considered passing.

## Replay / uncertainty scope

`lab/piano_interval_keybed_trial.py` independently reconstructs the same endpoint
conditions by a power-basis linear solve, evaluates native FK/sections and calls
both the direct heightfield and actual native environment emitter. This is
separate numerical evidence. Five tiny coordinate-box cross-checks per grade
are diagnostics, not a derived bound on native rounding error. A discrepancy
aborts the measurement, not a mathematical proof that the interval arithmetic is
unsound. Each patch's residual tolerance is recorded separately.

`lab/piano_interval_keybed_robustness.py` adds z uncertainty `[-.5 µm,0]` to every
Bernstein z control. This over-encloses a common fixed downward translation and
bounds the bed predicate along the entire curve. It does not certify uncertainty
in contacts, x/y, angles or derivatives; arbitrary time-varying uncertainty need
not satisfy motion derivative limits. Local float64 minimum searches are labeled
numerical, while exact interval point evaluations establish perturbation
witnesses independently.

Neither runner changes saved patches, roles, timing, physical limits or
production motion. Upper-key surfaces, self/interhand collisions, arms, complete
skin, forces, onset/audio and graceful/error-free playing remain outside scope.
