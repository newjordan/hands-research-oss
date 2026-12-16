# Time-partitioned entry classifier (iteration 24)

Research-only. `blockout.rig.interval_entry.certify_entry_path(g, times, roles, coordinates, velocities, accelerations, max_depth=24, max_cells=8191)` adds an explicitly partitioned approach/attack/held trajectory classifier. No production policy, physical limit, tolerance, fingering or original duty timestamp is changed. This is not admission of a whole performance or a physical note-on certificate.

## Temporal and mathematical contract

* Roles must cover precisely the sources whose CLOSED duty intervals intersect the requested horizon. Source and digit identities must be valid; source identities are unique. One digit may not own two simultaneous permissions. Duplicate allowed pitches are refused.
* Original source start/end and closed attack-lead/release-tail boundaries partition every original quintic. Open-cell permission is its constant interior policy, enforced conservatively on the closed restriction. Duty contact is enforced on any cell with interior duty overlap, including its closure. Every exact policy boundary is also classified as a singleton with its own closed native policy. Redundant singleton checks at shared knots are intentional.
* Restriction uses outward interval de Casteljau at exact-real normalized event times, not a refit or sampled midpoint. Kinematics always classify the entire original quintic using its original frozen binary64 duration. Shared original knot jets implement exact internal C2 joins.
* Fixed root rotation and bit-identical fixed wrist coordinates, with zero wrist jets, are required. Input arrays must be complete, finite and ordered. Unknown/exhausted subgrades remain unresolved; any definite violation rejects the conjunction.
* Native nominal pad contact, ownership, thumb-facing, upper-key/keybed geometry, unwanted depression, all native skin-pair proxies, and position/speed/acceleration limits are retained. Thumb-facing is conservatively required during the whole assigned-thumb entry, not only the held portion. Mean-value contact is opt-in here; existing held APIs remain unchanged.
* Existing frozen-binary64/exact-real interval scope applies. No native roundoff enclosure, physical uncertainty, full-mesh collision guarantee, exterior splice, hammer action or musical-onset guarantee is supplied.

## Measured experiment

From `rig_realism/`, with a fresh output directory:

```bash
HAND_SCALE=.7284 PYTHONPATH=.:/home/frosty40/.local/lib/python3.12/site-packages \
 /home/frosty40/h3_band_TFCV/.venv_blockout/bin/python \
 -m lab.piano_thumb_entry_trial --braking \
 --out artifacts/realism/thumb_entry_REPRO_v1
```

The default protocol and held candidate are the preserved Burgmueller grid and iteration-23 thumb candidate. `--braking` proposes coordinated thumb joints with a nonzero permission-edge jet, brakes into the saved held endpoint, then appends the unchanged flowing hold. Polynomial extrema are a numerical search screen, not the certificate. The classifier is the authoritative nominal continuous result. Dense independent power-basis/native/emitter replay remains diagnostic only.

The first Cartesian-IK entry family failed; retain it as failed family evidence, not an impossibility proof. The coordinated family succeeds without rescaling the note clock or tolerances. It also exposes the next missing musical gate: attack permission allows early key depression. Physical note-on is explicitly false.

## Video export

`python -m lab.piano_thumb_entry_video --candidate <experiment_dir> --out <fresh_video_dir>` exports original full-precision native FK poses and production gated emitter depths. Only playback time is slowed; joint/skin motion and key travel are not amplified. `EXPORT.json` binds the input hashes. Use `blockout/blender_piano.py` positional anim/out arguments, `--hands mpfb --engine WORKBENCH --res 960x640`; a far radial camera with `--eye -0.03,0.12,0.10 --look 0.14,0.025,0.012 --lens 50 --hide body,case` exposes the thumb. Skin appearance is not skin certification. The review is silent because physical hammer timing remains unvalidated.
