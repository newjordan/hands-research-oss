"""Local inventory of iteration-12 evidence, NOT performance acceptance."""
import hashlib
import json
from pathlib import Path


def run():
    base = Path('artifacts/realism')
    source = base/'piano_clearance_preparation_20261015_all_digits'
    jerk = base/'piano_jerk_ablation_20261015_fixed_poses'
    guarded = base/'piano_jerk_continuation_20261015_guarded_v2'
    context = base/'piano_context_preparation_20261015_bounded_v2'
    def read(root, name):
        return json.loads((root/name).read_text())
    checks = []
    def check(name, condition):
        assert condition, name
        checks.append(name)
    ab, ga, ca = (read(root, 'INDEPENDENT_AUDIT.json') for root in (jerk, guarded, context))
    ar, gr, cr = (read(root, 'RESULT.json') for root in (jerk, guarded, context))
    old = read(source, 'PATCH.json')
    check('minimum-jerk poses bit-exact unchanged', read(jerk, 'PATCH.json')['coordinates'] == old['coordinates'])
    check('continuation poses bit-exact unchanged', read(guarded, 'PATCH.json')['coordinates'] == old['coordinates'])
    check('jerk normal equations independently small', ar['normal_equation_relative_residual'] < 1e-12)
    reduction = 1-ar['dimensionless_integrated_squared_jerk']/gr['original_dimensionless_integrated_squared_jerk']
    check('unconstrained jerk cost reduced >58%', reduction > .58)
    check('unconstrained internal jerk continuous to 1e-8', max(j['jump']['jerk'] for j in ab['joins']) < 1e-8)
    check('speed-and-acceleration-safe ablation is not geometry safe', max(ab['exact_polynomial_speed_utilization'],ab['exact_polynomial_acceleration_utilization'],ab['wrist_vector_speed_utilization'],ab['wrist_vector_acceleration_utilization']) < 1 and not ab['sampled_geometry_clear'])
    check('ablation position overshoot rejected independently', ab['exact_polynomial_position_margin'] < -1e-4)
    check('ablation collision sites reproduced', sum(s['native_reason_counts'].get('instrument envelope collision', 0) for s in ab['segments']) == 164)
    check('ablation held-contact loss reproduced', sum(s['native_reason_counts'].get('source hold contact', 0) for s in ab['segments']) == 33)
    check('guarded alpha in finite saved interval', gr['alpha'] == .000732421875 and gr['rejected_upper'] == .0009765625)
    check('guarded reduction <.1%', 0 < gr['relative_jerk_cost_reduction'] < .001)
    check('guarded dense native replay clear', ga['sampled_geometry_clear'] and ga['sampled_hold_clear'])
    check('clearance-only guard insufficient: position overshoot rejects', not ga['all_time_position_speed_acceleration_within_limits'] and ga['exact_polynomial_position_margin'] < -1e-10)
    check('guarded jerk jumps not hidden', max(j['jump']['jerk'] for j in ga['joins']) > 43000)
    check('guarded boundaries remain rejected', all(b['status'] == 'REJECTED' for b in ga['boundaries']))
    check('context has 3 sources and 8 shared-qva knots', len(read(context,'PATCH.json')['times']) == 8 and len(read(context,'PATCH.json')['roles']) == 3)
    check('context nonconvergence explicit', not cr['optimizer_success'] and cr['iterations'] == 12)
    check('context independently rejects geometry, hold and dynamics', not ca['sampled_geometry_clear'] and not ca['sampled_hold_clear'] and not ca['all_time_position_speed_acceleration_within_limits'])
    check('context outgoing finite family rejected', ca['boundaries'][1]['candidates'] == 101 and ca['boundaries'][1]['candidates_passing_speed_bound'] == 0)
    check('context initial boundary unverified', ca['boundaries'][0]['status'] == 'outside_frozen_domain_UNVERIFIED')
    check('partial checkpoint preserved despite callback/final iterate difference', (context/'PARTIAL.json').exists())
    for root, a in ((jerk, ab), (guarded, ga), (context, ca)):
        check(f'{root.name}: input hashes unchanged', a['original_hashes_unchanged'])
        check(f'{root.name}: independent qva reconstruction', a['endpoint_reconstruction_residual'] < 1e-7)
        check(f'{root.name}: no grace/performance claim', not a['performance_accepted'] and not a['grace_validated'] and not a['jerk_limit_declared'])
        check(f'{root.name}: no all-time geometry claim', not a['all_time_native_geometry_certified'])
    replay = read(source, 'PROXY_TIMING_INDEPENDENT_REPLAY.json')
    check('independent Hermite interpolation reproduces all roots', replay['all_roots_reproduced'] and max(r['difference_from_first_replay'] for r in replay['rows']) < 1e-10)
    second = {r['threshold']: r for r in replay['rows'] if r['source_id'] == 16}
    check('50% proxy-depth crossing >9ms early', second[.5]['onset_error_ms'] < -9.)
    check('80% proxy-depth crossing >3ms early', second[.8]['onset_error_ms'] < -3.)
    check('90% proxy-depth crossing within .1ms but uncalibrated', 0 < second[.9]['onset_error_ms'] < .1 and not replay['actual_hammer_timing_graded'])
    strict = base/'piano_jerk_continuation_20261015_position_guard_v3'
    sa, sr = read(strict,'INDEPENDENT_AUDIT.json'), read(strict,'RESULT.json')
    check('position-aware guard produces no nonzero step at this resolution', sr['alpha'] == 0 and sr['rejected_upper'] == 1/4096)
    check('position-aware guard returns bit-exact old derivatives', read(strict,'PATCH.json')['velocities'] == old['velocities'] and read(strict,'PATCH.json')['accelerations'] == old['accelerations'])
    check('zero-step independent native and dynamic checks clear, context rejected', sa['sampled_geometry_clear'] and sa['all_time_position_speed_acceleration_within_limits'] and not sa['context_accepted'])
    # Freeze explicit sources for independent replay; only current run inputs, no scans.
    for root in (jerk, guarded, context, strict):
        proto = read(root, 'PROTOCOL.json')
        for name, digest in proto['input_hashes'].items():
            p = Path(name)
            if hashlib.sha256(p.read_bytes()).hexdigest() != digest:
                p = root/'source_snapshot'/Path(name.lstrip('/'))
                assert hashlib.sha256(p.read_bytes()).hexdigest() == digest, name
            dest = root/'source_snapshot'/Path(name.lstrip('/'))
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                assert hashlib.sha256(dest.read_bytes()).hexdigest() == digest
            else:
                dest.write_bytes(p.read_bytes())
    files = [p for root in (jerk, guarded, context, strict) for p in (root/'PROTOCOL.json',root/'PATCH.json',root/'RESULT.json',root/'INDEPENDENT_AUDIT.json')]
    files += [source/'PROXY_TIMING_GRADE.json',source/'PROXY_TIMING_INDEPENDENT_REPLAY.json',Path(__file__)]
    out = dict(schema='piano-iteration12-evidence-checkpoint/v1', local_evidence_checks_satisfied=len(checks), checks=checks,
        performance_accepted=False, host_canonical_checkpoint=False, research_claim='reported',
        artifact_hashes={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    dest = base/'piano_iteration12_20261015'
    dest.mkdir(exist_ok=True)
    target = dest/'CHECKPOINT.json'
    text = json.dumps(out, indent=2)+'\n'
    if target.exists():
        assert target.read_text() == text, 'Refuse differing checkpoint overwrite'
    else:
        target.write_text(text)
    print(json.dumps(dict(local_evidence_checks_satisfied=len(checks),performance_accepted=False,checkpoint=str(target)),indent=2))


if __name__ == '__main__':
    run()
