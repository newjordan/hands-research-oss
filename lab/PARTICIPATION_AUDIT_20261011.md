# Participation readiness audit — 2026-10-11T23:08:47-05:00

## Decision

**Ready to participate; not ready to certify a perfect or physically realistic performance.**

I inspected the project handoffs, current `rig_realism` worktree, research packets,
protocols, archived frozen-run reports, exported fingering and saved renders. I ran
one fresh complete test gate. This is a readiness review, not a new controller
experiment or implementation of the requested hand corrections.

Your description translates to **relaxed, gathered non-playing fingers kept near
the action, carried by the hand and arm, without obstructing striking/holding
fingers**. It does not mean clenching a fist or forcing every finger to curl at
all times. Legitimate chord spans, preparation and thumb-under passages must
remain possible.

## Project and goals

- Active task workspace: `/home/frosty40/h3`; controller/research repository:
  `/home/frosty40/h3/rig_realism`, branch `rig-realism-20261010`, checkpoint
  `e260fc4` at initial inspection. During the review, concurrent project work
  advanced HEAD to `f544969` (source-action/pedal evidence) and added a physical
  key-plan protocol. The tested source hashes did not change. Pre-existing
  key-action/score work was preserved; this audit neither committed it nor
  implemented the newly proposed physical key plan.
- Foundation: H3 multi-performer music-video generation, with isolated audio
  stems and per-performer latent action zones (`README.md`). The current hand
  realism work adds deterministic piano/drummer motion and physical audits.
- Deliver the complete, original-timing piano performance and accompanying
  drummer as a connected, believable performance, not only attractive snapshots.
- Preserve every original attack and account explicitly for key release, audible
  sustain, estimated pedal state and physical support. Do not alter music to make
  the geometry easier or assume transcription offsets uniquely measure key-off.
- Plausible fingering, coordinated arm-carried reaches, wrist alignment, relaxed
  inactive fingers and appropriate anatomy must coexist with actual skin/key
  contact, no unwanted folds/intersections, continuous clearance, and full
  body/costume and instrument action.
- Evidence consists of input/code hashes, equal-condition experiments, original
  note/action accounting, actual production-skinned meshes and visible complete
  performance review. Unit tests and prettier screenshots alone are insufficient.

Goals/status sources: [lab notebook](NOTEBOOK.md),
[realism protocol](REALISM_20261011.md),
[continuous plan protocol](CONTINUOUS_PLAN_PROTOCOL.md), and
[score/action finding](SCORE_SEMANTICS_FINDING.md).

## Research reviewed and how it applies

1. **Fingering and sequence planning.** The local piano-form reference and hands
   research packet cover sequence-aware ergonomic fingering and reach planning.
   Current code uses a Viterbi-like path over chord assignments, span costs,
   black-key preferences, held-note reuse/crossing penalties and wrist displacement.
   These are heuristics, not proof that a selected thumb is preferable to a pinky.
   Source: `blockout/piano.py:658–757`; `lab/lit/hands_review.md`;
   `/home/frosty40/h3/results/band_site/piano_form_lecture.md`.
2. **Compact idle fingers and wrist carry.** Four matched six-second treatments
   test relaxed free-finger targets and isolated wrist translation. The assigned
   active targets are protected, but downstream solve/skin/music can still fail.
   [Protocol](COMPOSURE_PROTOCOL.md); archived `composure_20261011.json`.
3. **Wrist orientation.** Absolute-history transport and SO(3) smoothing address
   changing reference frames and angular roughness; forward-aware forearm
   direction is another factor. These are not clinical axial-twist limits and
   do not prove anatomical or collision feasibility. They remain disabled.
   [API and limitations](ORIENTATION_API.md); [protocol](ORIENTATION_PROTOCOL.md).
4. **Ownership and temporal continuity.** Persistent hand ownership and ordered
   wrist roots address hand swaps. Compile/prepare/solve once, then export exact
   render windows, rather than solve independent chunks and splice them.
   [Hand order](HAND_ORDER_PROTOCOL.md); [prepared plan API](PIANO_PLAN_API.md).
5. **Actual skin and contact.** The local skinning packet distinguishes quaternion
   and linear blend tradeoffs from guarantees of realistic, nonintersecting skin.
   The IPC packet requires feasible initial geometry and continuous trajectory
   checking; its linear nodal-path guarantee cannot simply be transferred to
   nonlinear articulated FK/skin interpolation. Proxy pad clearance is not actual
   mesh support. [Skinning notes](lit/skinning_verified_packet.md);
   [IPC notes](lit/ipc_verified_packet.md).
6. **Source actions and sustain.** MIDI CC64 and the transcription papers/code
   distinguish estimated pedal/audible sustain from actual foot/key motion.
   Read the local primary-source notes; this audit did not independently rerun
   transcription or refresh those external literature sources.
   [Source/action notes](lit/key_action_semantics.md).

## Your four observations: evidence and remaining work

### 1. Thumb used where a pinky may belong

**Not yet adjudicated note by note.** The archived 247–253 s passage contains
actual exported thumb assignments; they are saved in
[thumb_assignment_evidence.csv](../artifacts/realism/participation_audit_20261011/thumb_assignment_evidence.csv).
For example, R-hand pitch 74 at performed 249.9065896 s is assigned index 0
(thumb). This establishes the controller choice, not that it is musically wrong.
No pinky alternative was solved or validated in this readiness audit.

The comparison must preserve surrounding notes/held keys, upcoming movement,
arm/wrist geometry and actual skin clearance. A blanket thumb-to-pinky swap
would be unjustified and could introduce crossings or failed holds. Some
thumb-under motion is legitimate; unwanted non-thumb crossings are different.

### 2. Excess wrist twist on reaches

In the saved 282.9–286.9 s orientation study, maximum proper wrist angular speed
R/L changes **4.883/7.381 → 3.284/2.912 rad/s** with the bundled SO(3) factor.
The 284.8 s screenshot shows a less sharply folded wrist in some treatments.
Neither the speed change nor that still proves excessive axial twist is fixed.

All four treatments fail local musical/actual-surface nonregression. The SO(3)
treatment adds initial R skin clipping and loses a sampled active L-thumb key
support. Every treatment starts with infeasible physical skin. The combined
case looks better at one instant yet has worse original-gate coverage and
initial clipping. No orientation factor was adopted.

### 3. Finger/hand crossing

The saved ordered minute has **0 sampled wrist-root crossings** and a minimum
root gap of **97.897 mm**. The older minute has 40 crossing frames at a different
sampling rate (12 Hz versus 24 Hz); this historical comparison is not a matched
causal test. Ordered wrist roots and MCP centres do not certify collision-free
fingers or skin over time.

Music still fails: **250/283 sampled onset passes** and **45.674%** original-gate
coverage in the ordered minute. Actual finger/self/interhand surfaces and the
interpolated trajectory need separate gates. Source:
`lab/realism_results/hand_order_20261011.json`.

### 4. Extended fingers that should stay gathered

Real-pianist overhead reference images show qualitatively compact, curved idle
fingers, with motion blur and thumb occlusion limiting exact joint/finger reading.
The saved baseline-versus-combined render visibly reduces gross fanning, but
stray extended/protruding digits recur in the sampled playback frames. The fixed
view cannot certify exact finger assignments or wrist angles.

In the common inactive-middle observation set, R-hand PIP rest-deviation RMS
changes **63.001° → 8.042°**, and L **9.704° → 5.490°**, with both controls.
This is a composure diagnostic for one finger, not a physiological target or a
complete five-finger quality measure. Simultaneously, onset passes fall
**32/38 → 29/38**. Original-gate proxy coverage rises **42.516% → 50.000%**,
but actual skin and complete music remain unaccepted. Better appearance is not
permission to lose attacks. Free-control/wrist-carry flags remain off.

## Additional blockers that cannot be hidden

- Source-action ledger: **2,046 source-note entries, 2,044 scheduled actions**;
  omitted source IDs **828, 943**. Their omission occurs before physical IK.
  The newly added [physical-key-plan protocol](PHYSICAL_KEY_PLAN_PROTOCOL.md)
  identifies them as same-original-onset, same-pitch cross-track unison voices
  with differing performed jitter/velocity/releases. That does **not** imply
  two extra physical strikes should be invented. A validated explicit shared
  action must retain both source voices, timing and uncertainty; the proposed
  grouping is not yet a verified motion or exact soundtrack equivalence.
- **1,478 unique source actions are shortened** in
  the current source/action report. These release proposals require explicit
  semantics, not an assumption that every original offset is measured key-off.
  Estimated pedals are not ground truth; recovered CC events do not validate
  actual feet or acoustic equivalence.
- A single chronological local solve reduces the sampled join-speed problem:
  max joint speed **34.773 → 12.000 rad/s**, and wrist speed
  **2.278 → 0.898 m/s** for windowed versus coherent study. This also changes
  preparation/fingering/body context, so attribution is combined, not isolated.
  Music, initial skin and continuous physical clearance still fail.
- The current full-suite progress preview is **393.75 s (~6:34)**, with the
  wrist-order controller integrated only over **239.9–299.9 s**. Seven internal
  joins and archived sections remain; it is not one accepted continuous solve.
- Full body/costume, actual key/foot/force action and drummer realism remain
  unaccepted. The notebook retains twelve rejected drummer stress patterns.

## Fresh verification and delivered pictures

Command, run in the unchanged controller worktree:

```sh
cd /home/frosty40/h3/rig_realism
/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python -m unittest discover -s tests -v
```

**176 tests passed in 40.109 s; `OK`; exit 0.**
[Complete test log](../artifacts/realism/participation_audit_20261011/unit_tests.log).
This proves the current tested code contracts, not physical performance quality.
All motion/mesh numbers above come from existing frozen-run reports, not new
solves. No production controller flags or user code were changed by this audit.

- [Evidence board](../artifacts/realism/participation_audit_20261011/evidence_board.png)
- [Composure screenshots with times](../artifacts/realism/participation_audit_20261011/composure_evidence_sheet.png)
- [Orientation screenshots with times](../artifacts/realism/participation_audit_20261011/orientation_evidence_sheet.png)
- [Internal real-pianist reference](../artifacts/realism/participation_audit_20261011/real_pianist_reference.png)
- [Source/frame hashes and timestamps](../artifacts/realism/participation_audit_20261011/image_provenance.json)
- [Structured evidence summary](../artifacts/realism/participation_audit_20261011/evidence_summary.json)

Images are extracted from actual saved renders, with original panel labels
retained. They are not generated depictions of a proposed fix. Source reference
footage is internal research; no permission for public redistribution is inferred.
Frame times are nominal and sparse; no between-frame clearance proof is claimed.

## Acceptance bar and next work

1. Freeze source/action lineage, reconcile the two omitted source voices with
   explicit validated shared-unison accounting where justified, and distinguish
   audible sustain from measured/estimated key-release constraints before tuning
   the poses to fit altered music. The concurrent physical-key-plan protocol is
   a proposed experiment, not an implemented/accepted correction in this audit.
2. Review the suspicious thumb assignments with indexed score/hold context and
   labelled thumb-versus-pinky counterfactuals; keep the original source attacks.
3. For long reaches, move the hand with the arm/forearm rather than compensate
   through wrist rotation; compare orientation and feasibility, not only speed.
4. Keep inactive fingers relaxed and close to the action, preserving necessary
   preparation/held notes without converting the curl prior into a rigid fist.
5. Enforce finger/self/interhand actual-surface clearance from a feasible initial
   pose, including between sampled frames and warmup.
6. Solve a complete continuous performance, render top/front/side closeups at
   failure times and review the entire suite plus drummer. Require no musical,
   anatomical or surface regressions before adopting any improved-looking trial.

**Readiness confirmed. Perfection/full realism remains explicitly unproven.**
