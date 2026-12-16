"""Aggregate paired prior ablations; explicit per-window non-promotion gates."""
import hashlib
import json
from pathlib import Path

from lab.piano_hierarchy_report import ART, measured

VARIANTS = ('old-seed', 'seed-fix', 'weak-prior')


def main():
    output = dict(status='reported', performance_accepted=False, rig_promoted=False,
                  scope='Two 2-second windows; source-faithful native proxies only', windows=[])
    sources = set()
    for window in ('dev', 'holdout'):
        values = {}
        for variant in VARIANTS:
            stem = f'prior_{window}_{variant}_20261015'
            row = json.loads((ART/f'{stem}.json').read_text())['rows'][0]
            audit = json.loads((ART/f'{stem}.0.audit.json').read_text())
            anim = json.loads((ART/f'{stem}.0.anim.json').read_text())
            values[variant] = (row, audit, anim)
            sources.update((f'{stem}.json', f'{stem}.0.audit.json', f'{stem}.0.anim.json'))
        baseline, ba, banim = values['old-seed']
        bm = measured(baseline, ba)
        item = dict(window=window, piece=baseline['piece'], start=baseline['start'],
                    duration=baseline['duration'], baseline=bm, candidates={})
        for variant in VARIANTS[1:]:
            row, audit, anim = values[variant]
            # This intervention intentionally changes runtime code/prior only;
            # all immutable task/model identities must remain identical.
            identity = dict(source_notes=row['source_note_sha256']==baseline['source_note_sha256'],
                piece=row['piece']==baseline['piece'], start=row['start']==baseline['start'],
                duration=row['duration']==baseline['duration'],
                solver_disk_sources=row['source_files_sha256']==baseline['source_files_sha256'],
                frame_times=[f['t'] for f in anim['frames']]==[f['t'] for f in banim['frames']],
                fingering=anim['fingering']==banim['fingering'],
                hand_model=anim['hand_model_id']==banim['hand_model_id'],
                hand_scale=anim['hand_scale']==banim['hand_scale'])
            bc, cc = dict(baseline['controller']), dict(row['controller'])
            changed = {k: dict(baseline=bc.get(k), candidate=cc.get(k))
                       for k in bc.keys() | cc.keys() if bc.get(k) != cc.get(k)}
            # Compare explicit ablation too: plan settings can omit constants.
            if variant == 'seed-fix' and changed:
                raise ValueError(f'Unexpected controller change: {changed}')
            allowed = {'FINGER_PRIOR'} if variant == 'weak-prior' else set()
            if set(changed)-allowed:
                raise ValueError(f'Unexpected controller settings: {changed}')
            if not all(identity.values()):
                raise ValueError(f'Unmatched {window}/{variant}: {identity}')
            cm = measured(row, audit)
            worse = {k: dict(baseline=bm[k], candidate=cm[k]) for k in (
                'penetration_finger_frames_over_1mm','max_penetration_mm','reach_miss','max_reach_mm',
                'p95_pad_jerk_m_s3','max_pad_jerk_m_s3','max_pad_acceleration_m_s2',
                'joint_reversals_over_2deg','joint_steps_over_12rad_s','joint_limit_violations',
                'crossed_pairs','interhand_overlap_frames') if cm[k] > bm[k]+1e-9}
            if cm['min_self_clearance_mm'] < bm['min_self_clearance_mm']-1e-9:
                worse['min_self_clearance_mm'] = dict(baseline=bm['min_self_clearance_mm'], candidate=cm['min_self_clearance_mm'])
            for key in ('onset_contact','source_hold_contact'):
                if cm[key][1] != bm[key][1]:
                    raise ValueError('Source duty denominator changed')
                if cm[key][0] < bm[key][0]:
                    worse[key] = dict(baseline=bm[key], candidate=cm[key])
            item['candidates'][variant] = dict(identity=identity, changed_controller=changed,
                measured=cm, regressions=worse, decision='REJECT_NONPROMOTION' if worse else 'NO_PROXY_REGRESSION_NOT_ACCEPTED')
            print(window, variant, json.dumps(dict(onsets=cm['onset_contact'], holds=cm['source_hold_contact'],
                  penetration=cm['penetration_finger_frames_over_1mm'], jerk=cm['p95_pad_jerk_m_s3'], regressions=list(worse))), flush=True)
        output['windows'].append(item)
    output['sources_sha256'] = {s: hashlib.sha256((ART/s).read_bytes()).hexdigest() for s in sorted(sources)}
    target = ART/'piano_prior_comparison_20261015.json'
    # This aggregate is newly named and never replaces a previous run.
    with target.open('x') as f:
        json.dump(output, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
