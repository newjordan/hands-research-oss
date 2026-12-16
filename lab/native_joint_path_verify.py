"""Reconstruct exported native constraints/metrics and reconcile scoped evidence.

This is a local research consistency check, NOT a human-comfort, full collision
or full-song acceptance test. The playing verdict is separately emitted FAIL.
No expensive surface audit is re-run or altered here.
"""
import argparse
import json
import os
from pathlib import Path
import sys

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import pose_vector
from blockout.rig.motion import interpolate_complete_frame
from lab.skin_action_trial import original_duties, original_releases
from lab.native_joint_path_trial import publish, sha

OUT = ROOT/'artifacts/realism/native_joint_path_20261013'
SNAPSHOTS = ROOT/'lab/references/native_joint_path_20261013/snapshots'


def verify():
    checks, pins_verified, file_pairs = [], [], []
    def require(condition, name):
        if not bool(condition):
            raise AssertionError(name)
        checks.append(name)
    def close(a, b, name):
        require(np.allclose(a, b, atol=1e-7, rtol=1e-9), name)
    def load(path):
        return json.loads(path.read_text())
    rigs = {side: HandRig(side) for side in ('L', 'R')}
    def angles(animation):
        return np.array([np.r_[*[pose_vector(rig, f['hands'][side])[6:]
            for side, rig in rigs.items()]] for f in animation['frames']])
    def measured(animation, coordinates):
        times = np.array([f['t'] for f in animation['frames']])
        dt = float(np.diff(times).mean())
        require(np.allclose(np.diff(times), dt, atol=1e-12), 'uniform exact source clock')
        return {key: dict(maximum_absolute=float(np.max(abs(np.diff(coordinates, n=order, axis=0)/dt**order))),
                    rms_over_channels_and_time=float(np.sqrt(np.mean((np.diff(coordinates, n=order, axis=0)/dt**order)**2))))
                for order, key in [(1, 'velocity_rad_s'), (2, 'acceleration_rad_s2'), (3, 'jerk_rad_s3')]}
    def metric_matches(reconstructed, stored, name):
        for derivative, values in reconstructed.items():
            for key, value in values.items():
                close(value, stored[derivative][key], name+'/'+derivative+'/'+key)
    def reconcile_audit(path, protocol, source, animation):
        result = load(path)
        source_digest = (result['source_sha256'] if 'source_sha256' in result else
                         result['inputs'][protocol['source']])
        require(source_digest == sha(ROOT/protocol['source']), path.name+' frozen source')
        if 'animation_sha256' in result:
            animation_path = ROOT/protocol['source'] if result['treatment'] == 'source' else path.with_name(result['treatment']+'.anim.json')
            require(result['animation_sha256'] == sha(animation_path), path.name+' frozen candidate')
        if 'treatment' in result:
            sites = [(i, 0., s) for i in protocol['static_native_sites'] for s in rigs]+[(i, f, s) for i, f in protocol['transition_sites'] for s in rigs]
            require([(r['frame'], r['fraction'], r['side']) for r in result['records']] == sites, path.name+' exact predeclared sites')
        duties = []
        for index, row in enumerate(result['records']):
            i, fraction = row['frame'], row['fraction']
            f = (animation['frames'][i] if fraction == 0 else
                 interpolate_complete_frame(*animation['frames'][i:i+2], fraction, rigs))
            original = [('held', d) for d in original_duties(source, f, row['side'])]+[
                        ('release', d) for d in original_releases(source, f, row['side'])]
            require(len(original) == len(row['obligations']), path.name+f' row{index} original eligibility')
            for (role, expected), actual in zip(original, row['obligations']):
                require(actual['role'] == role and all(actual[k] == v for k, v in expected.items()),
                        path.name+f' row{index} duty fields')
                if expected['digit'] is not None:
                    agree = abs(actual['command_depth']-actual['independent_skin_depth']) <= .001
                    require(agree == actual['command_matches_skin'], path.name+f' row{index} key agreement')
                    require(actual['command_depth'] >= 0 and actual['independent_skin_depth'] >= 0,
                            path.name+f' row{index} depths nonnegative')
                    fulfilled = (actual['assigned'] and actual['supported_both'] and actual['independent_skin_depth'] >= .9
                        if role == 'held' else actual['command_depth'] <= .1 and actual['independent_skin_depth'] <= .1
                        and actual['action_reason'] in ('outside finite exposed top', 'released', 'rest contact', 'skin-derived contact'))
                    require(bool(fulfilled and agree) == actual['fulfilled'], path.name+f' row{index} verdict')
                duties.append(actual)
            geometry = bool(row['instrument']['instrument_clear'] and row['self_intersections'] == 0
                            and row['degenerate_triangles'] == 0)
            require(row['geometry_clear'] == geometry, path.name+f' row{index} geometry verdict')
            require(row['eligible'] == bool(original), path.name+f' row{index} empty eligibility')
            require(row['sampled_action_clear'] == bool(original and geometry and all(d['fulfilled'] for d in row['obligations'])),
                    path.name+f' row{index} combined verdict')
        rows = result['records']
        totals = dict(samples=len(rows), geometry_clear=sum(r['geometry_clear'] for r in rows),
            eligible_samples=sum(r['eligible'] for r in rows), combined_eligible_clear=sum(r['sampled_action_clear'] for r in rows),
            hold_pass=sum(d['role']=='held' and d['fulfilled'] for d in duties), hold_count=sum(d['role']=='held' for d in duties),
            release_pass=sum(d['role']=='release' and d['fulfilled'] for d in duties), release_count=sum(d['role']=='release' for d in duties),
            maximum_instrument_penetration_mm=max(r['instrument']['maximum_penetration_mm'] for r in rows),
            maximum_self_intersections=max(r['self_intersections'] for r in rows),
            total_self_intersections=sum(r['self_intersections'] for r in rows))
        require(totals == result['summary'], path.name+' reconstructed summary')
        require(result['performance_accepted'] is False and result['rig_promoted'] is False,
                path.name+' no promotion')
        return result

    measurements = {}
    for version in ('clementi_v1', 'burgmuller_v1'):
        p = OUT/version
        protocol, native = load(p/'PROTOCOL.json'), load(p/'NATIVE_RESULT.json')
        require(protocol == native['protocol'], version+' exact frozen protocol')
        require((protocol['deviation_degrees'], protocol['jerk_weight'], protocol['speed_rad_s'], protocol['boundary_pin_frames']) ==
                (6., 25., 12., 3), version+' no transfer tuning')
        for relative, expected in protocol['source_code_sha256'].items():
            preserved = SNAPSHOTS/relative
            # Frozen preexisting machinery has not changed; newly authored source
            # additionally has an exact trial-time snapshot.
            path = preserved if preserved.exists() else ROOT/relative
            require(sha(path) == expected, version+' source implementation '+relative)
            file_pairs.append(dict(path=path.relative_to(ROOT).as_posix(), sha256=expected))
        source_path = ROOT/protocol['source']
        source, q = load(source_path), None
        require(sha(source_path) == protocol['source_sha256'], version+' immutable source')
        require(source['hand_scale'] == .7284 and source['speed'] == 1., version+' normal scale/native clock')
        q = angles(source)
        baseline = measured(source, q)
        metric_matches(baseline, native['source_metrics'], version+' independently reconstructed source derivatives')
        lower, upper = np.r_[*[r.lo for r in rigs.values()]], np.r_[*[r.hi for r in rigs.values()]]
        mask = np.zeros_like(q, dtype=bool); mask[:3] = mask[-3:] = True
        locked = mask.copy()
        for i, frame in enumerate(source['frames']):
            for offset, (side, rig) in zip((0, 20), rigs.items()):
                owners = {d['digit'] for d in original_duties(source, frame, side)+original_releases(source, frame, side)}
                owners.update(d for d, pitch in enumerate(frame['hands'][side]['assigned_keys'], 1) if pitch is not None)
                if None in owners:
                    locked[i, offset:offset+20] = True
                else:
                    for digit in owners:
                        a, b = rig.sl[digit-1:digit+1]; locked[i, offset+a:offset+b] = True
        candidate_angles, candidate = None, None
        treatment_metrics = {}
        for treatment in ('active_locked', 'all_joint'):
            path = p/(treatment+'.anim.json')
            animation = load(path); c = angles(animation)
            info = native['treatments'][treatment]
            require(sha(path) == info['animation_sha256'], version+'/'+treatment+' immutable candidate')
            require(np.isfinite(c).all(), version+'/'+treatment+' finite coordinates')
            require(np.all(c >= lower-1e-8) and np.all(c <= upper+1e-8), version+'/'+treatment+' anatomical box')
            require(np.max(abs(c-q)) <= np.deg2rad(6.)+1e-8, version+'/'+treatment+' six-degree trust region')
            use_mask = locked if treatment == 'active_locked' else mask
            require(np.array_equal(c[use_mask], q[use_mask]), version+'/'+treatment+' exact duty/endpoint pins')
            require(int(use_mask.sum()) == info['pinned_coordinates'], version+'/'+treatment+' pin count')
            pins_verified.append(int(use_mask.sum()))
            metrics = measured(animation, c)
            metric_matches(metrics, info['native_metrics'], version+'/'+treatment+' independent native derivatives')
            require(metrics['velocity_rad_s']['maximum_absolute'] <= 12.+1e-7, version+'/'+treatment+' angular speed')
            source_objective = 25*np.sum(np.diff(q, n=3, axis=0)**2)
            candidate_objective = np.sum((c-q)**2)+25*np.sum(np.diff(c, n=3, axis=0)**2)
            require(candidate_objective <= source_objective+1e-7, version+'/'+treatment+' reconstructed full objective')
            close(np.sum(np.diff(c, n=3, axis=0)**2), info['solve']['candidate_jerk_energy_rad2_frame6'], version+'/'+treatment+' jerk energy')
            require(len(info['solve']['solves']) == 40 and all(r['success'] for r in info['solve']['solves']), version+'/'+treatment+' reported convergence')
            allowed = {'qa', 'qa_from_source_stale_after_experiment', 'experiment_provenance', 'frames'}
            require(all(source.get(key) == animation.get(key) for key in set(source)|set(animation) if key not in allowed),
                    version+'/'+treatment+' immutable nonpose top-level state')
            require('qa' not in animation and animation['qa_from_source_stale_after_experiment'] == source['qa'],
                    version+'/'+treatment+' stale QA never candidate verdict')
            for i, (original, frame) in enumerate(zip(source['frames'], animation['frames'])):
                require(all(original[k] == frame[k] for k in original if k != 'hands'), version+'/'+treatment+f' frame{i} clock/context/keys')
                for side in rigs:
                    require(all(original['hands'][side][k] == frame['hands'][side][k] for k in original['hands'][side]
                                if k not in ('angles', 'fingers', 'pads')), version+'/'+treatment+f' frame{i} {side} root/arm/owners')
            treatment_metrics[treatment] = metrics
            if treatment == 'all_joint':
                candidate_angles, candidate = c, animation
        certificate = load(p/'ENDPOINT_CERTIFICATE_v2.json')
        require(certificate['source_sha256'] == sha(source_path) and certificate['candidate_sha256'] == sha(p/'all_joint.anim.json'),
                version+' certificate exact inputs')
        budget = np.deg2rad(6.)
        a, b = np.maximum(lower, q-budget), np.minimum(upper, q+budget)
        a[:3] = b[:3] = q[:3]; a[-3:] = b[-3:] = q[-3:]
        dt = source['frames'][1]['t']-source['frames'][0]['t']
        # Reconstruct every interval row directly rather than importing the
        # certificate producer's matrix or accepting its named witness.
        for witness in certificate['witnesses']:
            order = witness['order']; D = np.diff(np.eye(len(q)), n=order, axis=0)
            pos, neg = np.maximum(D, 0), np.minimum(D, 0)
            low, high = pos@a+neg@b, pos@b+neg@a
            bounds = np.maximum(np.maximum(low, -high), 0)/dt**order
            row, channel = np.unravel_index(np.argmax(bounds), bounds.shape)
            close(np.max(bounds), witness['lower_bound_native_derivative'], version+f' D{order} independent all-row certificate')
            close((D@candidate_angles)[row, channel]/dt**order, witness['candidate_native_derivative'], version+f' D{order} actual witness')
            close([low[row, channel], high[row, channel]], witness['interval_rad_frame_units'], version+f' D{order} interval')
            require(bool(abs(abs((D@candidate_angles)[row, channel]/dt**order)-bounds[row, channel]) < 1e-5) == witness['candidate_attains_bound'],
                    version+f' D{order} attains only as declared')
        audited = {}
        for treatment in ('source', 'all_joint')+ (('active_locked',) if version == 'clementi_v1' else ()):
            animation = source if treatment == 'source' else load(p/(treatment+'.anim.json'))
            audited[treatment] = reconcile_audit(p/(treatment+'.audit.json'), protocol, source, animation)
        require(audited['source']['summary']['geometry_clear'] == 0 and audited['all_joint']['summary']['geometry_clear'] == 0,
                version+' source and candidate sampled geometry fail')
        require(audited['all_joint']['summary']['hold_pass'] == 0, version+' no eligible hold passed')
        if version == 'clementi_v1':
            actual = reconcile_audit(p/'actual_blender.audit.json', protocol, source, candidate)
            require(actual['summary']['samples'] == 4 and actual['summary']['hold_count'] == 2,
                    'Blender witness scope four hands/sites and two holds')
            for relative, expected in actual['inputs'].items():
                require(sha(ROOT/relative) == expected, 'Blender exact source '+relative)
            parity = load(p/'blender_level2.json')
            require(parity['passed'] is True and parity['validation'] == 'complete' and len(parity['records']) == 2,
                    'Blender parity completed, not playing accepted')
            require(all(r['maximum_error_mm'] < .01 for r in parity['records']), 'Blender surface parity distances')
            require(audited['source']['summary']['release_pass'] == 7 and audited['all_joint']['summary']['release_pass'] == 6,
                    'Clementi lost one original release')
        else:
            require(audited['all_joint']['summary']['maximum_instrument_penetration_mm'] > 2*audited['source']['summary']['maximum_instrument_penetration_mm'],
                    'Burgmuller penetration more than doubles despite smoother joints')
        measurements[version] = dict(source_native=baseline, treatment_native=treatment_metrics,
            audits={t: a['summary'] for t, a in audited.items()}, native_pins_verified=True,
            sampled_playing_verdict='FAIL', whole_path_performance_verdict='NOT_ASSESSED')

    draw = load(OUT/'challenge36.json')
    require(draw['candidate_index'] == 36 and draw['seed'] == 20261012 and draw['song']['id'] == 'burgmuller_op100_2'
            and draw['start'] == 22.2039 and draw['duration_seconds'] == 3.5, 'unchanged seeded unseen draw, no redraw')
    require(sha(ROOT/draw['song']['midi']) == draw['song']['midi_sha256'], 'Burgmuller frozen original MIDI')
    for manifest_path in (OUT/'INPUT_HASHES_v1.json', OUT/'VISUALS_v2.json'):
        manifest = load(manifest_path)
        mappings = [manifest['paths']] if 'paths' in manifest else [manifest['source_inputs'], manifest['outputs']]
        for mapping in mappings:
            for relative, expected in mapping.items():
                # Live old implementing source was updated only to make future
                # JSON publication atomic. Audit/solver behavior is unchanged;
                # trial-time snapshot, not drifted live text, is the evidence.
                path = ROOT/relative
                if relative == 'lab/native_joint_path_trial.py' and sha(path) != expected:
                    path = SNAPSHOTS/relative
                require(sha(path) == expected, 'immutable manifest pair '+relative)
                file_pairs.append(dict(path=path.relative_to(ROOT).as_posix(), sha256=expected))
    require((OUT/'clementi_v1/ENDPOINT_CERTIFICATE.json').stat().st_size == 0,
            'failed empty certificate retained explicitly, excluded from result')
    result = dict(schema='native-joint-research-evidence-check/v1', status='reported',
        checked_evidence_count=len(checks), immutable_pair_count=len(file_pairs),
        exact_pin_coordinates_checked=sum(pins_verified), checks=checks, immutable_pairs=file_pairs,
        measurements=measurements, artifact_consistency='MATCH',
        sampled_playing_verdict='FAIL', whole_path_performance_verdict='NOT_ASSESSED',
        comfort_validated=False, performance_accepted=False, rig_promoted=False,
        code_sha256=sha(Path(__file__)))
    publish(OUT/'EVIDENCE_RESULT.json', result)
    print(json.dumps(dict(status='reported', consistency='MATCH', checked=len(checks),
        immutable_pairs=len(file_pairs), exact_pins=sum(pins_verified),
        sampled_playing_verdict='FAIL', whole_path_performance='NOT_ASSESSED', rig_promoted=False)))
    print('EVIDENCE_CONSISTENT; SAMPLED_PLAYING_FAIL; NO_RIG_PROMOTION')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    verify()
