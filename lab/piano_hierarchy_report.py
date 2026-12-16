"""Read matched hierarchy artifacts and emit explicit non-promotion decisions.

This is evidence aggregation, not a replacement test or an acceptance oracle.
Contact/reach uses saved native proxies; stage loss is target error, NOT key hit.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

from lab.piano_contact_hierarchy import duty_mask
from lab.piano_random_probe import ROOT, configure_draft, load_piece, piano

ART = ROOT / 'artifacts/realism'
PAIRS = [
    ('strict_timing_fresh_baseline', 0, 'hierarchy_development_20261015', 0),
    ('strict_timing_fresh_baseline', 1, 'hierarchy_development_20261015', 1),
    ('hierarchy_holdout_baseline_20261015', 0, 'hierarchy_holdout_20261015', 0),
]


def load(name, index):
    report = ART / f'{name}.json'
    row = json.loads(report.read_text())['rows'][index]
    audit = ART / f'{name}.{index}.audit.json'
    animation = ART / f'{name}.{index}.anim.json'
    return row, json.loads(audit.read_text()), json.loads(animation.read_text())


def measured(row, audit):
    return dict(onset_contact=[audit['notes']['onset_physical_contact'], audit['notes']['count']],
        source_hold_contact=[audit['overlapping_score_holds']['contact_frames'],
                             audit['overlapping_score_holds']['score_hold_frames']],
        penetration_finger_frames_over_1mm=row['penetration'], max_penetration_mm=row['max_pen_mm'],
        reach_miss=row['reach_miss'], max_reach_mm=row['max_reach_mm'],
        p95_pad_jerk_m_s3=audit['motion']['pad_jerk_m_s3']['p95'],
        max_pad_jerk_m_s3=audit['motion']['pad_jerk_m_s3']['max'],
        max_pad_acceleration_m_s2=audit['motion']['pad_acceleration_m_s2']['max'],
        max_joint_speed_deg_s=audit['motion']['joint_speed_deg_s']['max'],
        joint_reversals_over_2deg=audit['motion']['joint_reversals_over_2deg'],
        joint_steps_over_12rad_s=audit['motion']['joint_steps_above_12rad_s'],
        joint_limit_violations=audit['bounds']['joint_limit_violations'],
        min_self_clearance_mm=audit['separation']['self_hand_frames']['min_clearance_mm'],
        crossed_pairs=row['crossed'], interhand_overlap_frames=row['overlap_frames'])


def stage_loss(name, index, row):
    path = ART / f'{name}.{index}.trace.json'
    trace = json.loads(path.read_text())
    notes, options = load_piece(ROOT/'examples/piano'/row['piece'])
    plan = piano.prepare_plan(compiled_score=piano.compile_score(notes, preserve_source_holds=True),
        fps=24, start=row['start'], dur=row['duration'], physical_warmup=True, **options)
    if abs(float(plan.times[0])-trace['internal_start']) > 1e-9:
        raise ValueError('Stage/source clock mismatch')
    # The final reconciliation may emit several records for one frame; last wins.
    stages = {(r['pass_index'], r['hand'], r['j']): r for r in trace['records']}
    rows = []
    for (stage, side, j), record in stages.items():
        if stage != 2:
            continue
        refine, final = stages.get((3, side, j)), stages.get((4, side, j))
        if refine is None or final is None:
            raise ValueError('Missing paired pipeline stage')
        hand, time = plan.hands[side], float(plan.times[j])
        assigned = [None if a is None else a[0] for a in hand['act'][j]]
        if assigned != record['assigned']:
            raise ValueError('Trace duty assignment changed')
        for f in np.flatnonzero(duty_mask(hand, j, time)):
            # Counterfactual FK only: transport pass-A angles onto the subsequent
            # root/attitude, with no finger optimization. Not a performance candidate.
            rig = piano._rig(side)
            transported = np.array(record['x'])
            transported[:3], transported[3:6] = refine['root'], 0.
            _, _, points = rig.points(transported, np.array(refine['rotation']))
            pads = rig.effectors(points, rig._rots)
            rows.append(dict(hand=side, finger=int(f+1), j=j, source_time=time,
                visible=bool(row['start'] <= time < row['start']+row['duration']),
                pitch=assigned[f], pass_A_error_mm=record['target_error_mm'][f],
                root_transport_only_error_mm=float(1000*np.linalg.norm(pads[f]-record['targets'][f])),
                target_change_mm=float(1000*np.linalg.norm(np.array(refine['targets'][f])-record['targets'][f])),
                finger_refine_error_mm=refine['target_error_mm'][f],
                final_error_mm=final['target_error_mm'][f],
                wrist_change_mm=float(1000*np.linalg.norm(np.array(record['root'])-refine['root']))))
    def summarize(samples):
        lost = [r for r in samples if r['pass_A_error_mm'] <= 3 < r['finger_refine_error_mm']]
        gained = [r for r in samples if r['finger_refine_error_mm'] <= 3 < r['pass_A_error_mm']]
        return dict(duty_samples=len(samples), pass_A_under_3mm=sum(r['pass_A_error_mm'] <= 3 for r in samples),
            lost_after_wrist_smoothing_and_fixed_finger_solve=len(lost), gained=len(gained),
            worst_lost=sorted(lost, key=lambda r: r['finger_refine_error_mm']-r['pass_A_error_mm'], reverse=True)[:4])
    return dict(scope='Actual assigned source-time duties; target-error transition, not contact or isolated smoothing causality',
        includes_physical_warmup=summarize(rows), visible_only=summarize([r for r in rows if r['visible']]))


def main():
    configure_draft()
    records, sources = [], set()
    for base, bi, candidate, ci in PAIRS:
        b, ba, banim = load(base, bi)
        c, ca, canim = load(candidate, ci)
        identity = dict(source_note_sha256=b['source_note_sha256'] == c['source_note_sha256'],
            piece=b['piece'] == c['piece'], start=b['start'] == c['start'],
            duration=b['duration'] == c['duration'], controller=b['controller'] == c['controller'],
            frame_times=[f['t'] for f in banim['frames']] == [f['t'] for f in canim['frames']],
            fingering=banim['fingering'] == canim['fingering'],
            hand_model=banim['hand_model_id'] == canim['hand_model_id'],
            hand_scale=banim['hand_scale'] == canim['hand_scale'],
            solver_sources=all(b['source_files_sha256'][p] == c['source_files_sha256'][p]
                for p in ('blockout/piano.py', 'blockout/rig/hand.py')))
        if not all(identity.values()):
            raise ValueError(f'Unmatched pair: {identity}')
        bm, cm = measured(b, ba), measured(c, ca)
        regression = {k: dict(baseline=bm[k], candidate=cm[k]) for k in (
            'penetration_finger_frames_over_1mm', 'max_penetration_mm', 'reach_miss', 'max_reach_mm',
            'p95_pad_jerk_m_s3', 'max_pad_jerk_m_s3', 'max_pad_acceleration_m_s2',
            'joint_reversals_over_2deg', 'joint_steps_over_12rad_s', 'joint_limit_violations',
            'crossed_pairs', 'interhand_overlap_frames') if cm[k] > bm[k] + 1e-9}
        if cm['min_self_clearance_mm'] < bm['min_self_clearance_mm']-1e-9:
            regression['min_self_clearance_mm'] = dict(baseline=bm['min_self_clearance_mm'], candidate=cm['min_self_clearance_mm'])
        result = dict(piece=c['piece'], start=c['start'], duration=c['duration'], matched_identity=identity,
            baseline=bm, candidate=cm, regressions=regression,
            decision='REJECT_NONPROMOTION' if regression else 'NO_PROXY_REGRESSION_NOT_ACCEPTED',
            performance_accepted=False, baseline_artifact=f'{base}.{bi}', candidate_artifact=f'{candidate}.{ci}')
        if candidate == 'hierarchy_development_20261015':
            result['stage_transitions'] = stage_loss(candidate, ci, c)
            sources.add(f'{candidate}.{ci}.trace.json')
        records.append(result)
        for name, index in ((base, bi), (candidate, ci)):
            sources.update((f'{name}.json', f'{name}.{index}.audit.json', f'{name}.{index}.anim.json'))
        print(c['piece'], result['decision'], ', '.join(regression), flush=True)
    output = dict(status='reported', scope='Matched two-second native-proxy experiments, not full-song acceptance',
        records=records, performance_accepted=False, rig_promoted=False,
        sources_sha256={name: hashlib.sha256((ART/name).read_bytes()).hexdigest() for name in sorted(sources)})
    (ART/'piano_hierarchy_comparison_20261015.json').write_text(json.dumps(output, indent=2)+'\n')


if __name__ == '__main__':
    main()
