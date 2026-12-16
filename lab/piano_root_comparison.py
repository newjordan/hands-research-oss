"""Aggregate native audits for isolated temporal-root refit; never accept a rig."""
import hashlib
import json

from lab.piano_hierarchy_report import ART, measured


def main():
    result = dict(status='reported', performance_accepted=False, rig_promoted=False, windows=[])
    sources = set()
    for scope in ('dev', 'holdout'):
        names = [f'prior_{scope}_seed-fix_20261015', f'temporal_root_{scope}_20261015']
        values = []
        for name in names:
            paths = [ART/f'{name}.json', ART/f'{name}.0.audit.json', ART/f'{name}.0.anim.json']
            report, audit, anim = [json.loads(p.read_text()) for p in paths]
            sources.update(str(p.relative_to(ART)) for p in paths)
            values.append((report['rows'][0], audit, anim))
        (b, ba, banim), (c, ca, canim) = values
        identity = dict(notes=b['source_note_sha256']==c['source_note_sha256'],
            piece=b['piece']==c['piece'], start=b['start']==c['start'], duration=b['duration']==c['duration'],
            disk_sources=b['source_files_sha256']==c['source_files_sha256'],
            controller=b['controller']==c['controller'], fingering=banim['fingering']==canim['fingering'],
            frame_times=[f['t'] for f in banim['frames']]==[f['t'] for f in canim['frames']],
            model=banim['hand_model_id']==canim['hand_model_id'], scale=banim['hand_scale']==canim['hand_scale'])
        if not all(identity.values()):
            raise ValueError(f'Unmatched temporal pair {scope}: {identity}')
        bm, cm = measured(b, ba), measured(c, ca)
        bad = {k: dict(baseline=bm[k], candidate=cm[k]) for k in (
            'penetration_finger_frames_over_1mm', 'max_penetration_mm', 'reach_miss', 'max_reach_mm',
            'p95_pad_jerk_m_s3', 'max_pad_jerk_m_s3', 'max_pad_acceleration_m_s2',
            'joint_reversals_over_2deg', 'joint_steps_over_12rad_s', 'joint_limit_violations',
            'crossed_pairs', 'interhand_overlap_frames') if cm[k] > bm[k]+1e-9}
        if cm['min_self_clearance_mm'] < bm['min_self_clearance_mm']-1e-9:
            bad['min_self_clearance_mm'] = dict(baseline=bm['min_self_clearance_mm'], candidate=cm['min_self_clearance_mm'])
        for key in ('onset_contact', 'source_hold_contact'):
            if bm[key][1] != cm[key][1]:
                raise ValueError('Duty denominator changed')
            if cm[key][0] < bm[key][0]:
                bad[key] = dict(baseline=bm[key], candidate=cm[key])
        item = dict(window=scope, piece=b['piece'], start=b['start'], duration=b['duration'],
                    identity=identity, baseline=bm, candidate=cm, regressions=bad,
                    fit=c['refit_records'], decision='REJECT_NONPROMOTION' if bad else 'NO_PROXY_REGRESSION_NOT_ACCEPTED')
        result['windows'].append(item)
        print(scope, item['decision'], json.dumps(dict(onsets=cm['onset_contact'], holds=cm['source_hold_contact'],
              penetration=cm['penetration_finger_frames_over_1mm'], jerk=cm['p95_pad_jerk_m_s3'], regressions=list(bad))), flush=True)
    result['sources_sha256'] = {p: hashlib.sha256((ART/p).read_bytes()).hexdigest() for p in sorted(sources)}
    with (ART/'piano_temporal_root_comparison_20261015.json').open('x') as f:
        json.dump(result, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
