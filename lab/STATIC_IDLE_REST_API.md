# Static inactive-hand rest seed (opt-in)

`blockout.rig.idle_rest.static_idle_rest_seed(rig, frame, *, held_duties,
release_duties)` emits a **single static proposal**, not playback or an accepted
collision-free path. Production controller does not import it.

The caller must reconstruct both original source-held and source-release lists.
Missing lists, any duty, assigned key or nonzero activation refuse output. No
finger identity, duty, note time, key depth, root, wrist, elbow, opposite hand or
body is altered. The hand's calibrated joint rest is emitted through existing
native FK; no skin vertex edit, resizing or clamping.

Independent BOTH/MIXED full skin and instrument audits are still mandatory.
One original idle L native42 pose changed from90 actual self-surface crossings to0
at full calibrated rest, no instrument penetration, unchanged root/arm, maximum
joint difference .3662287524 rad. All five static sweep counts exactly matched
Blender90/70/49/12/0. `idle_rest/SEED_REPLAY.json` records byte-equivalent pose replay
by this API and refusal of missing/nonempty duty lists.8 existing skin tests
passed after implementation; this is not connected motion, comfort or naturalness
validation. Joints need source-boundary-aware timing/clearance before promotion.

Followup thumb-only intervention keeps four nonthumb joint vectors unchanged and
uses the same material audit; its report, when available, lives under
`artifacts/realism/actuation_bracket_20261013/idle_thumb/FOLLOWUP.json`.

The review roughcuts on `/band/#rig-realism` use eight seconds of this static
experiment before SAVED earlier-controller whole-suite/Chopin footage. The seed
is NOT integrated into the performance. Original audio timing, explicit warnings,
full AV decode receipts and source/media hashes are retained. No perfect playing
or human biomechanical evidence claimed.

## Followup: sampled temporal interior (2026-10-13)

`lab/idle_thumb_window.py` constructs a separate laboratory C2 path with only
the thumb coordinates replaced by calibrated rest. In the 0.208333333 s inactive
native40–45 window, complete sampled geometry is clear at **41/41** declared
times versus **0/41** reference times. Nonthumb coordinates, wrist/root, other
hand, original key commands and physical clock stay equal between treatments.
There are **zero original held/release duties**: these are not 41 playing passes.

Actual Blender BOTH/MIXED selected-hand crossing counts at three review times
are **[88,90,88] → [0,0,0]**, with zero repaired instrument penetration. Separate
actual two-hand context finds zero interhand/self crossings of both hands in
the three repaired poses. Interior C2 joins and an engineering derivative hull
bound are measured; neither certifies continuous skin clearance or comfort.

**Not integrated:** repaired native endpoints differ from the clipped source
endpoints. Entry/exit windows must extend into the original surrounding passage
and satisfy source-boundary pose/velocity/acceleration plus physical clearance.
Fixing a collided endpoint and preserving that endpoint are incompatible.
See [temporal coordination findings](references/coordination_20261013/RESULT.md)
and `artifacts/realism/idle_thumb_window_20261013_v2/ACTUAL_REVIEW.json`.
