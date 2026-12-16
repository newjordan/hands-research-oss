"""Audit a source-gate/physical-travel predicate before trajectory optimization.

This does NOT change musical gates or propose pedal/release permissions.  It
checks whether continuous key travel can satisfy the existing local predicates:
inside a source gate travel >= held_min, outside ALL gates for that pitch travel
< wrong_key_threshold.  A positive gap between these thresholds forces a jump at
an interior gate boundary.  This is a predicate inconsistency, not human
unplayability.  Overlapping/unison source gates are unioned per pitch.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path


def boundary_certificate(records, start, end, *, side=None, held_min=.8,
                         wrong_key_threshold=.5):
    """One-sided necessary conditions, with exact half-open source semantics.

    The returned jump is an infimum: the outside predicate is strict '<'. No
    epsilon rounding, frame sampling, pedal model or native-pose assumptions.
    Only events strictly inside the queried domain are tested.
    """
    if (not all(math.isfinite(v) for v in (start, end, held_min, wrong_key_threshold))
            or start >= end or not 0 <= wrong_key_threshold <= 1
            or not 0 <= held_min <= 1):
        raise ValueError('Finite increasing domain and normalized thresholds required')
    selected = []
    for row in records:
        if side is not None and row['hand'] != side:
            continue
        s = row['source']
        if not (math.isfinite(s['start']) and math.isfinite(s['end'])
                and s['start'] < s['end']):
            raise ValueError('Finite positive original source gate required')
        selected.append(s)
    events = sorted({s[k] for s in selected for k in ('start', 'end')
                     if start < s[k] < end})
    rows = []
    for time in events:
        pitches = sorted({int(s['pitch']) for s in selected
                          if s['start'] == time or s['end'] == time})
        for pitch in pitches:
            gates = [s for s in selected if int(s['pitch']) == pitch]
            # Limit from the left includes notes ending here; limit from the
            # right includes notes beginning here. Union handles exact abutments.
            left = any(s['start'] < time <= s['end'] for s in gates)
            right = any(s['start'] <= time < s['end'] for s in gates)
            if left == right:
                continue
            rows.append(dict(time=time, pitch=pitch, active_left=left,
                             active_at_boundary=right, active_right=right,
                             kind='onset' if right else 'release',
                             forced_depth_jump_infimum=max(0., held_min-wrong_key_threshold),
                             # Equality is also impossible at a half-open release: the left
                             # limit is >=threshold, while the value must be <threshold.
                             continuous_predicate_incompatible=(held_min > wrong_key_threshold
                                 or (left and held_min == wrong_key_threshold))))
    return dict(scope='source-gate vs continuous physical key-depth predicates only',
                domain=[start, end], side=side, held_min=held_min,
                wrong_key_threshold=wrong_key_threshold, boundaries=rows,
                inconsistent_boundaries=sum(r['continuous_predicate_incompatible'] for r in rows),
                continuous_predicate_incompatible=any(r['continuous_predicate_incompatible'] for r in rows),
                anatomical_infeasibility_claimed=False, physical_policy_changed=False)


def measure_bridge(source, first, second, start_frame, end_frame, epsilon):
    """Sample the OLD cubic bridge at exact ledger switches and either side."""
    import numpy as np
    from blockout.contact import smooth01
    from blockout.skin import Skin
    from blockout.rig.motion import interpolate_complete_frame
    from blockout.rig.skin_contact import continuous_elbow
    from lab.piano_random_probe import piano
    from lab.piano_phase_skin_refit import evaluate, duties
    from lab.short_hand_continuous_skin_repair import surface_geometry
    a, b = first['frames'][start_frame], second['frames'][end_frame]
    lo, hi = source['start']+a['t'], source['start']+b['t']
    cert = boundary_certificate(source['key_action_ledger']['records'], lo, hi, side='R')
    times = {lo, hi}
    for row in cert['boundaries']:
        times.update(t for t in (row['time']-epsilon, row['time'], row['time']+epsilon)
                     if lo <= t <= hi)
    rigs = {s:piano._rig(s) for s in a['hands']}
    skin = Skin('R', scale=source['hand_scale']); surface, distal = surface_geometry(skin)
    rows = []
    for time in sorted(times):
        u = (time-lo)/(hi-lo)
        frame = interpolate_complete_frame(a, b, smooth01(float(u)), rigs)
        frame['t'] = float(time-source['start'])
        hand = frame['hands']['R']
        hand['elbow'] = continuous_elbow(frame['body']['shoulders']['R'], hand['wrist'], hand['elbow']).tolist()
        frame['body']['elbows']['R'] = hand['elbow']
        # Use the requested source time directly: reconstructing it through a
        # relative clock can round an exact event to the wrong side.
        required = duties(source, time, 'R')
        action = evaluate(source, frame, 'R', hand, skin, surface, distal)
        expected = {p for _,p in required}
        held_ok = all(any(r['digit']==f+1 and r['pitch']==p and r['supported'] and r['depth']>=.8
                         for r in action['per_digit']) for f,p in required)
        wrong = {p:d for p,d in action['actions'].items() if int(p) not in expected and d>=.5}
        row = dict(time=time, fraction=float(u), required=[[f+1,p] for f,p in required],
                   action=action, held_ok=held_ok, unintended_half_travel_keys=wrong,
                   local_source_predicates_satisfied=held_ok and not wrong)
        print('BOUNDARY_SAMPLE', json.dumps({k:v for k,v in row.items() if k!='action'}), flush=True)
        rows.append(row)
    return dict(certificate=cert, epsilon_seconds=epsilon, rows=rows,
                all_sampled_source_predicates_satisfied=all(r['local_source_predicates_satisfied'] for r in rows),
                self_clearance_rechecked=False, full_performance_accepted=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--first', type=Path, required=True)
    p.add_argument('--second', type=Path, required=True)
    p.add_argument('--start-frame', type=int, default=16)
    p.add_argument('--end-frame', type=int, default=19)
    p.add_argument('--epsilon', type=float, default=1e-5)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if not math.isfinite(a.epsilon) or a.epsilon <= 0:
        p.error('Positive finite epsilon required')
    paths = dict(source=a.source, first=a.first, second=a.second, solver=Path(__file__))
    blobs = {k:v.read_bytes() for k,v in paths.items()}
    source, first, second = [json.loads(blobs[k]) for k in ('source','first','second')]
    for candidate in (first, second):
        for field in ('key_action_ledger','scheduled_note_events','fingering','start','fps','speed','keyboard','hand_scale'):
            if source[field] != candidate[field]:
                raise ValueError('Bridge input changed source/model identity: '+field)
    result = measure_bridge(source, first, second, a.start_frame, a.end_frame, a.epsilon)
    result.update(status='reported', input_sha256={k:hashlib.sha256(v).hexdigest() for k,v in blobs.items()},
                  promoted=False, naturalness_reviewed=False)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open('x') as f:
        json.dump(result,f,indent=2,allow_nan=False); f.write('\n')
    print('BOUNDARY_AUDIT_REPORTED', a.out, flush=True)


if __name__ == '__main__':
    main()
