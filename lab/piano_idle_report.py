"""Assemble immutable measured idle-repair evidence; never claims acceptance."""
import hashlib
import json
from pathlib import Path
from lab.piano_random_probe import ROOT

ART = ROOT/'artifacts/realism'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rows = []
    sources = {}
    for name in ('dev', 'validation', 'chopin'):
        folder = ART/f'idle_clearance_{name}_20261015_v4'
        result = json.loads((folder/'RESULT.json').read_text())
        skin = json.loads((folder/'SKIN_ALL.json').read_text())
        animation = json.loads((folder/'candidate.anim.json').read_text())
        values = {}
        for which in ('baseline', 'candidate'):
            value = result['values'][which]
            collision = json.loads((folder/f'{which}.collision.json').read_text())
            motion = value['motion']
            values[which] = dict(onsets=value['onsets'], holds=[value['holds']['contact_frames'], value['holds']['score_hold_frames']],
                native_idle_over_1mm=sum(r['native_env_mm'] > 1 for r in collision['records'] if r['assigned'] is None),
                native_assigned_over_1mm=sum(r['native_env_mm'] > 1 for r in collision['records'] if r['assigned'] is not None),
                native_over_1mm=collision['native_env_over_1mm'], capsule_over_1mm=collision['capsule_over_1mm'],
                p95_pad_jerk=motion['pad_jerk_m_s3']['p95'], max_pad_jerk=motion['pad_jerk_m_s3']['max'],
                p95_pad_acceleration=motion['pad_acceleration_m_s2']['p95'],
                p95_joint_speed_deg_s=motion['joint_speed_deg_s']['p95'],
                max_joint_speed_deg_s=motion['joint_speed_deg_s']['max'],
                reversals=motion['joint_reversals_over_2deg'], joint_steps_above_12rad_s=motion['joint_steps_above_12rad_s'],
                joint_limit_violations=value['bounds']['joint_limit_violations'],
                self_min_mm=value['separation']['self_hand_frames']['min_clearance_mm'],
                interhand_min_mm=value['separation']['interhand_frames']['min_clearance_mm'],
                surface=skin[which]['summary'])
        baseline, candidate = values['baseline'], values['candidate']
        assert all(result['identity'].values()), 'Protected coordinate changed'
        assert candidate['onsets'] == baseline['onsets'] and candidate['holds'] == baseline['holds'], 'Duty contact changed'
        for key in ('native_idle_over_1mm', 'native_over_1mm', 'capsule_over_1mm', 'p95_pad_jerk', 'max_pad_jerk', 'reversals', 'joint_steps_above_12rad_s', 'joint_limit_violations'):
            assert candidate[key] <= baseline[key] + 1e-8, (name, key)
        assert candidate['self_min_mm'] >= baseline['self_min_mm'] - 1e-6
        regression = dict(p95_joint_speed_deg_s=candidate['p95_joint_speed_deg_s']-baseline['p95_joint_speed_deg_s'],
            max_per_hand_frame_surface_depth_delta_mm=max(c['max_vertex_penetration_mm']-b['max_vertex_penetration_mm']
                for b,c in zip(skin['baseline']['records'], skin['candidate']['records'])),
            max_per_hand_frame_triangle_pair_delta=max(c['triangle_box_pairs']-b['triangle_box_pairs']
                for b,c in zip(skin['baseline']['records'], skin['candidate']['records'])))
        rows.append(dict(window=name, start=animation['start'], fps=animation['fps'], frames=len(animation['frames']),
            input=result['input'], identity=result['identity'], values=values, residual_regressions=regression,
            input_revision_note='Temporal-root experiment input, NOT default motion' if name != 'chopin' else 'Fresh default-source solve; seed 2026101507, no temporal-root intervention',
            gate='BOUNDED_IDLE_REPAIR_MEASURED_NOT_PROMOTED'))
        for file in ('RESULT.json', 'SKIN_ALL.json', 'candidate.anim.json', 'source.py'):
            sources[str((folder/file).relative_to(ROOT))] = sha(folder/file)
        assert sha(folder/'source.py') == result['sources_sha256']['lab/piano_idle_clearance.py'], 'Frozen experiment source mismatch'
    parity = json.loads((ART/'idle_clearance_dev_20261015_v4/BLENDER_PARITY_L2.json').read_text())
    assert parity['passed']
    report = dict(status='reported', experiment='pinned-assignment-native-idle-temporal-repair/v4', windows=rows,
        frozen_experiment_sources=sources,
        final_source_sha256={str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'lab/piano_idle_clearance.py', ROOT/'lab/piano_idle_skin_audit.py', ROOT/'lab/piano_idle_visual.py', Path(__file__).resolve())},
        final_source_delta='After measurements only input model/scale and frame-count guards were added; frozen numerical source retained per result directory.',
        blender_level2_parity_max_mm=max(r['maximum_error_mm'] for r in parity['records']),
        tests=dict(existing_hand_constraints='8/8 OK, before numerical temporal/surface revisions', existing_skin_translation='1/1 OK on final source workspace'),
        visual_review='UNAVAILABLE: image/video sidecar transport timeouts; actual comparison rendered, decoded, presented',
        performance_accepted=False, rig_promoted=False, naturalness_validated=False,
        exclusions=['continuous-time clearance', 'exact surface self/interhand collisions', 'fullscore naturalness', 'release join to exterior context', 'contact/penetration of assigned digits remains inherited'])
    out = ART/'piano_idle_clearance_comparison_20261015.json'
    with out.open('x') as f:
        json.dump(report, f, indent=2); f.write('\n')
    print('BOUNDED_IDLE_REPAIR_CONTRACT_PASS; NOT_PERFORMANCE_ACCEPTANCE')
    for row in rows:
        b,c=row['values']['baseline'],row['values']['candidate']
        print(row['window'], 'idle', b['native_idle_over_1mm'], c['native_idle_over_1mm'], 'jerk', b['p95_pad_jerk'],c['p95_pad_jerk'], 'residual', row['residual_regressions'])


if __name__ == '__main__':
    main()
