# Contact-conditioned hand preparation: measured expansion, dynamics still block

## New result

Implemented and measured a bounded contact-conditioned candidate expansion on the
same five-note Burgmüller passage, with unchanged notes, clocks, anatomical and
motion limits, static geometry thresholds and held-source ownership gates.

**445 added poses pass the existing native static gates, and the connected
endpoint-speed lower bound improves from 2.235807927 to 1.991953560 (10.91%).**
However, the full solver still has **no path**, first failing at layer 3. This is
verified candidate-coverage progress, not error-free piano playing or acceptance.

A new per-boundary **minimum quintic duration grade**, evaluated over all
statically admitted, ownership-compatible pairs, further localizes the remaining
obstruction: **every one of the 10 empty edge matrices has zero dynamically
possible rest-to-rest quintic pairs, before geometry.** All 542 pairs that pass
those dynamic limits also pass the existing sampled transition gates. In this
finite expanded graph, rejected transition geometry is not what closes those
10 gaps. This does not certify continuous or full-skin geometry.

## Implementation and invariants

- `blockout/rig/piano_potential.py`: opt-in
  `NativeMatrix.add_contact_preparations`. Original contact poses supply earlier
  preparation/later recovery and compatible hold proposals. Keep donor wrist and
  every held/idle digit exactly; lift only contact digits not physically required
  at the target time. Source-ending contacts count as physical roles. Native
  fixed-digit IK must achieve a positive undeformed-key clearance floor, rather
  than exploit the permissive source-role windows. Added poses are NOT recursively
  used as donors.
- `lab/piano_potential_matrix.py`: disabled-by-default CLI option
  `--contact-preparation`, finite height/horizon validation, protocol and proposal
  provenance output. The original candidate family is unchanged when disabled.
- `lab/piano_contact_preparation_audit.py`: exact saved-run comparison, independent
  locked-coordinate/hover checks, baseline speed-audit hash binding and analytic
  duration grades for the current quintic.
- API, units, limits, budgets and known scoring limitation:
  `lab/HAND_CONTACT_PREPARATION_API.md`.

All existing state/transition hard gates still run on added candidates. Soft
features cannot buy admission. Budget overflows reject before proposal IK rather
than silently prune. Existing source music, model/anatomy files, prior reports,
old artifacts, production planner defaults, audio and renders were not edited.
The workspace already contains unrelated dirty changes; none was reverted.

## Reproduction and observed verification

From `rig_realism/`:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m unittest tests.test_hand_potential -v
```

Observed exit 0: **Ran 20 tests in 0.009s, OK**. This is the pre-existing matrix
contract test entry point, unmodified in this iteration. It verifies the finite
solver contracts, not independent unit coverage of the new native proposal
method. The native experiment and saved-data invariant audit below exercise that
method. No broader test/build stack was run and no new tests were presented as
independent proof.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_potential_matrix \
  --midi examples/piano/burgmuller_op100_no2.mid --side R \
  --start 1.45 --duration .75 --iterations 16 \
  --contact-preparation .16 --preparation-heights .002 .006 \
  --out artifacts/realism/piano_contact_preparation_20261015
```

Observed process [974] exit 0; runner elapsed **293.307972558 s**. Final native
source files did not change during or after this run. Native static geometry was
rerun, not inherited from a frozen mask. Each dynamically possible edge received
nine native geometry sites. `RESULT.json` says `no_path_within_candidates` and
`performance_accepted=false`. No native motion export was produced.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HAND_SCALE=.7284 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_contact_preparation_audit \
  --baseline artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid \
  --expanded artifacts/realism/piano_contact_preparation_20261015 \
  --baseline-speed artifacts/realism/piano_speed_reachability_20261015/RESULT.json \
  --out artifacts/realism/piano_contact_preparation_20261015/COMPARISON_v3.json
```

Observed exit 0 after final analytic-duration audit correction. The output is
exclusive-create; use fresh output paths for reruns. It verifies:

1. Same source records/digest, selected five source IDs, original layer clocks,
   physical candidate spec and budgets.
2. Every original candidate and its original soft features is an exact prefix of
   the expanded layer. **All original unary and transition values**, including
   rejected entries, are exactly unchanged.
3. Model/source hashes differ from the earlier baseline only for the disclosed
   native adapter, runner and prior speed-diagnostic solver edit. Current expanded
   run source hashes still match its protocol. Baseline speed-audit hashes bind
   to the actual original saved graph.
4. Every saved added pose preserves its donor wrist and non-lifted digits exactly;
   continuing donor duties keep their digits. Independent FK confirms the added
   lifted pads clear their requested undeformed-key floors. Minimum measured
   surplus over the requested height: **0.0712306193 mm**.
5. Audit inputs remain byte-identical during the comparison.

### Retained diagnostic failures and corrections

Two patch attempts failed on context indentation; subsequent source inspection
and exact edits corrected them before execution. An initial comparison rejected
an absolute runner path against relative allowlisted paths; canonicalizing that
path corrected the provenance check. `COMPARISON.json` and `COMPARISON_v2.json`
are earlier, retained successful subsets; only **v3** includes the all-pairs
quintic-duration grade. The first v3 attempt raised `KeyError: 15` because its
auxiliary held-set accidentally included a duty ending at the right boundary.
It was corrected to the actual solver rule, `start <= left && end > right`, then
rerun successfully. No native result or original solver ownership rule was
changed by these audit corrections. A separate optional reviewer seat timed out
without a delivered opinion; no independent review endorsement is claimed.

## Fixed source and graph counts

Right hand; source window `[1.45, 2.2]` seconds; original five selected notes;
17 original time layers. Canonical source digest:

`dfa02d05443bfcf9772b7ee30f92a019097ace874eafd7ecfdc043750d7cf952`

| Quantity | Original | Expanded |
|---|---:|---:|
| Candidate states | 1,068 | 1,528 |
| Adjacent candidate pairs | 73,728 | 147,190 |
| Admitted adjacent edges | 109 | 542 |
| Global minimax endpoint-speed lower bound | 2.235807927 | 1.991953560 |
| Locally speed-impossible boundaries | 6 | 5 |
| First speed-disconnected layer | 3 | 3 |
| Actual full-solver first dead layer | 3 | 3 |
| Full-solver path | none | none |

785 conservative proposal requests produced 460 appended poses; 325 did not
achieve the proposal lift floor and were not added. Of the 460, 445 passed normal
static admission and 15 failed it. The count is not 460 independent movement
solutions: compatible contact/hold copies and repeated donor geometry are
intentional. Native IK solves totaled **1,720**, within the original 2,048 cap.
Original candidates remained identical, making this an additive comparison.

All 433 extra admitted edges fall in already nonempty rest/hold intervals.
**No previously empty edge matrix becomes nonempty.** More static coverage and
more total edges must not be mistaken for an end-to-end movement improvement.

## Detailed boundary grades

For the six previously speed-impossible boundaries:

| Boundary | Old best endpoint speed ratio | New best endpoint speed ratio | Best quintic duration / available time | Actual admitted edges |
|---|---:|---:|---:|---:|
| 2 → 3 | 2.015784 | 1.269818 | 4.542692 | 0 |
| 4 → 5 | 1.160571 | 0.961592 | 3.953101 | 0 |
| 7 → 8 | 1.427687 | 1.245182 | 4.804816 | 0 |
| 10 → 11 | 1.935280 | 1.935280 | 5.990076 | 0 |
| 12 → 13 | 1.313010 | 1.313010 | 4.933945 | 0 |
| 15 → 16 | 1.484128 | 1.091666 | 3.614105 | 0 |

The last short boundary is the crop end, not a musical attack. Speed ratios are
necessary conditions independent of interpolant. Duration ratios include exact
per-coordinate and Euclidean wrist speed/acceleration bounds **for the existing
rest-to-rest quintic only**, minimized across all admitted compatible pairs.
Neither kind of local best pair necessarily forms a connected passage. The
reported global minimax bound is computed separately by dynamic programming.

### First attack: preparation reduces, but does not eliminate, the gap

Boundary 2→3 has 21.316 ms available. Compatible static pairs increase from 165
to **2,597**, but still **zero** satisfy the necessary speed bound. Best new pair:

- left state 50, `contact-prep:2:5:11:0.002`;
- right state 78, `contact-prep:3:5:11:0.002`;
- common original donor layer 5, state 11;
- left lifts digits 0 and 1, right retains digit 0 on source 15 and lifts digit 1;
- limiting coordinate 5, native `finger1-2 flex`;
- displacement **0.3248094060 rad**, versus old best **0.5156215136 rad**;
- necessary minimum time **27.06745050 ms**, versus **21.316 ms** available;
- best quintic dynamic time across all pairs **96.83201898 ms**.

Unlike the previous ring-finger witness limited by an idle thumb, this best
expanded witness uses the thumb itself on the first source note. The limiting
coordinate remains in the thumb chain but its role has changed; this is not
proof that every possible strategy has a thumb obstruction.

### Speed-only improvement does not imply acceleration-compatible motion

Boundary 4→5 has exactly **one** speed-possible pair, ratio 0.961592, where the
old graph had none. Yet every pair fails the current quintic's dynamic bound:
the best requires **84.26430804 ms**, versus **21.316 ms** available. This is the
first measured separation here between repaired endpoint-speed coverage and
unrepaired rest-to-rest dynamics. The minimum duration cannot be inferred just
by reporting the speed-best pair's acceleration; the audit enumerates all pairs.

Recovery boundaries 5→6, 8→9, 11→12 and 13→14 also remain dynamically empty. Their
best quintic duration ratios are **1.182160, 1.467603, 1.122165 and 1.053304**,
respectively. Thus adding only attack-preparation poses is not enough; recovery
and through-motion consistency must be considered on the whole clock.

## Interpretation for hand classifiers, grades and graceful motion

Keep separate grades for source/physical invalidity, static candidate coverage,
interpolant-independent speed connectivity, primitive-specific dynamics, sampled
geometry, and eventual full performance admission. This iteration expands and
measures the second grade, improves but does not pass the third, and adds a more
precise measurement of the fourth. It does not supply a perfect learned
classifier or a validated human grace score.

Added proposal soft naturalness uses tendon coupling without the original
candidate family's next-note readiness residual. This mismatch is explicitly
documented, not presented as calibrated ranking. It cannot affect the no-path
finding because the rejecting gates ignore soft weights. Shared action-feature
calculation and calibration are required before interpreting a future mixed-
family path's soft cost as improved naturalness.

The bound reduction is **not a recommendation to scale limits**, alter tempo,
shorten source holds or weaken geometry thresholds. The remaining first speed
obstruction also means that merely swapping interpolation while freezing these
endpoints cannot solve the passage. Full skin, continuous collision, key
actuation/timing, interhand/arm and human naturalness remain unvalidated.

## Next experiment, now better localized

1. Keep this additive preparation implementation as opt-in research, not a
   production/default promotion. Reuse the fixed passage and exact comparison.
2. Generate contact-manifold paths with **nonzero endpoint velocity states**,
   beginning descent earlier than the last short preattack interval, while
   preserving every original hold and original source clock. Endpoint changes
   remain necessary at boundary 2→3; through-motion alone on frozen endpoints
   cannot fix a speed lower bound above one.
3. Start the derivative-state experiment at the newly speed-connected 4→5
   boundary, then include recovery and global connectivity. Compare against the
   new all-pairs duration grades rather than tune soft scores. Do not require an
   artificial stop at every anticipation, attack and release anchor.
4. Recheck actual contact preservation and all existing sampled gates; then add
   continuous/full-skin, interhand/arm and source-key-action checks before any
   performance promotion or claim of graceful/error-free playing.

## Artifact integrity

Measured SHA-256:

- Native adapter: `9527377a34670d2a91881056f0ada7f776c7f661e7738afb82930768c2c075e2`
- Matrix runner: `1315f6eb0d34ce0172f0a96fd43a5848ef12a202693617fbe5f81d18fadb465c`
- Final audit runner: `854468dbbeaeb3e4fe00663b827ed36b5192be3b532f9c317d664c50c11115e3`
- Unchanged matrix tests: `b452157db3a538e07279a0c7e61c37ef224a89756c35a705fb8df1089a3d9a03`
- Native `RESULT.json`: `34ae3c0bafaa564be2ace73c9ff2b6121cd8c497e74b749bbb1becb593edd442`
- Final `COMPARISON_v3.json`: `0e513896c5bb367c95568c6ae5a05adb5be4a1e060d83008570a9e071024a8e3`

The JSON audit includes complete input hashes; protocol includes source/model
hashes. No loop-acceptance check is bound, and this is not a declaration of loop
completion. The task remains open with a narrower, reproducible dynamics blocker.
