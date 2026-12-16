# Coupled thumb / wrist / mechanical-bed research grades

Iteration 42 adds opt-in research code. Production motion, native tolerances,
key geometry, contact allowances and motion limits remain unchanged. These
routines DO NOT admit a performance or produce an overall grace score.

## Proposal constraints

`blockout.rig.thumb_envelope`:

- `thumb_sections(rig, rotation, q, wrist)` vectorizes the native twelve
  `Chain.samples` ellipse sections for `[sites,4]` thumb positions with a fixed
  wrist rotation. Returns section centers, lowest z, widths and `(bone,u)` labels.
- `thumb_instrument_margins(graph, q, wrist, pad, permitted=True)` returns
  `(mechanical_bed, moving_upper)` signed **native residual-metre margins**.
  Positive means that scalar residual is below the unchanged environment gate.
  The fixed bed includes its compliance and `sqrt(KEYBED_STOP_W)` weighting;
  the upper model has conditional own-key give and actual pad-inferred depth.
- Scope: source 15 / white key 69; other keys undepressed in the moving-upper
  calculation. This is not a general multi-key or interhand implementation.
- `permitted` may be a boolean per site. The entry left boundary is evaluated
  explicitly without permission. The bed has no pressing exemption.
- `single_key_surface` is the native soft heightfield algebra for a varying
  depth of one white key. It is not a new surface geometry.

`lab.piano_bed_constrained_entry_trial.EnvelopeFamily` adds all thumb envelope
margins to the previous enclosed angular search. It retains the 30 ms attack,
13 ms brake, 12 rad/s / 200 rad/s² joint and 1 m/s / 15 m/s² wrist hard gates.
Inward search targets (e.g. 14.99 m/s²) are not replacement admission limits.

`lab.piano_dense_envelope_trial` changes generation nodes, not the curve family
or grade. `lab.piano_buffered_envelope_trial` is a rejected tighter-wrist-target
ablation; optimizer success is not feasible constraint satisfaction.

The saved proposal records native finite full-hand reasons and vector/scalar
parity. Final dense generation: 41,688 scalar section/residual comparisons,
maximum difference `2.7755575615628914e-17 m`. This is a scoped numerical parity
observation, not a proof of equivalence for all inputs.

## Independent saved-curve grades

1. `lab.piano_free_entry_replay` consumes serialized power coefficients, not
   optimizer parameters. Exact rational Bernstein subdivision grades thumb
   position, speed and acceleration over complete spans. It also reports tiny
   serialized join defects rather than claiming exact C2.
2. `lab.piano_composite_span_probe` reconstructs the saved nonlinear wrist
   compensation analytically and probes 4,097 dyadic sites per span. Its extrema
   are diagnostic sites, NOT proven global extrema.
3. `lab.piano_composite_point_replay` independently reconstructs those selected
   rational points with 75-digit outward interval jets. It rechecks source hashes
   and reports wrist acceleration and twelve mechanical-bed section margins.
   A negative margin or excess wrist acceleration is a valid point rejection;
   a positive margin at a point is not an interval certificate.
4. `blockout.rig.interval_composite_thumb.CompositeThumbIntervals` constructs
   exact-rational derivative Bernstein nets from the serialized power curves.
   `set_anchor(first_angular)` binds constant wrist XY from the declared entry.
   `controls(angular, depth, duration)` produces five channels × three jets.
   `classify(controls, max_cells=..., max_depth=..., mechanical_bed=True)`
   conservatively boxes angular/depth jets, evaluates the nonlinear native pad
   jets, compensates wrist z with the moving-y lever and checks wrist speed,
   acceleration and all twelve thumb mechanical-bed section margins.
5. `lab.piano_composite_cover_replay` checks source bindings and applies that
   covering classifier. It records a complete sorted dyadic partition of every
   span. Budgets, uncertain denominators or other support failures remain
   `unresolved`. It never substitutes a quintic wrist fit or a midpoint guess.

## Grade semantics — no averaging away a hard failure

Keep these axes distinct:

| Axis | Current dense local candidate |
|---|---|
| Native sampled geometry | clear at 386 sites, including entry left-policy check |
| Thumb joint position / speed / acceleration | whole-span rational certified, 96 subgrades / 128 regions |
| Nonlinear wrist + thumb fixed bed | covering **unresolved**, 511-region budget per span |
| Moving upper surfaces, ownership, self/interhand | no whole-span certificate |
| Exact C2 of saved coefficients | not established; acceleration join defect ~`1.06e-12` |
| Musical phrase / realistic grace / forces / real hardware | not assessed |
| Performance admission | false |

The coarse candidate cleared 98 native sites and passed whole-span thumb joint
checks, yet outward replay found wrist acceleration `15.00789194693044 m/s²`
between generation sites. It is rejected. The denser candidate avoids that known
witness but must not be promoted merely because no selected point fails.

## Reproduction (from `rig_realism/`)

All outputs are create-once research paths; choose a fresh output on rerun.
Set `HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 PYTHONPATH=.` and use
`../mv_tools/.venv/bin/python`:

```sh
-m lab.piano_bed_constrained_entry_trial --out NEW_COARSE_BUNDLE --maxiter 350
-m lab.piano_dense_envelope_trial --warm NEW_COARSE_BUNDLE/PROPOSAL_0.json \
  --out NEW_DENSE_BUNDLE --nodes 97 --target 14.99 --maxiter 350
-m lab.piano_free_entry_replay --bundles NEW_DENSE_BUNDLE --out NEW_JOINT_RESULT.json
-m lab.piano_composite_span_probe --bundle NEW_DENSE_BUNDLE --out NEW_PROBE.json
-m lab.piano_composite_point_replay --bundle NEW_DENSE_BUNDLE \
  --probe NEW_PROBE.json --out NEW_POINTS.json
-m lab.piano_composite_cover_replay --bundle NEW_DENSE_BUNDLE \
  --out NEW_COVER.json --budget 511
```

Next methodological target: preserve the translation-invariant section-minus-pad
cancellation in bed bounds and center the wrist interval/Taylor bounds. Merely
increasing sampling density is not a proof of continuous admissibility.
