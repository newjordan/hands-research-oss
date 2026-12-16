# Endpoint-region timing compatibility (opt-in research)

## Question and scope

Can changing the index onset endpoint *slightly*, rather than merely changing its
approach or jerk, satisfy the extra no-half-depth-through-1ms-before-onset proxy?

`blockout/rig/interval_timing_compatibility.py::TimingCompatibilityIntervals`
answers a necessary-condition question over a **declared box of onset endpoints**.
It is not a trajectory generator, safety admission, physical onset model or
production gate. Nothing imports it into the existing controller or complete
entry-path verifier. Original score clocks, fingering, physics and tolerances are
not changed. The extra half-depth guard remains uncalibrated acoustically.

The current implementation supports non-thumb digits. Caller-supplied complete
native coordinate domains must lock all non-digit coordinates to the reference;
root translation and rig rotation are fixed. For a motion interpretation the root
must remain fixed throughout the query interval, not just at its endpoints.
Experiments lock the other coordinates throughout as well. Other-finger motion
cannot be inferred to be safe from this digit-only test.

## Necessary-condition logic

For an endpoint cell C and exact-real h = stored onset - stored earlier time:

1. Enclose the native mean distal pad by intersecting its natural FK bound and
   existing distal-section support hull. Disjoint enclosures raise an error.
2. Exclude C if a necessary onset contact margin has strictly negative upper
   bound, or white-key occlusion is definite.
3. Otherwise form an earlier joint tube, per digit coordinate j:
   `[C.lower[j] - V[j]*h, C.upper[j] + V[j]*h]` intersect original position limits.
   This encloses **all** earlier poses allowed by the unchanged speed bounds.
   Ignoring acceleration, collisions and interjoint coupling only enlarges it.
4. Subdivide that tube. Exclude C through this branch only if **every** tube leaf
   definitely owns the target key and lies strictly below its half-depth hinged
   surface. Ownership includes closed target footprint and open-x/closed-y black
   occluders; leaving ownership is not silently forbidden.
5. If this fails, subdivide the onset endpoint domain if budget allows.

All endpoint leaves must be excluded for `certified_infeasible`. Any unresolved
leaf, surviving earlier pose, exhausted budget or precision limit yields
`unresolved`, never feasible. This is one required earlier instant; violation
there suffices to refute a guard required throughout the preparation interval.

`max_cells` bounds endpoint work; `tube_max_cells` bounds each inner tube search.
Their counters are distinct. Default `tube_max_cells=1` checks only the tube root;
increasing endpoint depth cannot resolve dependency inside an unsplit tube.
Strictly interior exact cuts guarantee subdivision progress. Exact dyadic endpoint
and cut tuples (sign,mantissa,exponent,bitcount) are the coverage record. Display
float boxes are outward diagnostic enclosures, NOT additional excluded domains.

## Iteration 29 measured result

Saved smoothed source16 onset at 1.6776280000000001 s, index, pitch71. Earlier
stored time is 1.6766280000000002 s; exact difference of those binary64 values is
0.0009999999999998899 s. Original speeds12 rad/s, accelerations200 rad/s²,
minimum hold depth.8, contact tolerance.002m and actual hitpad[.024,.04]m retained.

With fixed wrist, the following entire onset region is excluded under the extra
guard, not merely the saved center point:

| native index coordinate | lower (rad) | upper (rad) |
|---|---:|---:|
| 7 | .37044247242071215 | .38044247242071216 |
| 8 | .3463230430478356 | .35632304304783563 |
| 9 | .7704262440046754 | .7804262440046754 |
| 10 | .5907344765006559 | .6007344765006559 |

This is the binary64 box constructed from center +/- .005rad, approximately
+/-.286 degrees per joint. One endpoint root excluded; its backward tube was
covered by **28,043 excluded leaves, 56,085 evaluated cells, zero unresolved**.
A smaller center+/-.001rad box independently needed12,292 excluded tube leaves
and24,583 evaluated cells, also zero unresolved. These are nested domains, not
independent coverage volumes to add. The larger box has approximately625 times
the smaller box's four-dimensional volume, but no such volume ratio is a quality
or performance score.

Bundles under `artifacts/realism/`:
- `piano_timing_region_20261015_iteration29_wide_nested_v1`
- `piano_timing_region_20261015_iteration29_local_nested_v1`
- audits: corresponding `wide_nested_audit_v2` and `local_nested_audit_v2`
- adversarial controls: `piano_timing_region_20261015_iteration29_controls_v1`

A full original index joint-limit-domain pilot at8191 endpoint-cell budget remained
**unresolved** (3384 contact-excluded leaves,720 unresolved). An unsplit-tube local
pilot exhausted32767 endpoint cells with zero exclusions. Neither pilot is a
universal impossibility proof; their source snapshots/results remain archived.

## Independent audit and controls

`lab/piano_timing_region_audit_v2.py` imports no interval classifier. It reconstructs
both covers and speed-tube containment with exact rational arithmetic, checks
archived/current source hashes and actual imported local dependency paths, and
replays leaf centers/16 corners through native FK, QA ownership/surface and the
actual gated emitter. Each replay run's count is recorded in its `AUDIT.json`;
counts from repeated audits are not unique poses and must not be added as new
coverage. Geometry replay is **sampled**, not an independent continuous geometry
proof. Continuous exclusion relies on the outward interval predicates.

V2 refuses optimized Python before checking inputs, explicitly validates dimensions,
uses float64 reference arrays and rejects nonfinite replay outputs. Original v1
sources/receipts are preserved; v2 adds hardening, not a changed motion or tolerance.

Controls retained the correct outcomes: one-cell budget unresolved; longer20ms
lead unresolved with a sampled earlier ownership escape (not a feasible motion);
wrong-key onset contact excluded; reversed times/domain, unlocked wrist, nonfinite
input and zero inner budget rejected. A sub-binary64-width split makes strict
progress; optimized audit invocation is rejected without creating an output bundle.

## Reproduction

From `rig_realism/`, use the existing scientific Python environment, not bare system
Python (which lacks scipy on this machine):

```bash
export HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1
export PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages
PY=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python
$PY -m lab.piano_timing_region_trial --radius .005 --cells 1 \
  --tube-cells 65535 --tube-depth 32 --out artifacts/realism/YOUR_FRESH_REGION
$PY -m lab.piano_timing_region_audit_v2 \
  --candidate artifacts/realism/YOUR_FRESH_REGION \
  --out artifacts/realism/YOUR_FRESH_AUDIT
$PY -m lab.piano_timing_region_controls --out artifacts/realism/YOUR_FRESH_CONTROLS
```

Fresh output names are required. Existing archived sources/results are not replaced.
The smallest relevant pre-existing regression also passed:
`python3 -m unittest tests.test_interval_contact_duty_coverage.HeldDutyCoverageTests.test_empty_held_segment_is_not_a_certificate -v`.
That one test covers empty-hold refusal, not the new theorem or full performance.

## Implication and next action

A small endpoint adjustment inside this box cannot repair the selected1ms proxy,
even with an entirely different speed-admissible route. Changing jerk alone also
cannot repair it. This is NOT a universal guard impossibility: larger endpoint
changes, wrist motion and calibrated action/acoustic-onset models remain open.
Any proposed replacement still needs the complete unmodified safety/continuation
verifier, original role boundaries, release checks and full phrase coverage.
Acoustic timing, uncertainty/full skin, exterior splice, interhand behavior,
perceptual grace and error-free playing remain unresolved.
