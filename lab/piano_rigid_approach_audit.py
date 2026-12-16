"""Independent saved-pose and first-attack measurements for rigid approaches.

Does not import hand_approach or hand_continuity. Native geometry is recomputed
at proposal endpoints only. Dynamic ratios are scalar/wrist necessary bounds
and the analytical rest-to-rest quintic bound, never a grace/feasibility claim.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.hand_potential import Limits, State, Duty
from blockout.rig.piano_potential import NativeMatrix, NativeSpec
from blockout.rig_qa import key_surface


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def audit(root):
    root = Path(root)
    protocol = json.loads((root/'PROTOCOL.json').read_text())
    result = json.loads((root/'RESULT.json').read_text())
    rows = json.loads((root/'candidates.json').read_text())
    proposals = json.loads((root/'approaches.json').read_text())['proposals']
    old_root = Path(protocol['frozen_expanded'])
    old_rows = json.loads((old_root/'candidates.json').read_text())
    old_result = json.loads((old_root/'RESULT.json').read_text())
    paths = [root/n for n in ('PROTOCOL.json', 'RESULT.json', 'candidates.json', 'approaches.json',
                             'CONTINUITY.json', 'matrices.npz')]
    paths += [old_root/n for n in ('PROTOCOL.json', 'RESULT.json', 'candidates.json', 'matrices.npz')]
    paths += [Path(__file__)]
    hashes = {str(p): digest(p) for p in paths}
    if {p: digest(p) for p in protocol['input_hashes']} != protocol['input_hashes']:
        raise ValueError('Measurement inputs changed')
    if os.environ.get('HAND_SCALE') != protocol['hand_scale']:
        raise ValueError('HAND_SCALE must match')
    # Instantiate geometry without running candidate IK; same root conventions.
    graph = NativeMatrix.__new__(NativeMatrix)
    graph.piano = piano
    graph.spec = NativeSpec(**protocol['spec'])
    graph.side = protocol['side']
    graph.rig = HandRig(graph.side)
    graph.keyboard = {k['pitch']: k for k in piano.keyboard()}
    graph.frame = piano.hand_frame_from_plan(1 if graph.side == 'R' else -1, 0., 0., 0.)
    graph.rotation, _ = graph.rig.root_from_hand_frame(graph.frame, np.zeros(3))
    graph.duties = tuple(Duty(r['source_id'], r['pitch'], r['start'], r['end'])
                         for r in protocol['source_records'] if r['source_id'] in protocol['selected_source_ids'])
    graph.by_id = {d.source_id: d for d in graph.duties}
    n = len(graph.rig.lo)
    graph.limits = Limits(tuple(np.r_[[-1., -.25, -.03], graph.rig.lo]),
        tuple(np.r_[[1.5, .10, .18], graph.rig.hi]), (graph.spec.wrist_speed,)*3+(graph.spec.joint_speed,)*n,
        (graph.spec.wrist_acceleration,)*3+(graph.spec.joint_acceleration,)*n,
        graph.spec.wrist_speed, graph.spec.wrist_acceleration)
    minimum_margin = math.inf
    counts = {}
    with np.load(root/'matrices.npz', allow_pickle=False) as arrays, \
         np.load(old_root/'matrices.npz', allow_pickle=False) as old:
        for i, (before, after, ids) in enumerate(zip(old_rows, rows, result['prior_expanded_indices'])):
            if before['time'] != after['time'] or [after['states'][k] for k in ids] != before['states']:
                raise ValueError('Saved existing candidates changed')
            if not np.array_equal(old[f'unary_{i:03d}'], arrays[f'unary_{i:03d}'][ids]):
                raise ValueError('Existing unary values changed')
            if i < len(rows)-1:
                ids2 = result['prior_expanded_indices'][i+1]
                if not np.array_equal(old[f'transition_{i:03d}'], arrays[f'transition_{i:03d}'][np.ix_(ids, ids2)]):
                    raise ValueError('Existing transition values changed')
        for proposal in proposals:
            i, j, k = proposal['layer'], proposal['donor_layer'], proposal['donor_state']
            layer = rows[i]
            matches = [(m, s) for m, s in enumerate(layer['states']) if s['name'] == proposal['name']]
            if len(matches) != 1:
                raise ValueError('Proposal missing/duplicate')
            m, state = matches[0]
            donor = rows[j]['states'][k]
            q, qd = np.asarray(state['q']), np.asarray(donor['q'])
            if not np.array_equal(q[:2], qd[:2]) or not np.array_equal(q[3:], qd[3:]):
                raise ValueError('Rigid proposal changed wrist x/y or a joint')
            if state['assignments'] or any(d.start <= layer['time'] <= d.end for d in graph.duties):
                raise ValueError('Held hand was translated')
            if not 0 < q[2]-qd[2] <= .1 or abs(q[2]-qd[2]-proposal['wrist_lift']) > 1e-15:
                raise ValueError('Unexpected wrist lift')
            if abs(rows[j]['time']-layer['time']) > protocol['rigid_approach']['horizon']:
                raise ValueError('Donor outside horizon')
            _, _, pads, _, _ = graph._geometry(q)
            roles = tuple(map(tuple, proposal['contact_roles']))
            for sid, f in roles:
                if not graph.by_id[sid].start <= rows[j]['time'] <= graph.by_id[sid].end:
                    raise ValueError('Donor contact was not physical')
                margin = pads[f, 2]-key_surface(graph.keyboard[graph.by_id[sid].pitch], pads[f, 1], 0.)-proposal['hover_height']
                minimum_margin = min(minimum_margin, float(margin))
                if margin < -1e-12:
                    raise ValueError('Hover floor missed')
            reasons = graph.geometry_reasons(layer['time'], q, (), roles)
            static_pass = not reasons and np.all(q >= graph.limits.lower) and np.all(q <= graph.limits.upper)
            if bool(np.isfinite(arrays[f'unary_{i:03d}'][m])) != bool(static_pass):
                raise ValueError('Saved static gate differs from independent rerun')
            c = counts.setdefault(i, dict(layer=i, time=layer['time'], proposals=0, admitted=0))
            c['proposals'] += 1
            c['admitted'] += int(static_pass)
        # First attack: all admitted pairs, same source duty ownership rule.
        onset = min(d.start for d in graph.duties if d.start > rows[0]['time'])
        right = next(i for i, row in enumerate(rows) if row['time'] == onset)
        left = right-1
        dt = rows[right]['time']-rows[left]['time']
        records = []
        for folder, layers, costs in ((old_root, old_rows, old), (root, rows, arrays)):
            best_speed = best_quintic = None
            speed_possible = quintic_possible = total = 0
            for a, qa in enumerate(layers[left]['states']):
                if not np.isfinite(costs[f'unary_{left:03d}'][a]):
                    continue
                for b, qb in enumerate(layers[right]['states']):
                    if not np.isfinite(costs[f'unary_{right:03d}'][b]):
                        continue
                    ma, mb = dict(qa['assignments']), dict(qb['assignments'])
                    held = [d.source_id for d in graph.duties if d.start <= layers[left]['time'] and d.end >= layers[right]['time']]
                    if any(sid not in ma or sid not in mb or ma[sid] != mb[sid] for sid in held):
                        continue
                    delta = np.asarray(qb['q'])-np.asarray(qa['q'])
                    scalar_speed = np.abs(delta)/np.asarray(graph.limits.speed)/dt
                    wrist_speed = np.linalg.norm(delta[:3])/graph.spec.wrist_speed/dt
                    speed = float(max(np.max(scalar_speed), wrist_speed))
                    quintic = float(max(1.875*speed,
                        np.sqrt(np.max((10/math.sqrt(3))*np.abs(delta)/np.asarray(graph.limits.acceleration)))/dt,
                        math.sqrt((10/math.sqrt(3))*np.linalg.norm(delta[:3])/graph.spec.wrist_acceleration)/dt))
                    witness = dict(left_state=a, right_state=b, left_name=qa['name'], right_name=qb['name'],
                                   delta=delta.tolist(), speed_ratio=speed, quintic_duration_ratio=quintic)
                    if best_speed is None or speed < best_speed['speed_ratio']:
                        best_speed = witness
                    if best_quintic is None or quintic < best_quintic['quintic_duration_ratio']:
                        best_quintic = witness
                    total += 1
                    speed_possible += int(speed <= 1+64*np.finfo(float).eps)
                    quintic_possible += int(quintic <= 1+64*np.finfo(float).eps)
            records.append(dict(directory=str(folder), boundary=[left, right], onset=onset, duration=dt,
                eligible_pairs=total, speed_possible_pairs=speed_possible, quintic_possible_pairs=quintic_possible,
                best_speed=best_speed, best_quintic=best_quintic))
        answer = dict(schema='independent-rigid-approach-audit/v1', input_hashes=hashes,
            existing_candidates_and_costs_reproduced=True, rigid_invariants_reproduced=True,
            native_static_masks_reproduced=True, no_held_hand_translated=True,
            checked_proposals=len(proposals), minimum_hover_margin=minimum_margin if proposals else None,
            counts_by_layer=list(counts.values()), first_attack_comparison=records,
            original_dead_layer=old_result['dead_layer'], expanded_dead_layer=result['dead_layer'],
            no_limits_or_source_change=True, continuous_geometry_certified=False,
            performance_accepted=False)
    if {p: digest(p) for p in hashes} != hashes:
        raise ValueError('Audit inputs changed')
    return answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--measured', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Output must not exist')
    result = audit(args.measured)
    with args.out.open('x') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps(result, indent=2, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()
