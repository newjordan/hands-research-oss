# Continuous mechanical-keybed grade and submicrometre robustness

Iteration 14, 2026-10-15. **Research result, not performance acceptance.**

## New findings

An opt-in interval classifier now grades the mechanical-keybed suffix of the
native collision residual continuously in time. This is a new, independent
constraint alongside the preceding held-fingertip-contact classifier. It is not
a complete collision certificate or a new playable motion.

1. **All 15 segment/digit combinations of the unchanged clearance patch are
   certified** for this bed predicate throughout their complete quintic motions.
   This includes all five digits, not only fingers assigned to held notes.
2. **The rejected minimum-jerk patch has a definite mechanical-bed collision** in
   segment 2, native digit 2 (zero-based). The interval midpoint witness at
   **1.716312 s** has margin approximately **−1.287243 mm**. Independent native
   evaluation reproduced it. This isolates a mechanical-stop violation from
   upper-key permissions or fingertip contact loss.
3. **All 15 clearance-patch combinations remain certified with wrist-z uncertainty
   `[-0.5 µm, 0]` throughout the motion.** This is a continuous interval result,
   not an inference from a dense sample minimum.
4. **A fixed 1 µm downward translation fails definitively** at approximately
   **1.668860980 s**, with interval margin approximately **−0.390519 µm**;
   native replay reproduces it. Thus the saved patch has very little downward
   bed reserve, despite its positive ideal-curve certificate.
5. The native bed residual is **weighted**, so its tolerance cannot be used as an
   unweighted penetration distance. At the existing weight 400, compliance
   0.300 mm and residual tolerance 0.0005, the geometric overlap allowance is
   **0.325 mm**, not 0.800 mm. All constants and tolerances were left unchanged.

## Definition and safety scope

For each of three bones and `u ∈ {.2,.5,.8,1}`, native `Chain.samples` supplies
an off-centre elliptical section and its actual lowest z, `low`. The floor is the
native softened heightfield with all key depths equal to one. The existing gate
accepts this residual only when

```
sqrt(KEYBED_STOP_W) * max(floor - low - KEYBED_COMPLIANCE, 0)
    <= environment_tolerance
```

The classifier encloses the equivalent signed margin

```
low + KEYBED_COMPLIANCE + environment_tolerance/sqrt(KEYBED_STOP_W) - floor
```

No pressing-finger exception applies to this suffix. Nor does the upper-key
residual's high-z shortcut remove the bed check. There are five native floor
probes per section. Their actual offsets are ±0.64 times the section width,
because the caller and probe table each contribute a factor of 0.8. This is
**finite spatial proxy coverage**, even though certification is continuous in
time. It does not certify entire ellipse discs, inter-section skin, full mesh,
upper-key collision, self/interhand/arm clearance, force, sound, onset, or grace.
A positive grade means the existing tolerated residual is met, not literally
zero geometric overlap.

`blockout/rig/interval_keybed.py` extends `ContactIntervals` with interval section
FK, ellipse support, clamped sigmoid floor, black-key searchsorted branch hulls,
and all five probe maxima. Bernstein hulls and de Casteljau subdivision enclose
quintic Hermite motion. White-neighbour terms vanish at all-ones key depths.
Branch hulling can overestimate, especially at searchsorted boundaries; it can
cause unresolved results but must not turn uncertainty into passing.

Binary64 model-construction outputs, constants, endpoints and durations are
frozen as exact reals. Subsequent arithmetic uses a local 30-decimal-digit
`mpmath==1.3.0` interval context. This is a mathematical proxy certificate, not
a bound on all native binary64 rounding paths. The reconstructed model is the
currently hashed model, not an unverified assertion about historical producer
code. Root rotation is fixed; the runner supplies zero root Euler coordinates.

Statuses are `certified`, `witnessed_violation`, and `unresolved`. A failure cell
contains a proven failing midpoint; **its width is not failure duration**.
Unprocessed queue cells remain unresolved when the cell budget runs out.

## Unchanged-patch measurement

Saved input roots, relative to `rig_realism/`:

- `artifacts/realism/piano_clearance_preparation_20261015_all_digits/`
- `artifacts/realism/piano_jerk_ablation_20261015_fixed_poses/`

Final results:
`artifacts/realism/piano_interval_keybed_20261015_final/RESULT.json`.
Each call allows depth 18 and 8,191 processed cells; budgets restart per
segment/digit, not once per complete run.

| Patch / segment | Certified digit grades | Processed cells | Final partition leaves |
|---|---:|---:|---:|
| Clearance 0 | 5/5 | 69 | 37 |
| Clearance 1 | 5/5 | 1,753 | 879 |
| Clearance 2 | 5/5 | 1,179 | 592 |
| Rejected jerk 0 | 5/5 | 99 | 52 |
| Rejected jerk 1 | 5/5 | 61 | 33 |
| Rejected jerk 2 | 4/5, plus one definite failure | 29 | 17 |

The clearance patch used 3,001 processed cells / 1,508 leaves; the rejected jerk
patch used 189 cells / 102 leaves. Neither result has unresolved leaves.

Independent replay uses a power-basis endpoint linear solve, native hand FK and
`Chain.samples`, then evaluates `surface_under_soft_v` and the actual `_key_env`
emitter. It checks that the emitter's bed suffix equals the separately computed
weighted residual. Each patch has **3,855 segment/digit/time replay sites** (257
per grade). Clearance has **zero failed sites**. The rejected jerk patch has
**164 failed sites**, all in segment 2 / digit 2. There are 12 section margins
per site; these are not independent notes or performances.

The failure at exact segment fraction 0.5 is at distal `bone2:u1`:

- t = 1.716312 s;
- interval signed margin ≈ −0.0012872428420606982 m;
- separate scalar-native replay fails;
- worst of 257 sampled sites: −0.002312084307420934 m at 1.69938775 s.

These failure times, not the witness-containing cell width, are the evidence.
The already-known aggregate 164 sampled collision failures are not claimed as a
new discovery. The new result is their **definite mechanical-bed cause**, plus a
continuous failure witness and certificates for the other digit/segment pairs.

Five small coordinate-box/native enclosure diagnostics per grade found no margin
outside its interval enclosure. The boxes use ±2e-13 input padding and are only
cross-checks; that padding is **not** a derived floating-point roundoff theorem.
A replay discrepancy would abort the runner, not automatically refute the
mathematical interval extension.

## Vertical robustness experiment

Results:
`artifacts/realism/piano_interval_keybed_20261015_robustness/RESULT.json`.
The runner adds `[-0.5e-6,0]` to every z Bernstein control. This over-encloses a
common fixed downward wrist translation. Floor depends only on x/y, and the
section low shifts affinely with wrist z; there is no simulated key-depth
adjustment or policy relaxation. Other coordinates/limits remain unchanged.

Depth cap 24 and cell cap 32,767 per grade produced:

| Segment | All five digit grades | Processed cells | Leaves | Smallest certified robust margin |
|---|---|---:|---:|---:|
| 0 | certified | 71 | 38 | 4.61815806e-7 m |
| 1 | certified | 4,451 | 2,228 | 4.51901879e-11 m |
| 2 | certified | 1,383 | 694 | 5.71662592e-9 m |

All 15 grades are certified, with no witnessed or unresolved leaves. The
narrowest displayed lower bound is about **0.0452 nm after** the 0.5 µm
uncertainty has been included. It is a conservative enclosure lower bound, not
an estimate of the actual smallest remaining clearance.

A local numerical minimization on native bed margins located two thin sites.
It is not a numerical global-minimum proof. Each site was also evaluated on the
exact interval Bernstein curve at the chosen binary64 time fraction.

| Segment / digit | Time (s) | Local native nominal margin | Interval point with −1 µm wrist z |
|---|---:|---:|---:|
| 1 / 1 | 1.6688609798426606 | +0.609480976 µm | −0.390519024 µm: definite failure |
| 2 / 2 | 1.686777064801334 | +1.224234045 µm | +0.224234045 µm: no failure at this point |

At the first site, −0.5 µm leaves +0.109480976 µm and −0.6 µm leaves
+0.009480976 µm. Those are **point measurements**, not all-time certificates for
the −0.6 µm curve. The all-time certificate establishes at least 0.5 µm of
one-sided bed robustness; the 1 µm failure limits what can be claimed. More
precisely, by affine z translation the minimum nominal bed margin is bounded
approximately between **0.500045 µm** (from the certified robust lower bound)
and **0.609481 µm** (from the definite interval point evaluation). These are
bounds on the exact-real proxy, not a physically calibrated tracking tolerance.

Two depth-zero/cell-one probes on the difficult unshifted segment/digit pairs
both remain **unresolved**, rather than falsely passing or reporting a collision.
Five malformed requests were rejected: invalid digit, NaN tolerance, negative
depth, zero cell budget, and incomplete coordinate controls.

This positional uncertainty experiment does not preserve held contact, x/y
ownership, joint constraints, or derivative feasibility under arbitrary
perturbations. It is **not a robustness certificate for playing**. In particular,
the preceding iteration's subnanometre y-band fragility still exists.

## Verification and provenance

Executed pre-existing regression entry point:

```sh
cd rig_realism
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m unittest discover \
  -s tests -p 'test_hand_potential.py' -q
```

Actual result: **20 tests, OK**. They cover existing hand-potential behavior;
they are not new interval-classifier coverage and are not a performance gate.
The measurement runners, native replays, point witnesses, error-path probes and
hash checks provide the separately described local experimental evidence.

Reproduction of the final main measurement:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_interval_keybed_trial \
  --roots artifacts/realism/piano_clearance_preparation_20261015_all_digits \
          artifacts/realism/piano_jerk_ablation_20261015_fixed_poses \
  --out artifacts/realism/<fresh-output-directory> \
  --max-depth 18 --max-cells 8191
```

The robustness runner has a fixed immutable output name; rerunning it against an
existing directory deliberately fails rather than overwriting this evidence.
Both runners completed with exit 0 and saved their actual `RESULT.json` files.
The final main run took about 123.6 s; robustness took about 208.1 s on this host.

Source/model/patch hashes in the final main result (20 files) still match, and
those sources are archived under its `source_snapshot/`. Robustness has seven
explicit hashes; its dependency sources are also included in the final main
archive. Earlier v1 results/source snapshots remain untouched. Review found a
multi-root reporting defect: initial policy metadata described only the last
root's tolerance. The runner now records tolerance per patch; the final rerun
used unchanged matching tolerances and reproduced the grades. Model reconstruction
and native-roundoff scope limitations were documented rather than silently
promoted to complete guarantees.

Saved production motion, source note times, finger assignments, physical limits,
contact tolerances and previously rejected candidates were not modified or
promoted. No acceptance command is bound by the host. Any `CHECKPOINT.json` here
is a **local evidence inventory**, not the host canonical checkpoint or proof of
error-free/graceful playing.

## Next necessary work

Use the independently graded bed margin as a hard constraint when moving knot
positions **and** derivatives to create usable robustness, while preserving the
held-contact and joint bounds. Then extend continuous certification to upper-key
ownership/pressing branches and self-envelope clearance. Smoothing alone cannot
solve this: a motion with a positive ideal certificate but submicrometre reserve
should not be represented as robust or graceful.
