"""Compare frozen original and contact-conditioned native matrix experiments.

This is an integrity/measurement audit, not a new performance gate. It consumes
completed runner outputs and never alters them. Usage from rig_realism:
  python -m lab.piano_contact_preparation_audit --baseline DIR --expanded DIR --out NEW.json
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig_qa import key_surface

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(baseline, expanded, baseline_speed):
    roots = (Path(baseline), Path(expanded))
    paths = [r/name for r in roots for name in
             ('PROTOCOL.json', 'RESULT.json', 'candidates.json', 'matrices.npz')]
    paths.append(roots[1]/'preparations.json')
    paths.append(Path(baseline_speed))
    before = {str(p): digest(p) for p in paths}
    protocols = [json.loads((r/'PROTOCOL.json').read_text()) for r in roots]
    results = [json.loads((r/'RESULT.json').read_text()) for r in roots]
    layers = [json.loads((r/'candidates.json').read_text()) for r in roots]
    speed_audit = json.loads(Path(baseline_speed).read_text())
    if Path(speed_audit['frozen_directory']).resolve() != roots[0].resolve():
        raise ValueError('Baseline speed audit refers to a different frozen graph')
    if speed_audit['source_sha256'] != protocols[0]['source_sha256']:
        raise ValueError('Baseline speed audit source differs')
    for p in paths[:4]:
        if speed_audit['input_hashes'].get(str(p)) != before[str(p)]:
            raise ValueError(f'Baseline speed audit input hash differs: {p}')
    import os
    if os.environ.get('HAND_SCALE') != protocols[1]['hand_scale']:
        raise ValueError('HAND_SCALE must match for independent lift-floor geometry audit')
    for key in ('source_sha256', 'source_records', 'selected_source_ids', 'side',
                'times', 'spec', 'budget', 'samples', 'hand_scale', 'ownership_policy',
                'geometry', 'physical_releases'):
        if protocols[0][key] != protocols[1][key]:
            raise ValueError(f'Comparison condition changed: {key}')
    intentional = {'blockout/rig/hand_potential.py', 'blockout/rig/piano_potential.py',
                   'lab/piano_potential_matrix.py'}
    changed = {p: dict(baseline=h, expanded=protocols[1]['input_hashes'].get(p))
               for p, h in protocols[0]['input_hashes'].items()
               if h != protocols[1]['input_hashes'].get(p)}
    unexpected = {p for p in changed if str(Path(p).resolve().relative_to(Path.cwd())) not in intentional}
    if unexpected:
        raise ValueError(f'Non-planner model/source inputs changed: {unexpected}')
    current = {p: digest(Path(p)) for p in protocols[1]['input_hashes']}
    if current != protocols[1]['input_hashes']:
        raise ValueError('Expanded-run implementation/model/source changed after measurement')
    for result in results:
        if not result['source_notes_unchanged'] or not result['input_hashes_unchanged']:
            raise ValueError('Runner integrity failed')
    if len(layers[0]) != len(layers[1]):
        raise ValueError('Layer count changed')
    counts = [len(l['states']) for l in layers[0]]
    for i, (old, new) in enumerate(zip(*layers)):
        if old['time'] != new['time'] or old['states'] != new['states'][:counts[i]]:
            raise ValueError(f'Original candidate prefix changed at layer {i}')
    prep = json.loads((roots[1]/'preparations.json').read_text())
    rig = HandRig(protocols[1]['side'])
    frame = piano.hand_frame_from_plan(1 if protocols[1]['side'] == 'R' else -1, 0., 0., 0.)
    rotation, _ = rig.root_from_hand_frame(frame, np.zeros(3))
    keyboard = {k['pitch']: k for k in piano.keyboard()}
    records = {r['source_id']: r for r in protocols[1]['source_records']}
    minimum_lift_margin = None
    for proposal in prep['proposals']:
        layer = layers[1][proposal['layer']]
        candidate = next(s for s in layer['states'] if s['name'] == proposal['name'])
        donor = layers[0][proposal['donor_layer']]['states'][proposal['donor_state']]
        q, qd = np.asarray(candidate['q']), np.asarray(donor['q'])
        lifted = proposal['lifted_digits']
        locked = list(range(3))
        for f in range(5):
            if f not in lifted:
                locked.extend(range(3+rig.sl[f], 3+rig.sl[f+1]))
        if not np.array_equal(q[locked], qd[locked]):
            raise ValueError('Saved proposal moved a locked wrist/digit')
        # Continuing duties must use the donor digit, not merely keep its angle.
        for sid, digit in candidate['assignments']:
            if sid in dict(donor['assignments']) and dict(donor['assignments'])[sid] != digit:
                raise ValueError('Saved proposal reassigned a continuing donor duty')
        x = np.r_[q[:3], np.zeros(3), q[3:]]
        _, _, points = rig.points(x, rotation)
        pads = np.asarray(rig.effectors(points, rig._rots))
        for f in lifted:
            duty_records = [records[sid] for sid, digit in donor['assignments'] if digit == f]
            # Release-layer roles include just-ending contacts; recover them
            # from source records and the original pose's physical contact.
            if not duty_records:
                t = layers[0][proposal['donor_layer']]['time']
                duty_records = [records[sid] for sid in protocols[1]['selected_source_ids']
                                if records[sid]['start'] <= t <= records[sid]['end']]
            # Every proposed lifted digit must clear every undeformed surface
            # under its pad, independent of whether that surface was its donor.
            from blockout.rig_qa import pad_on_key
            surfaces = [key_surface(k, pads[f, 1], 0.) for k in keyboard.values()
                        if pad_on_key(pads[f], k, keyboard)]
            if not surfaces:
                surfaces = [key_surface(keyboard[r['pitch']], pads[f, 1], 0.) for r in duty_records]
            margin = float(pads[f, 2]-max(surfaces)-proposal['hover_height'])
            minimum_lift_margin = margin if minimum_lift_margin is None else min(minimum_lift_margin, margin)
            if margin < -1e-12:
                raise ValueError('Saved proposal did not reach its physical hover floor')
    per_layer, per_boundary = [], []
    with np.load(roots[0]/'matrices.npz', allow_pickle=False) as old, \
         np.load(roots[1]/'matrices.npz', allow_pickle=False) as new:
        for i, count in enumerate(counts):
            key = f'unary_{i:03d}'
            if not np.array_equal(old[key], new[key][:count]):
                raise ValueError(f'Original unary values changed at layer {i}')
            per_layer.append(dict(layer=i, time=layers[1][i]['time'],
                original_states=count, added_states=len(new[key])-count,
                original_admitted=int(np.isfinite(old[key]).sum()),
                added_admitted=int(np.isfinite(new[key][count:]).sum())))
        for i, (a, b) in enumerate(zip(counts, counts[1:])):
            key = f'transition_{i:03d}'
            if not np.array_equal(old[key], new[key][:a, :b]):
                raise ValueError(f'Original edge values changed at boundary {i}')
            admitted = np.isfinite(new[key])
            per_boundary.append(dict(left_layer=i, right_layer=i+1,
                original_admitted=int(np.isfinite(old[key]).sum()),
                expanded_admitted=int(admitted.sum()),
                added_pose_edges_admitted=int(admitted.sum()-admitted[:a, :b].sum()),
                original_best_speed_ratio=speed_audit['reachability']['boundaries'][i]['minimum_speed_ratio'],
                expanded_best_speed_ratio=results[1]['reachability']['boundaries'][i]['minimum_speed_ratio']))
            # Minimum duration for the current rest-to-rest primitive over ALL
            # statically admitted, ownership-compatible pairs (not geometry).
            left, right = layers[1][i:i+2]
            dt = right['time']-left['time']
            spec = protocols[1]['spec']
            speed = np.array([spec['wrist_speed']]*3+[spec['joint_speed']]*len(rig.lo))
            accel = np.array([spec['wrist_acceleration']]*3+[spec['joint_acceleration']]*len(rig.lo))
            held = {sid for sid in protocols[1]['selected_source_ids']
                    if records[sid]['start'] <= left['time'] and records[sid]['end'] > right['time']}
            best_ratio, best_pair, dynamic_pairs = float('inf'), None, 0
            for aa in np.flatnonzero(np.isfinite(new[f'unary_{i:03d}'])):
                before_assign = dict(left['states'][aa]['assignments'])
                for bb in np.flatnonzero(np.isfinite(new[f'unary_{i+1:03d}'])):
                    after_assign = dict(right['states'][bb]['assignments'])
                    if any(before_assign[sid] != after_assign[sid] for sid in held):
                        continue
                    dq = np.asarray(right['states'][bb]['q'])-left['states'][aa]['q']
                    required = max(float(np.max(1.875*abs(dq)/speed)),
                        float(np.sqrt(np.max((10/np.sqrt(3))*abs(dq)/accel))),
                        float(1.875*np.linalg.norm(dq[:3])/spec['wrist_speed']),
                        float(np.sqrt((10/np.sqrt(3))*np.linalg.norm(dq[:3])/spec['wrist_acceleration'])))
                    ratio = required/dt
                    dynamic_pairs += int(ratio <= 1.)
                    if ratio < best_ratio:
                        best_ratio, best_pair = ratio, dict(left_state=int(aa), right_state=int(bb))
            per_boundary[-1].update(quintic_dynamic_possible_pairs=dynamic_pairs,
                minimum_quintic_duration_ratio=best_ratio if best_pair else None,
                best_quintic_duration_pair=best_pair)
        # Some original results predate the reachability field. Use the separate
        # saved speed audit when supplied by the caller, not fabricated numbers.
        reach = results[1]['reachability']
        pair_witnesses = []
        for i, boundary in enumerate(reach['boundaries']):
            witness = boundary.get('best_pair')
            if witness is None:
                continue

            a, b = witness['left_state'], witness['right_state']
            s, t = layers[1][i]['states'][a], layers[1][i+1]['states'][b]
            delta = np.abs(np.asarray(t['q'])-s['q'])
            dt = layers[1][i+1]['time']-layers[1][i]['time']
            spec = protocols[1]['spec']
            speed = np.r_[[spec['wrist_speed']]*3, [spec['joint_speed']]*(len(delta)-3)]
            accel = np.r_[[spec['wrist_acceleration']]*3, [spec['joint_acceleration']]*(len(delta)-3)]
            pair_witnesses.append(dict(left_layer=i, right_layer=i+1, left_state=a, right_state=b,
                left_name=s['name'], right_name=t['name'],
                speed_lower_bound=boundary['minimum_speed_ratio'],
                coordinate_quintic_speed_ratio=float(np.max(1.875*delta/dt/speed)),
                coordinate_quintic_acceleration_ratio=float(np.max(10/np.sqrt(3)*delta/dt**2/accel)),
                actually_admitted=bool(np.isfinite(new[f'transition_{i:03d}'][a, b]))))
    after = {str(p): digest(p) for p in paths}
    if before != after:
        raise ValueError('An experiment artifact changed during audit')
    return dict(schema='contact-preparation-comparison/v1',
        baseline=str(roots[0]), expanded=str(roots[1]),
        source_and_clocks_identical=True, physical_spec_and_budgets_identical=True,
        original_candidate_prefixes_identical=True, original_unary_and_edge_values_identical=True,
        locked_wrist_and_idle_digits_exact=True, continuing_donor_ownership_unchanged=True,
        minimum_independent_hover_margin_metres=minimum_lift_margin,
        preparation_requested=prep['requested'], preparation_added=prep['added'],
        original_reachability=speed_audit['reachability'],
        input_hashes=before, changed_implementation_inputs=changed,
        current_expanded_implementation_inputs_unchanged=True,
        per_layer=per_layer, per_boundary=per_boundary, local_pair_witnesses=pair_witnesses,
        expanded_status=results[1]['status'], expanded_dead_layer=results[1]['dead_layer'],
        expanded_reachability=results[1]['reachability'],
        native_geometry_rerun=True, continuous_geometry_certified=False,
        full_skin_checked=False, interhand_checked=False, arm_checked=False,
        naturalness_validated=False, performance_accepted=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--expanded', type=Path, required=True)
    parser.add_argument('--baseline-speed', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.baseline, args.expanded, args.baseline_speed)
    with args.out.open('x') as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
    print(json.dumps({k: v for k, v in result.items() if k not in ('input_hashes', 'expanded_reachability')},
                     indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
