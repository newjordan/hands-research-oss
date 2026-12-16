# Contact runner duty-coverage guard — iteration 15 addendum

Implementation: `lab/piano_interval_contact_trial.py:held_sources_for_segment`.
This updates the measurement runner only, not the interval FK/predicate library,
production controller, motion, note clock, assignments, limits or tolerances.
Historical reports and results retain their original bytes.

## Bug and corrected precondition

A midpoint membership filter can miss a duty with positive-length overlap with a
segment. Example: segment `[0,1]`, source A held throughout, source B held over
`[.1,.2]`. Both roles exist. The old filter returns A only; its subsequent
"split at duty edges" assertion cannot see B. B's geometry never reaches the
classifier. This is a real coverage omission, not a demonstrated false interval
bound for a duty that was actually classified.

Before spending classification/replay budget, the runner now preflights every
segment. Every selected/assigned source record must be identifiable and have a
finite, strictly ordered duty. Every positive-length overlapping duty must have
a role and cover the complete segment. Otherwise it raises `ValueError`: split
at the source boundaries, do not silently discard the shorter hold. Duplicate
roles/records, missing selected records, nonfinite/empty segments and a segment
with no held source are rejected. Duties touching only a boundary are excluded
from that segment; the included duty is still checked on closed endpoints.
The runner does not synthesize segments or extrapolate free-flight correctness.

The saved clearance and rejected fixed-pose-jerk patches have aligned boundaries.
Both yield source lists `[[15], [15], [16]]`; neither loses a duty under the new
guard. Historical certificates are not rescinded on the basis of this bug.
The old runner is preserved in the iteration-14 source archive, and iteration-15
records its hash instead of claiming old results were produced by patched code.

## Verification and scope

The project's existing `unittest` entry point ran 20 existing hand-potential tests
and 8 focused guard regressions: **28 tests, OK**. The regressions address holds
before/after midpoint, partial holds, missing roles, adjacent/simultaneous holds,
duplicate roles, and an empty held segment. They test the guard, not interval
arithmetic soundness or piano-performance acceptance.

Reconciliation command, from `rig_realism`:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
  ../mv_tools/.venv/bin/python -m lab.piano_iteration15_audit
```

This command creates a fresh immutable audit directory and refuses rerun into the
existing one. Its completed result has 133 local evidence assertions; it is not
an externally bound verifier or host canonical checkpoint.

The contact certificate remains the existing **rig_qa** predicate, not strict
production actuation. The 10 µm QA ownership allowance and black-key edge
conventions differ from `blockout.contact.on_key`; production also checks thumb
orientation. Two concrete ownership counterexamples and a separate 771-site
strict native replay are recorded in the iteration-15 result. The saved patch
has zero strict ownership failures at those sites. That finite observation is
not an all-time production-actuation certificate, nor evidence of force, audio
onset, release, full-skin safety, grace, or a connected full-score performance.
