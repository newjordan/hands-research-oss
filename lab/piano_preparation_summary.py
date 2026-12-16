"""Fail-closed evidence summary for the 20261015 lab preparation experiments."""
import json
from pathlib import Path


def main():
    root = Path('artifacts/realism')
    load = lambda name: json.loads((root / name).read_text())
    approach = load('phase_rest_approach_20261015_correct/AUDIT/RESULT.json')
    shallow = load('phase_shallow_approach_20261015/AUDIT/RESULT.json')
    static = load('phase_rest_shallow_triangle_20261015_fixed/INDEPENDENT.json')['rows']['candidate']
    parity = load('phase_rest_approach_20261015_correct/AUDIT/BLENDER_PARITY_L2.json')
    boundary = load('phase_boundary_20261015_correct.json')['certificate']
    flags = ('sampled_hold_contact', 'sampled_self_clear', 'sampled_instrument_clear',
             'sampled_no_unintended_half_travel_keys')
    if not all(approach[k] is True for k in flags):
        raise RuntimeError('The reported hooked approach no longer satisfies its sampled gates')
    if not parity['passed'] or not static['selected_hand_static_admission']:
        raise RuntimeError('Missing independently audited geometry/parity result')
    if shallow['sampled_no_unintended_half_travel_keys'] or not boundary['continuous_predicate_incompatible']:
        raise RuntimeError('Expected falsifying result changed; review the evidence')
    summary = dict(status='reported', hooked_approach_samples=len(approach['rows']),
        hooked_peak_joint_speed_rad_s=approach['peak_joint_speed_rad_s'],
        shallow_static_admission=static['selected_hand_static_admission'],
        shallow_wrong_key_samples=[dict(time=r['score_time'],keys=r['unintended_half_travel_keys'])
                                  for r in shallow['rows'] if r['unintended_half_travel_keys']],
        renderer_max_error_mm=max(r['maximum_error_mm'] for r in parity['records']),
        incompatible_source_boundaries=boundary['inconsistent_boundaries'],
        naturalness_accepted=False, source_joins_validated=False, promoted=False)
    print('PREPARATION_EVIDENCE_CONFIRMED', json.dumps(summary,sort_keys=True))


if __name__ == '__main__':
    main()
