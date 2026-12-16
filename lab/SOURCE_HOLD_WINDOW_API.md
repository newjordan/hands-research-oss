# Opt-in source-hold scheduling and contact-window research API

`piano.compile_score(notes, preserve_source_holds=True)` now requests each
original MIDI gate without automatic fingering-repair, reuse-preparation or
reach-motion early releases. This is independent of `key_action_plan`: do not
fabricate a physical plan, canonical timing receipt or pedal evidence simply to
ask for unshortened source holds. Input is copied, ownership/full-score fingering
is compiled before cropping, original event identity is retained, and same-digit
overlaps remain in `key_actions.interval_conflicts(score.hands)`.

- Default is **False**; existing music behavior is unchanged.
- `preserve_source_holds` must be an explicit Python boolean; invalid values fail.
- A valid physical plan still controls its own proposed physical durations;
  `True` does not override a validated explicit pedal/key plan's own action gates.
- Strict source duration is a requested kinematic duty, not a claim that every
  MIDI sounding duration is necessarily a pianist's physical key hold.
- Once compiled, pass the score to `prepare_plan(compiled_score=score, ...)`;
  re-compiling a window or overwriting a finger assignment after failure destroys
  the intended experiment. One-target-per-digit conflicts remain failures.
- Strict `_event_candidates` now ranks an actually held event before preparation
  for its next event. Retaining the scheduled end alone did not prevent the
  preparatory strike window from winning the current finger assignment. Default
  (non-strict) event priority is unchanged. The frozen full-score Brahms passage
  was regenerated as an identical-ledger, identical-producer-input comparison,
  with only `blockout/piano.py` differing; this is not a new generalization draw.
- `lab/composure_trial.py --full-score --source-holds` exposes this opt-in mode;
  using `--source-holds` without complete-score compilation fails explicitly.

Separate experimental `blockout.rig.contact_window.ContactWindow` operates only
on saved normal-size native poses. It validates uniform original timestamps,
anatomical digits and interior free indices; boundaries cannot be optimization
variables. Coordinates are mm wrist shifts, radian rotations and actual joint
angles. Decode reconstructs FK/pads/elbows from the same skeleton; an unselected
digit's unchanged local angles still move with the wrist and still collide.
No arbitrary skin point is repositioned independently and no production control
path imports this optimizer. `lab/contact_window_trial.py` records exact source,
initial and producer snapshots; hinges are optimizer variables and independently
derived from distal material skin before reporting anything as support.

Full-face self witnesses and triangle/solid witnesses are optimization aids only.
Final untrimmed both/mixed diagonal audits cannot be replaced by their inset
constraints. Quarter-interval sampling is NOT a continuous collision certificate.
The next required gate is off-collocation coverage, source-boundary joins and
interhand clearance. Smoothness / comfort / forces remain separate questions.

## Historical ownership is not current assignment after release

`lab/contact_window_rendered_audit.py --release-source-ownership` preserves the
original source-end owner while allowing lawful reassignment to a different key.
It uses **all evaluated hand vertices and both quad diagonals** to invert the
ended key's hinge, rather than checking only its former distal digit. Missing
historical ownership still fails. Held notes still require their current original
assignment, >=.9 depth, actual finite-top support and matching key state. Release
still requires both stored and full-hand-derived depths <=.1, matching within
.001, plus unchanged complete solid and self-surface audits. No tolerance was
relaxed. This is one-hand actuation evidence: the other hand's incidental contact
and interhand clearance remain separate unimplemented gates.

The optional matching flag on `lab/contact_window_prerequisites.py` distinguishes
held current assignment from historical release ownership. Its successful result
is only a precondition, never skin/playing acceptance. `lab/contact_window_trial.py`
retains the legacy release/current-assignment prerequisite in already-frozen
experiments; generalization to lawful reassignment needs explicit ended-pitch
hinge slots and complete-hand release inversion before a new optimizer run.
Existing attempts and output hashes must not be rewritten under the corrected
audit's new meaning. Corrected evidence is written to fresh filenames.

## Visual / website scope

`lab/contact_window_showcase.py` produces a 25.5 s rough 1280x720 native-24fps
systems cut: two fixed camera views, matched before/after source-passage replay,
explicit static release witness, primary handbook scan and dot/line plots. The
two 3.5 s motion segments retain original timestamps; static explanatory cards
are disclosed. The synthetic original-MIDI guide audio does not prove physical
key actuation. The poster repair mode only finishes an RGB JPEG after validating
the already-encoded video receipt; it does not rewrite video or its provenance.
