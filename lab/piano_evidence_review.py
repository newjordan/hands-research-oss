"""Bounded retrospective review; no native replay or classifier benchmark.

Explicit primary artifacts only. Preserve immutable earlier bundles. Structural
controls perturb a loaded receipt, never the motion or saved original files.
Run HAND_SCALE=.7284 PYTHONPATH=. <python> -m lab.piano_evidence_review --out <new-dir>.
"""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from blockout.rig.entry_evidence import validate_entry_evidence
from lab.piano_pose_slack_trial import graph_from_protocol

R = Path('artifacts/realism')
PRIMARY = {
    'supporting scope and negative evidence': [
        'piano_anticipatory_20261015_iteration27_v3/SEARCH_125.json',
        'piano_moving_arrival_20261015_iteration28_audit_v3/EVENT_DIAGNOSTIC.json',
        'piano_moving_arrival_20261015_iteration28_smoothed_audit_v1/ONSET_GUARD_AUDIT.json',
        'piano_moving_arrival_20261015_iteration28_smoothed_onset_guard_v1/RESULT.json',
        'piano_moving_arrival_20261015_iteration28_onset_reach_baseline_v1/LEAD_0.001.json',
        'piano_moving_arrival_20261015_iteration28_onset_reach_baseline_audit_v1/AUDIT.json',
        'piano_timing_region_20261015_iteration29_local_nested_v1/RESULT.json',
        'piano_timing_region_20261015_iteration29_wide_nested_v1/RESULT.json',
        'piano_timing_region_20261015_iteration29_controls_v1/SUMMARY.json',
        'piano_moving_release_20261015_iteration28_audit_v1/GRADECARD.json'],
    '16 ownership': ['piano_interval_ownership_20261015_iteration16/RESULT.json',
                     'piano_interval_contact_20261015_final/RESULT.json',
                     'piano_interval_keybed_20261015_final/RESULT.json'],
    '17 self overlap and controls': ['piano_interval_self_20261015_iteration17_final/RESULT.json',
        'piano_interval_self_20261015_iteration17_final_controls/RESULT.json',
        'piano_interval_self_20261015_iteration17_evidence/RESULT.json'],
    '18 upper surface': ['piano_interval_upper_20261015_iteration18_final/RESULT.json',
        'piano_interval_upper_20261015_iteration18_final_evidence/RESULT.json'],
    '18 offset smoothing': ['piano_pose_slack_20261015_iteration18_refine/RESULT.json',
        'piano_pose_slack_20261015_iteration18_combined_final/RESULT.json'],
    '18 endpoint anchored smoothing': ['piano_anchored_bump_20261015_iteration18_combined/RESULT.json',
        'piano_anchored_bump_20261015_iteration18_audit_final/RESULT.json'],
    '19 unintended depression': ['piano_interval_depression_20261015_iteration19_final/RESULT.json',
        'piano_interval_depression_20261015_iteration19_refined/RESULT.json',
        'piano_interval_depression_20261015_iteration19_evidence/AUDIT.json'],
    '20 anatomical thumb': ['piano_interval_thumb_20261015_iteration20_v1/RESULT.json',
        'piano_interval_thumb_20261015_iteration20_audit_v1/AUDIT.json'],
    '21 feasibility and short bundle': ['piano_thumb_feasibility_20261015_iteration21_final/RESULT.json',
        'piano_thumb_bundle_20261015_iteration21_final/RESULT.json',
        'piano_thumb_bundle_20261015_iteration21_audit_final/AUDIT.json'],
    '22 path refinements and controls': ['piano_thumb_path_20261015_iteration22_v1/RESULT.json',
        'piano_thumb_path_20261015_iteration22_final/RESULT.json',
        'piano_thumb_path_20261015_iteration22_audit/AUDIT.json',
        'piano_thumb_path_20261015_iteration22_audit/NEGATIVE_RESULT.json',
        'piano_thumb_path_20261015_iteration22_audit/STOP_RESULT.json',
        'piano_thumb_path_20261015_iteration22_audit/BUDGET_RESULT.json'],
    '23 mean value contact': ['piano_thumb_mean_20261015_iteration23_v1/RESULT.json',
        'piano_thumb_mean_20261015_iteration23_v1/RAISED_CONTACT_0.json',
        'piano_thumb_mean_20261015_iteration23_v1/RAISED_CONTACT_1.json',
        'piano_thumb_mean_20261015_iteration23_v1/FAST_RESULT.json',
        'piano_thumb_mean_20261015_iteration23_v1/BUDGET_RESULT.json'],
    '24 connected thumb entry': ['piano_thumb_entry_20261015_iteration24_v4/RESULT.json',
        'piano_thumb_entry_20261015_iteration24_v4/REPLAY.json',
        'piano_thumb_entry_20261015_iteration24_v4/INTEGRITY.json'],
    '25 optional threshold localization': ['piano_key_threshold_20261015_iteration25_v2/'+f+'.json'
        for f in ('EVENT_0.2','EVENT_0.5','EVENT_0.8','NO_EARLY_HALF','MISPLACED','BUDGET')],
    '26 rest start exclusion': ['piano_handoff_20261015_iteration26_v3/'+f+'.json'
        for f in ('REACH','LEAD_SWEEP','ENDPOINT_CERTIFICATE','RUSHED_SPLICE_KINEMATICS','INDEPENDENT','SUMMARY')],
    '27 failed anticipatory family': ['piano_anticipatory_20261015_iteration27_v3/'+f+'.json'
        for f in ('BLOCKER','SEARCH_025','SEARCH_050','SEARCH_075','SEARCH_100','SEARCH_125')],
    '27 terminal rest exclusion': ['piano_terminal_rest_20261015_iteration27_v4/'+f+'.json'
        for f in ('SUMMARY','CONTROLS','INDEPENDENT','ENVIRONMENT','REVERSE_0.030001','REVERSE_0.035000')],
    '28 slow arrival exclusion': ['piano_arrival_20261015_iteration28_v2/SUMMARY.json',
        'piano_arrival_20261015_iteration28_refined_v1/SUMMARY.json',
        'piano_arrival_20261015_iteration28_v2/INDEPENDENT.json',
        'piano_arrival_20261015_iteration28_refined_v1/INDEPENDENT.json'],
    '28 moving arrival, release and smoothing': [
        'piano_moving_arrival_20261015_iteration28_followup_v5/RESULT.json',
        'piano_moving_arrival_20261015_iteration28_audit_v3/AUDIT.json',
        'piano_moving_release_20261015_iteration28_followup_v1/RESULT.json',
        'piano_moving_release_20261015_iteration28_audit_v1/AUDIT.json',
        'piano_moving_arrival_20261015_iteration28_smoothed_v1/RESULT.json',
        'piano_moving_arrival_20261015_iteration28_smoothed_audit_v1/AUDIT.json',
        'piano_moving_arrival_20261015_iteration28_smoothed_audit_v1/SMOOTHNESS_COMPARISON.json',
        'piano_moving_arrival_20261015_iteration28_smoothed_audit_v1/GRADECARD_V2.json'],
    '29 endpoint region exclusions and pilots': [
        'piano_timing_region_20261015_iteration29_'+b+'/SUMMARY.json'
        for b in ('local_v1','full_v1','local_nested_v1','wide_nested_v1')]+[
        'piano_timing_region_20261015_iteration29_local_nested_audit_v2/AUDIT.json',
        'piano_timing_region_20261015_iteration29_wide_nested_audit_v2/AUDIT.json'],
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory():
    rows = []
    for claim, files in PRIMARY.items():
        for filename in files:
            p = R/filename
            if not p.is_file():
                rows.append(dict(claim=claim,path=str(p),status='missing_primary'))
                continue
            x = json.loads(p.read_text())
            counts = Counter()
            def walk(z):
                if isinstance(z,dict):
                    if z.get('status') in ('certified','witnessed_violation','unresolved','certified_infeasible'):
                        counts[z['status']] += 1
                    for v in z.values(): walk(v)
                elif isinstance(z,list):
                    for v in z: walk(v)
            walk(x)
            keep = ('schema','status','summary','results','totals','total_grades','evaluated_cells',
                    'jerk_reduction_fraction','native_emitter_pose_evaluations','failures',
                    'physical_note_on_certified','performance_accepted','exterior_splice_certified',
                    'nominal_proxy_horizon','checked_subgrades','continuous_certificate_leafs')
            summary = {k:x[k] for k in keep if k in x}
            rows.append(dict(claim=claim,path=str(p),sha256=sha(p),summary=summary,
                raw_nested_status_counts=dict(counts)))
    return dict(schema='piano-primary-evidence-inventory/v1',status='reported',rows=rows,
        raw_nested_status_counts_are_not_unique_grades=True,
        hashes_bind_current_bytes_not_original_verification=True,
        geometry_replayed=False,performance_accepted=False)


def controls():
    p=R/'piano_moving_arrival_20261015_iteration28_smoothed_v1'
    c=json.loads((p/'CANDIDATE.json').read_text());r=json.loads((p/'RESULT.json').read_text())
    proto=R/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json'
    g=graph_from_protocol(json.loads(proto.read_text()))
    ctx=dict(duties=[dict(source=d.source_id,pitch=d.pitch,start=d.start,end=d.end)for d in g.duties],
        attack_lead=g.spec.attack_lead,release_tail=g.spec.release_tail,
        coordinate_count=len(g.limits.lower),self_pair_count=len(g.rig._skin_pairs))
    valid=validate_entry_evidence(c,r,**ctx)
    def leaf(r):return r['segments'][0]['cells'][0]['checks'][0]['cells'][0]
    def grade(r):return r['segments'][0]['cells'][0]['checks'][0]
    changes={
        'empty_segments':lambda c,r:r.update(segments=[]),
        'missing_segment':lambda c,r:r['segments'].pop(),
        'missing_boundary':lambda c,r:r['segments'][0]['boundaries'].pop(),
        'missing_temporal_cell':lambda c,r:r['segments'][0]['cells'].pop(),
        'missing_subgrade':lambda c,r:r['segments'][0]['cells'][0]['checks'].pop(),
        'duplicate_subgrade':lambda c,r:r['segments'][0]['cells'][0]['checks'].append(deepcopy(grade(r))),
        'empty_leaf_cover':lambda c,r:grade(r).update(cells=[]),
        'truncated_leaf_cover':lambda c,r:leaf(r).update(end=.5),
        'overlapping_leaves':lambda c,r:grade(r)['cells'].append(deepcopy(leaf(r))),
        'unknown_leaf_status':lambda c,r:leaf(r).update(status='perfect'),
        'unresolved_hidden_by_parent':lambda c,r:leaf(r).update(status='unresolved'),
        'violation_hidden_by_parent':lambda c,r:leaf(r).update(status='witnessed_violation'),
        'nonfinite_leaf_edge':lambda c,r:leaf(r).update(end=float('nan')),
        'boolean_leaf_edge':lambda c,r:leaf(r).update(start=False),
        'wrong_partition_fraction':lambda c,r:grade(r).update(partition_fraction={}),
        'wrong_total_count':lambda c,r:r.update(evaluated_cells=r['evaluated_cells']+1),
        'wrong_segment_duration':lambda c,r:r['segments'][0].update(duration=.1),
        'wrong_knot_time':lambda c,r:c['times'].__setitem__(1,c['times'][1]+.0001),
        'nonfinite_knot':lambda c,r:c['coordinates'][0].__setitem__(4,float('nan')),
        'moving_wrist':lambda c,r:c['velocities'][0].__setitem__(0,.001),
        'duplicate_role':lambda c,r:c['roles'].append(deepcopy(c['roles'][0])),
        'omitted_original_role':lambda c,r:c['roles'].pop(),
        'physical_scope_promotion':lambda c,r:r.update(physical_note_on_certified=True),
        'false_scope_type_confusion':lambda c,r:r.update(physical_note_on_certified=0),
        'altered_closed_permission':lambda c,r:r['segments'][0]['boundaries'][0]['allowed'].__setitem__(0,69),
    }
    rows=[]
    for name, change in changes.items():
        cc,rr=deepcopy(c),deepcopy(r);change(cc,rr)
        try:
            validate_entry_evidence(cc,rr,**ctx)
        except ValueError as exc:
            rows.append(dict(control=name,outcome='rejected',reason=str(exc)))
        else:
            rows.append(dict(control=name,outcome='unexpected_acceptance'))
    if any(x['outcome']!='rejected'for x in rows):
        raise RuntimeError('a structural control was unexpectedly accepted')
    return dict(schema='piano-entry-evidence-controls/v1',status='reported',
        candidate_sha256=sha(p/'CANDIDATE.json'),result_sha256=sha(p/'RESULT.json'),
        gate_source_sha256=sha(Path('blockout/rig/entry_evidence.py')),
        unchanged_receipt=valid,controls=rows,rejected_controls=len(rows),
        geometry_replayed=False,motion_changed=False,performance_accepted=False)


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--out',type=Path,required=True);args=a.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    # Exclusive creation: no retrospective alteration of earlier review files.
    for name,x in (('EVIDENCE_REVIEW.json',inventory()),('STRUCTURAL_CONTROLS.json',controls())):
        with (args.out/name).open('x')as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
        print(name, 'reported',len(x.get('rows',x.get('controls',[]))))


if __name__=='__main__':main()
