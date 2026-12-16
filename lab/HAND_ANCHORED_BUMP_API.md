# Endpoint-anchored pose-bump research API

Implementation: `lab/piano_anchored_bump_trial.py`. This creates diagnostic copies;
it does not modify the seed, production controller or saved source trajectory.

The seed has four native pose/velocity/acceleration knots and fixed source timing
and fingering. The experiment uses a previously measured constant pose direction
and the rejected minimum-jerk patch only as a derivative direction. For normalized
phrase time x, define B(x)=64*x^3*(1-x)^3. At the existing knots:

- q_new = q_seed + scale * B * offset
- v_new = v_seed + scale * B'/T * offset + alpha * (v_donor-v_seed)
- a_new = a_seed + scale * B''/T^2 * offset + alpha * (a_donor-a_seed)

The actual motion remains native **piecewise quintic Hermite interpolation of
these jets**, NOT the global degree-six bump. The bump merely supplies coherent
pose/derivative changes to the knot data. Because B,B',B'' vanish at both ends,
all three external jets can be preserved; the runner explicitly restores the
original endpoint arrays and checks bit-identical equality. Interior joins share
one q/v/a row, preserving local C2 continuity. A positive result does not certify
the pre-existing exterior phrase, full score or physical execution.

The bounded measured grid uses scale {.25,.5,1,2} and derivative alpha
{0,.01,.02,.05}. It rejects sampled native failures and numerical extrema outside
unchanged position/velocity/acceleration limits before ranking by dimensionless
integrated squared jerk. **This search screen is not an all-time certificate.**
The selected copy is subsequently checked with independent power-polynomial
native replay and all separate continuous hard grades. Unresolved never admits.

From `rig_realism`:

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. \
 ../mv_tools/.venv/bin/python -m lab.piano_anchored_bump_trial \
 --out artifacts/realism/piano_anchored_bump_REPLAY
```

Supply optional `--seed`, `--donor`, and `--offset-root` to choose explicit saved
inputs. Output directories must be fresh. `RESULT.json` retains all rejected
trials. `PATCH.json` is written only for an improving sampled-clear candidate.
`PROTOCOL.json` preserves the original physical policy, not a production admission
record. The source snapshots identify the actual measured script and inputs.
Final subgrade results and splice checks are inventoried by
`lab/piano_anchored_combined.py`; it is a measured-path-specific evidence utility,
not a general production acceptance function.

No claim covers unintended-key depression continuously, thumb actuation,
palm/arm/interhand/full skin, force/action/audio, uncertainty or artistic grace.
The saved negative self-clearance threshold still permits proxy overlap. The
unchanged saturated final joint means no positive uniform anatomical reserve
can be claimed while anchoring that endpoint. Lower jerk is a local motion
metric, not an error-free or perceptually graceful performance certificate.
