"""Predeclared all-joint native repair with an active-duty-locked ablation.

All exports are diagnostic. No scene, note, key-state, arm/root, clock, hand
scale or production default is altered. Output is exclusively created; a new
trial/version is needed to change a protocol or rerun with changed inputs.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.native_joint_path import repair_native_angles
from blockout.rig.skin_contact import pose_vector
from lab.evidence_checkpoint_15 import native_joint_differences
from lab.native_relaxation_trial import rebuild
from lab.skin_action_trial import original_duties, original_releases


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def publish(path, content):
    # Serialize before creating any final filename; stage+hardlink provides
    # atomic exclusive publication and leaves no empty report on errors.
    payload = json.dumps(content, indent=2, allow_nan=False)+'\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, staging = tempfile.mkstemp(prefix='.native-report-', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(staging, path)  # Exclusive: an existing immutable result fails.
    finally:
        os.unlink(staging)


def protocol(source_path, directory):
    """Write before optimization or viewing candidate geometry; never overwrite."""
    source = json.loads(source_path.read_text())
    result = dict(schema='piano-native-angle-repair-protocol/v1', status='reported',
        source=source_path.relative_to(ROOT).as_posix(), source_sha256=sha(source_path),
        hand_scale=.7284, expected_frames=len(source['frames']),
        treatments=['active_locked', 'all_joint'], deviation_degrees=6., jerk_weight=25.,
        speed_rad_s=12., boundary_pin_frames=3, solver_iterations=300,
        primary='all_joint; active_locked is a matched ablation, not candidate selection',
        static_native_sites=[30, 42, 54, 80, 81, 82],
        transition_sites=[[80, .25], [80, .5], [80, .75], [81, .25], [81, .5], [81, .75]],
        evaluation='Full level-2 limit-surface solid penetration and both/mixed-diagonal self intersections; original ledger holds/releases with skin-derived depth; native all40 finite differences.',
        joint_budget_basis='Fixed engineering trust region, not a handbook/photo angle measurement or human comfort threshold',
        reference='Bree 1905 Figs1-3 retained fingertip/rounded posture: qualitative, not metric fitting',
        invariants=['original score/ledger and keys exact', 'physical native clock exact',
                    'wrists, roots, elbows, body and hand scale exact', 'native anatomical bounds',
                    'first/last 3 frames exactly joined to source'],
        source_code_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in
            [Path(__file__), ROOT/'blockout/rig/native_joint_path.py',
             ROOT/'blockout/rig/hand.py', ROOT/'lab/native_relaxation_trial.py',
             ROOT/'lab/skin_action_trial.py', ROOT/'lab/evidence_checkpoint_15.py']},
        continuous_time_certified=False, comfort_validated=False, performance_accepted=False,
        rig_promoted=False, default_changed=False)
    publish(directory/'PROTOCOL.json', result)
    return result


def run(source_path, directory):
    plan = protocol(source_path, directory)
    source = json.loads(source_path.read_text())
    if source.get('hand_scale') != .7284 or source.get('speed', 1.) != 1.:
        raise ValueError('Normal anatomy and unretimed physical source required')
    rigs = {side: HandRig(side) for side in ('L', 'R')}
    values = np.array([np.r_[*[pose_vector(rig, f['hands'][s])[6:]
                              for s, rig in rigs.items()]] for f in source['frames']])
    lower = np.r_[*[r.lo for r in rigs.values()]]
    upper = np.r_[*[r.hi for r in rigs.values()]]
    times = [f['t'] for f in source['frames']]
    pins = np.zeros_like(values, dtype=bool)
    pins[:plan['boundary_pin_frames']] = pins[-plan['boundary_pin_frames']:] = True
    locked = pins.copy()
    for index, f in enumerate(source['frames']):
        for offset, (s, rig) in zip((0, 20), rigs.items()):
            owners = {d['digit'] for d in original_duties(source, f, s)+original_releases(source, f, s)}
            for digit, pitch in enumerate(f['hands'][s]['assigned_keys'], 1):
                if pitch is not None:
                    owners.add(digit)
            # Unknown original ownership is pinned fail-closed, not called idle.
            if None in owners:
                locked[index, offset:offset+20] = True
            else:
                for digit in owners:
                    a, b = rig.sl[digit-1:digit+1]
                    locked[index, offset+a:offset+b] = True
    results = dict(source_metrics=native_joint_differences(source), treatments={})
    for name in plan['treatments']:
        mask = locked if name == 'active_locked' else pins
        candidate_values, solve = repair_native_angles(times, values, lower, upper, mask,
            deviation_rad=np.deg2rad(plan['deviation_degrees']), jerk_weight=plan['jerk_weight'],
            speed_rad_s=plan['speed_rad_s'], iterations=plan['solver_iterations'])
        animation = copy.deepcopy(source)
        for index, f in enumerate(animation['frames']):
            for offset, (side, rig) in zip((0, 20), rigs.items()):
                q = candidate_values[index, offset:offset+20]
                original = source['frames'][index]['hands'][side]
                if np.array_equal(q, values[index, offset:offset+20]):
                    continue  # Exact source endpoints: no FK rounding churn.
                h = rebuild(rig, original, q)
                for key in ('root', 'wrist', 'elbow', 'assigned_keys', 'activation'):
                    if h[key] != original[key]:
                        raise AssertionError(f'Invariant changed: {side}/{key}')
                f['hands'][side] = h
            for key in f:
                if key != 'hands' and f[key] != source['frames'][index][key]:
                    raise AssertionError(f'Frame field changed: {key}')
        if animation['key_action_ledger'] != source['key_action_ledger']:
            raise AssertionError('Original ownership ledger changed')
        metrics = native_joint_differences(animation)
        animation['qa_from_source_stale_after_experiment'] = animation.pop('qa', None)
        animation['experiment_provenance'] = dict(protocol=plan, treatment=name,
            note='Joint-only diagnostic; inherited source QA moved to a clearly stale field',
            original_key_states_retained=True, source_note_ownership_retained=True,
            contact_certified=False, performance_accepted=False, rig_promoted=False)
        export = directory/f'{name}.anim.json'
        publish(export, animation)
        row = dict(animation=export.relative_to(ROOT).as_posix(), animation_sha256=sha(export),
                   native_metrics=metrics, solve=solve, pinned_coordinates=int(mask.sum()))
        results['treatments'][name] = row
        print(json.dumps(dict(treatment=name, source=results['source_metrics'], candidate=metrics,
                             maximum_correction_deg=np.rad2deg(solve['maximum_correction_rad']))), flush=True)
    results.update(schema='piano-native-angle-repair-result/v1', status='reported', protocol=plan,
                   source_sha256=sha(source_path), performance_accepted=False, rig_promoted=False)
    publish(directory/'NATIVE_RESULT.json', results)
    if sha(source_path) != plan['source_sha256']:
        raise AssertionError('Source changed during experiment')
    for path, expected in plan['source_code_sha256'].items():
        if sha(ROOT/path) != expected:
            raise AssertionError('Implementing code changed during experiment')
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    run(args.source.resolve(), args.directory.resolve())
