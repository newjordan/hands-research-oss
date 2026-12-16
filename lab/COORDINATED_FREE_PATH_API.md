# Coordinated free-digit joint path (laboratory, opt-in)

`blockout.rig.coordinated_free_path.CoordinatedFreePath` is a native-joint evaluator for the calibrated Chopin laboratory passage, not a production controller or piano-playing certificate. Production imports are unchanged.

It changes only the selected free digits (this experiment: left thumb and middle), through native FK. The wrist/root, elbow, other hand, body, assignments, activations, source ledger, clock, anatomy and key commands are retained. The caller must validate full original source approach/hold/release ownership; visible zero activation does not establish freedom. The trial and independent audit do that separately and fail on missing/ambiguous ownership.

A quintic interpolating spline matches the selected native source joints inside the splice. At the two boundaries it matches the source pose, outside linear one-sided joint velocity, and zero acceleration. A separate quintic plateau perturbation has zero pose/velocity/acceleration at both boundaries. `PATH.json` stores actual knots, coefficients, source hash, joint identities and offset. The independent off-grid audit reconstructs those serialized coefficients, not a new interpolation through the candidate poses.

**Scope limitation:** C2 applies to these selected joint coordinates inside the splice and at its two joins. Unchanged root/orientation/other-digit/key channels retain the source interpolation. Entire skin motion is not declared C2. `native.anim.json` is a pose sample export, and linearly interpolating it is NOT replaying the serialized evaluator. Review media sample the actual evaluator explicitly.

Geometry, anatomy, original held/release obligations and relative numerical-motion no-regression are measured independently. Sampled clearance is not continuous clearance. Failed source duties are retained and not credited as successes. The source commands at 56/57 declared times are algebraically incompatible with the existing held-depth+agreement gate, even if geometry is repaired; see `COMMAND_OBSTRUCTION.json` and the primary-science note.

Study and artifacts: `lab/references/coordinated_contact_20261014/SCIENCE.md`, `artifacts/realism/coordinated_free_20261014/`. No force, perceived naturalness, inward wrist-turn or whole-score acceptance is claimed.

## Separate original-bass contact replay follow-up

`lab/coordinated_bass_contact_eval.py` is a different, opt-in experiment. It uses
the fixed-root, all-native-joint original-bass continuation poses, not the C2
free-digit spline above. At each off-grid time it first interpolates complete
native geometry, then derives **only pitch44's command** from the source-owned
little-finger distal skin using both quad diagonals. Original assignments,
activations, clock, other keys and the other hand are retained. Source ownership
is independently checked by the full geometry/action evaluator.

The matched25-site comparison passes17/25 with linearly blended endpoint key
depths and25/25 with skin-driven replay, without changing the moving fingers.
Three selected independently exported Blender midpoint skins also pass the
existing10µm instrument/finite-support/held-depth gates. This is not independent
human evidence, force simulation, continuous collision proof or comfort
validation. Original source entry/exit samples and the right hand still fail.

`lab/coordinated_contact_roughcut.py` evaluates contact96Hz before24fps diagnostic
display. Its rendered frames are **not** a reusable contact-preserving linear
animation export; interpolation of those saved poses/key commands can reintroduce
the mismatch. `lab/coordinated_suite_review.py` creates a labelled review edit
with the calibrated4s diagnostic followed by saved oversized archive footage,
not a newly corrected whole Chopin/suite performance. Production defaults are
unchanged. See `lab/references/coordinated_contact_20261014/RESULT.md` for all
negative controls, relative-speed costs and exact artifact paths.
