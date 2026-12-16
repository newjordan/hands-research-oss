# Signed palm-roll repair

The operator rejected the remaining outward palm rotation in the previous
`thumb_pad_posture_review` clip. A smaller absolute angle was not sufficient:
the old mirrored pronation drive still exposed each palm toward its outer side.

## Controller and independent check

`blockout/piano.py::_plan_root` now maps the planned rotation into signed
anatomical roll **[-3°, 0°]**, where positive roll means the little-finger edge
rises and exposes the palm outward. The raw planned sign is mirrored by hand;
the exported anatomical sign is not. Yaw and pitch are independent. This is an
engineering limit for this requested style, not a clinical range.

The bound is imposed **before IK**, with the pre-existing zero root-rotation
freedom retained in all playing-posture wrist/finger refinement passes. Arm
translation and finger articulation must find the contacts. Rotating an already
solved mesh, changing key depth by decree, reducing hand scale, or relaxing the
collision envelope is not a valid repair.

`blockout/rig/playing_posture.py::audit_playing_posture` reconstructs the hand
basis from the exported wrist transform and skeleton rest basis. Its defaults
are absolute roll <=3°, outward roll <=0°, pitch <=15°, and the existing active
thumb-pad orientation condition. It counts outward roll separately. A positive
2° roll on both hands is now rejected even though its absolute magnitude is
small. This independent gate is already called by `normal_hand_delivery.py`.

## Reproducible local diagnostic

```sh
HAND_SCALE=.7284 OPENBLAS_NUM_THREADS=1 ../mv_tools/.venv/bin/python \
  -m unittest discover -s tests -p test_piano_plan.py -v
../mv_tools/.venv/bin/python -u lab/palm_inward_repair.py
../mv_tools/.venv/bin/python -u lab/palm_inward_review.py --phase movie
../mv_tools/.venv/bin/python -u lab/palm_inward_review.py --phase actual
```

The scripts use exclusive immutable output at
`artifacts/realism/palm_inward_repair_20261014_v2`; do not rerun into an existing
result. A changed trial needs a new directory/version. Candidate generation
retains the full-score MIDI ownership/hold ledger, fixed keyboard, `.7284`
skeleton and skin, and native source clock for 280–284s, with two seconds of
physical warmup. It compares against the **recent 8° normal-size candidate**,
not the older 84° failure or oversized archive.
The v1 attempt failed its post-solve comparison on tuple/list schedule
representation and did not save the candidate. V2 compares the serialized
animation to the serialized baseline and retains candidate/invariant evidence
before rejecting a mismatch; no timing/ownership condition was relaxed.

The movie is a matched four-second low-oblique before/after at 24 fps, 96
frames. Overhead entry/bass/exit samples provide a second view. There are no
replay cuts, time dilation, synthetic roll gestures, or performance splices.
The actual-mesh phase uses the existing Blender parity, complete instrument and
both-diagonal self-intersection audits, original duties/releases on **both**
hands, and both/mixed-diagonal interhand surface context at six predeclared
paired native sites. Expected physical failures are reported, not suppressed.

## Limits

A signed-roll unit test or a posture pass is not naturalness/contact acceptance.
Six mesh samples do not certify all native frames or continuous-time collision.
Body/costume, force, full-performance joins, and audio synchronization are not
certified by this silent local diagnostic. The context-spline v2 refit remains
rejected and is not used here. Full-suite rendering and showcase promotion
remain paused pending actual contact/clipping and visual acceptance.

## Follow-up measurements: planner attribution and translation-only freedom

`palm_consistent_repair.py` produced v3 with **identical animation bytes** to v2
(SHA256 `00675128bc97699f0302706c6e0e77da065a31d19dfea6abd2ea4c526e74652f`).
The suspected target-frame mismatch was not causal for the active MPFB rig:
`_frame_targets` consumes `Tf`, while the direct `Rf` knuckle offsets belong to
the non-MPFB solve. At native52, replacing bounded `Rf` with raw 10.16°/11.04°
tracks leaves MPFB frame targets and planned roots exactly equal. The code comment
has been corrected; do not count v3 as a new finger-motion improvement.

The local `restore_pose(..., allow_rotation=False)` option now allows bounded
translation with the exported wrist rotation exactly locked. `allow_wrist=False`
still locks both translation and rotation; the default is unchanged. Full skin,
key action and temporal gates remain active. The targeted library regression
passes; it is not evidence of playing quality.

`palm_level_translation_trial.py` ran a paired static ablation at native64/65/67/68/70
with the same initialization/budget and original neighboring rate gates as the
fixed-root trials. Translation-only independently clears **2/5** formerly rejected
left-hand poses (65 and70), without outward roll. Actual Blender follow-up and
the separate neighboring-seed initialization trial are still in flight at this
checkpoint. No source-connected path has been exported or integrated.

`chopin_watch_publish.py` makes the operator-requested rough cut and the latest
level-palm comparison available in a separate `chopin-watch` site section. The
full-length cut remains explicitly labelled older oversized archive footage;
publication for review does not bypass the current-performance rejection gate.
