# Guarded free-digit experiments

`blockout.rig.free_digit.relax_free_digit_seed(rig, frame, *, digit, alpha, protected_duties)` is an opt-in pose seed, not a controller or clearance certificate.

- Invalid digit/blend, nonfinite/bounded anatomy, inconsistent root or rotation fail explicitly.
- Active, assigned, unknown-owner or protected-duty digits fail closed.
- It changes only the selected digit's joint block, recomputes FK fingers/pads, and deep-copies the frame. Wrist/root, other hands, other joint angles, key depths, body and clock remain unchanged. It does not suppress source notes.
- The caller must supply original source-duty ownership, approach and release guards. An empty protection list is **not** evidence that the complete source is duty-free.
- A convex blend stays within native joint bounds, but can enter neighboring keys or other skin. `HandRig.q_rest` is an anthropometric initialization, not a universally safe target.

## Working-hand transfer protocol

`lab/free_thumb_transfer.py` uses full original source-owned holds, 120 ms approach / 150 ms release guards, no assignment/activation, and a predeclared 0.4 s minimum native gap. These times are experiment settings, not scientific pianist thresholds. The only eligible left-thumb interval is native frames 61–73 in the existing calibrated Chopin excerpt (source 282.5417–283.0417 s). A shorter seven-frame gap is deliberately not pulsed.

`lab/free_thumb_collision_path.py` instead optimizes four shared thumb-joint offsets using finite subdivided skin / instrument and mixed-diagonal self-crossing witnesses; root and all working fingers remain fixed. Quintic entry/exit perturbations have zero analytic value/velocity/acceleration at joins. **The emitted native 24 fps animation and existing linear-between-native-frames playback are NOT certified C2**, and an analytic C2 offset would not repair the defective baseline path.

`lab/free_thumb_path_audit.py` audits the actual replay of saved native poses at quarter-frame sites (57 sites), not an alternate smoother interpolant. Original held/release duties and independent skin-derived key travel are retained. No-regression comparisons do not relax the physical clear or original actuation gates. Independent Blender export/parity and `contact_window_rendered_audit.py` remain distinct checks.

All artifacts are exploratory, `rig_promoted=false` and `performance_accepted=false`. Actual meshes, emitted joins, duties, source state invariants and derivative evidence must be reported together before review promotion. A failed source endpoint cannot be made clear while kept identical.
