"""Compile actual research evidence without promoting a performance."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.coordinated_free_trial import OUT
from lab.native_joint_path_trial import publish,sha
REPORT=ROOT/'lab/references/coordinated_contact_20261014/RESULT.md'
def main():
 paths=[OUT/n for n in ('AUDIT.json','MATERIAL_MOTION.json','POLYNOMIAL_BOUNDS.json','COMMAND_OBSTRUCTION.json','TEMPORAL_ABLATION.json','MINIMUM_SPEED_ABLATION.json','SPEED_BUDGET.json','NATIVE_INVARIANTS.json','LEDGER_INTERVAL_GUARD.json','MATERIAL_DISPLACEMENT.json','BOUNDARY_JETS.json','review/ACTUAL.json','review/CONTEXT.json','bass_scope/ACTUAL.json','bass_scope/CONTEXT.json','bass_scope/JOINT_CHANGE.json','bass_continuation/PATH_AUDIT.json','bass_continuation/SPLICE_AUDIT.json','bass_continuation/CONTACT_EVAL.json','bass_continuation/contact_eval_actual/RECEIPT.json','bass_continuation/contact_eval_actual/ACTUAL.json')]
 data={str(p.relative_to(OUT)):json.loads(p.read_text()) for p in paths};a=data['AUDIT.json'];b=data['bass_continuation/CONTACT_EVAL.json'];linear=data['bass_continuation/PATH_AUDIT.json'];act=data['bass_continuation/contact_eval_actual/ACTUAL.json']
 findings=dict(status='reported',evidence=data,input_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},rig_promoted=False,performance_accepted=False,publication_decision='Publish measured research, mini-viz and calibrated4s local-contact diagnostic plus explicitly archived Chopin/suite review edit. No perfect/natural/whole-performance claim.')
 publish(OUT/'FINDINGS.json',findings)
 text='''# Coordinated piano-hand research: skin-driven key replay repairs a missed constraint

Status: **reported local research, not natural or perfect playing acceptance**. Calibrated `.7284` geometry throughout new renders; no extra wrist roll or hand scaling. Production controller unchanged.

## Strongest new gain: original held bass, not just unclipping an idle hand

At original suite282.791667s, all-native-joint fixed-root restoration retains little finger5 on pitch44/source1666. Actual Blender left-hand crossings **48→0**, instrument penetration **.000119mm** (sub-micrometre mesh roundoff, under the unchanged10µm gate); independently inferred key depth **.939667** agrees with emitted .939653 and both finite-top supports. The source bass fails; the repaired static sample passes. Root/wrist/elbow and original ownership/time retained. Native thumb changes reach25 degrees and thumb material is NOT anchored; this is not yet the operator's preferred inward-turn gesture. Opposite-hand47 crossings remain; two-hand context gives no interhand crossing at this pose.

Six neighboring static continuation proposals also pass the solver's full audits. But connecting successful endpoints exposes an independent issue:

| Actual replay / same skin | Held + geometry passes | Geometry-clear | Max penetration |
|---|---:|---:|---:|
| Linear native poses + linear endpoint key depths |17/25|19/25|.016176mm|
| Same moving skin + key44 depth re-inferred at each time |25/25|25/25|numerical ~0mm|

Finger/root/RH geometry is identical between these two treatments. Only the original owned bass44 command changes. No key is omitted, no finger ownership reassigned, no pedal substituted, and unchanged `.9` hold / `.001` command-agreement / existing10µm geometry gates remain. Three independently exported Blender midpoints64.5/65.5/67.5, chosen because linear-depth replay failed, all pass the corrected replay; maximum actual penetration **.000243mm** stays below the unchanged10µm numerical gate. Actual mesh roundoff is reported, not hidden.

**Finding:** interpolating endpoint contact poses and endpoint hinge depths separately does not preserve unilateral moving-skin contact. The key command must follow the actual off-grid skin, not just be blended. This is a kinematic same-skin counterexample/repair, not a force-law proof.

## Fixed-command obstruction, now explicitly derived

56/57 original bass commands in the broader comparison window are below.899. Existing CPU held test requires skin_depth≥.9 AND |command−skin_depth|≤.001; therefore command≥.899 is necessary regardless of hand articulation. Actual Blender evaluator additionally requires command≥.9. Preserving these failed commands cannot become successful playing merely by improving fingers. Source-owned, independently skin-derived actuation is needed.

## Distinct C2 free-digit experiment and negative controls

Matched serialized thumb-only versus thumb+middle paths use a true degree5 joint spline, not a smooth pulse sampled into linear replay. Selected channels join source one-sided velocity/zero acceleration to <4.5e−16rad/site derivative error. Floating-point polynomial extrema remain within native anatomy; not formal interval certification or skin CCD.

Broader57-site source / thumb-C2 / coordinated-C2: geometry-clear **0/21/32**, crossing sums **1826/189/191**. Coordinated candidate creates **zero key-penetration regressions**, but2 late sites worsen self crossing (+9,+5). Original bass remains0/57 in all three because its commands/working digit were fixed.

Joint RMS jerk decreases94.99%, yet RMS speed **increases180.03%**. Material distal-centroid speed increases9.83%, jerk decreases14.16% at a different declared grid; joint C2 does not make source root/elbow or material motion C2. Not a naturalness gain. Interpolation-only ablation, all native joints retained, reduces numerical joint jerk97.60% but speed rises4.62%: jerk alone rewards representation change.

Closed-form sampled velocity-norm ablation puts the no-speed-regression shared-offset ball at radius1.556151degrees around the optimum; candidate lies40.30494degrees away. This is an exact algebraic identity on a fixed diagnostic grid, not impossibility of all coordinated trajectories. New temporal controls/material motion are needed, not further tuning a shared pulse's smoothness.

## Source connection still fails

All6 sampled external source joins fail. Direct diagnostic insertion raises20-joint RMS speed29.332→118.867deg/s and RMS jerk1.41686e6→1.79024e7deg/s³. Those are grid-dependent engineering diagnostics, not clinical limits. Restoring25 interior contacts is not a source-connected performance. Right-hand clipping, body/costume, volume/continuous collision, force, perception and full-suite transfer remain unaccepted.

## Science

New read/pinned primary source: Goebl & Palmer2013, DOI10.1371/journal.pone.0050901. Twelve skilled pianists, right-hand repeated five-finger melody7–16 tones/s. Combined joint lever efficiency associated with timing/intensity precision; participant-level timing correlation p=.070 did not reach conventional significance. See [primary science](rig_coordinated_contact_science_20261014.md) (repository: `SCIENCE.md`) and exact `PRIMARY_EXCERPTS.json`, also published as `rig_coordinated_contact_primary_20261014.json`. No human angle, wrist-roll, C2, contact or comfort threshold transferred to this left-hand held-bass animation.

## Review deliverables and honest scope

Matched actual static/entry/midpoint/exit panels, silent4× mini-motion and measured same-skin command plot. Fresh4s calibrated Chopin diagnostic renders96Hz contact evaluation before24fps display, original audio280–284s. Only original-bass64..70 repair integrated; external/RH failures labelled. Full Chopin/suite review edits prepend measured gain and fresh diagnostic to SAVED archive footage, which remains37.3% oversized and uncorrected. This is not a new corrected whole suite.

Immutable evidence and generator hashes live in artifacts/realism/coordinated_free_20261014. No acceptance flag promoted. Next: source-connected bounded20-joint/root/material trajectory with skin-driven original key actuation, retained anchors, RH and full-context no-regression. Do not count local contacts as perfect piano playing.
'''
 if REPORT.exists():raise FileExistsError(REPORT)
 REPORT.write_text(text);print('COORDINATED_CONTACT_RESEARCH_REPORT_READY')
if __name__=='__main__':main()
