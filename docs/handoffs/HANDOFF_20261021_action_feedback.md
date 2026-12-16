# Handoff — action-state feedback and private finger lift

New iteration8 checkpoint, not full H3 acceptance. Read report
`reports/research-671292e2416696ee8cfe959cdcc8ad4f-8.md` and evidence
`results/skeleton_piano/review_20261021_action_feedback/`.

Repository `/home/frosty40/h3b_pkg`; Python `/home/frosty40/h3/mv_tools/.venv/bin/python`.
New tracked modification `blockout/action.py`; new
`h3_tools/piano_action_feedback_audit.py`, `tests/test_action_feedback.py`,
`docs/piano_action_feedback.md`. Other pre-existing dirty files untouched.

Found stale state feedback: geometry `_contacts` admitted all 20ms using batch
start key depths although physics advances each1ms. Real C19 suite slice
[1056:1240] retaining times with mesh/mass.2: original20 vs1ms 148blows each,
5 onset/off changes>100ns,21 depth records max.127travel=1.27mm. Pitch45
L1/finger1-3:v4651 on89.351 off90.846 vs90.637 (209ms). Historical played
matches old20ms. Pitch61 onset88.403->88.401 (2ms), off88.410->88.419.
PHYSICAL key-damper times, NOT WAV/H3 latency. Explicit prior harmony pedal
masks209ms witness: both release93.07011922427898; auto masks too.

Fix splits batch geometry from stepwise admission against actual key state,
integer global step clock removes partition rounding, deterministic highest
sphere-index tie is bookkeeping not physical attribution. Constant-state
_contacts compatibility retained. Lift decays when out of reach. Final actual
C19 mesh slice at1/7/20ms =>148blows1225sides EACH, EXACTLY identical all blow
fields,frame depth+force,sides timestamps across cases. Old1ms vsfixed20ms
framesidentical,0timingchanges>100ns,0ownershipchanges; not bitidentical old
floatingclock. Runtime~5.4s old3.6s on20ms,notformalbenchmark.

Independent unresolved blocker: C19frame1152 absolute87.9 L2/finger2-3:v140
pitch52 rawsurface-.0173848671m bed-.00813911527m allowedpulp.003m, private
contactlift.006245751827955246m. Input spheres unchanged; Blender pose_rig
uses savedroot/angles,no private lift =>judged fingers differfromcontrols.
SOURCE-world, NOT observed H3 penetration. Need constrainedIK pose correction,
continuous action/audio/control regeneration then H3 persistentidentity/contact/
release audit. Don't blindly move vertices or shift audio.

Final canonical_check.sh/log,verification_canonical.json:5/5targettests;
publicpath test truly rejects untouched original source via execution equality
(not missingAPI); real3way invariance; original discrepancy assertions;
private lift/pedal witness;13input/history hash preservation inclall7reports;
4source snapshots hashes. New lint passed, tracked action diffcheck. No broad
suite/Comfy rerun needed/claimed. No source edits after canonical. Failed helper
missingAPI/zeroradiusfixture/backgroundprocess/import/lint attempts retained
andreportexplains. real_before/real_canonical rawJSON>64KiB keptlocal notmanifest.

No historic media,site,Comfyqueue,GPU,reload,shellrestart touched. Existingstale
Comfy and alreadyloadedold shell warnings from iteration7still apply. Newsource
NOTretroactive repair; productionaction mismatch guardstillnecessary. Followup
possible denseFK/PCHIPgeometricdivergence and throwresponsibilityloss unclaimed.
Final manifest8 publish still must be completed if not already present; report
and 16or fewer explicitUTF8 sources<=64KiB immutable no-clobber, statusreported.
No overallacceptancebound;noLOOP_DONEunlessoperatorstops.
