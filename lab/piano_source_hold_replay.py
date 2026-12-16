"""Independent replay of source hold partition, capacity and refingering bound.

Intentionally imports no producer or classifier code. A direct pairwise overlap
oracle and exact midpoint scans replay all saved event cells with Fraction.
"""
import argparse
from fractions import Fraction as F
import hashlib
from itertools import combinations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def name(path):
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report_path = args.report.resolve()
    report_hash = sha(report_path)
    report = json.loads(report_path.read_text())
    for key, digest in report['input_sha256'].items():
        require(sha(ROOT / key) == digest, 'source hash mismatch: '+key)
    animation_key = next(k for k in report['input_sha256'] if k.endswith('performance.anim.json'))
    notes_key = next(k for k in report['input_sha256'] if k.endswith('notes.json'))
    animation = json.loads((ROOT / animation_key).read_text())
    notes = json.loads((ROOT / notes_key).read_text())
    start, end = F(report['clip_start']), F(report['clip_end'])
    require(start == F(animation['start']) and
            end == start + F(len(animation['frames']), animation['fps']), 'clip mismatch')
    events = {}
    for index, row in enumerate(animation['key_action_ledger']['records']):
        n = row['source']
        require(n['source_id'] == index and
                [n[k] for k in ('start', 'end', 'pitch', 'velocity', 'track')] == notes[index],
                'original source notes differ')
        require(len(row['scheduled_actions']) == 1, 'nonconstant finger')
        action = row['scheduled_actions'][0]
        require(all(action[k] == n[k] for k in ('source_id', 'start', 'end', 'pitch')), 'source altered')
        require(row['hand'] in ('L', 'R') and type(action['finger']) is int
                and 0 <= action['finger'] < 5, 'invalid hand/digit')
        a, b = F(n['start']), F(n['end'])
        require(0 <= a < b, 'invalid hold')
        if a < end and b > start:
            events[index] = dict(start=a, end=b, pitch=n['pitch'], hand=row['hand'], finger=action['finger'])
    require(len(notes) == len(animation['key_action_ledger']['records']), 'note count')
    require(report['source_notes'] == len(events), 'clip note count')
    require(report['onset_notes_in_clip'] == sum(start <= e['start'] < end for e in events.values()), 'onset count')
    require(report['incoming_source_holds'] == sum(e['start'] < start < e['end'] for e in events.values()), 'incoming count')
    endpoints = sorted({start, end} | {max(start,e['start']) for e in events.values()}
                       | {min(end,e['end']) for e in events.values()})
    require(len(report['cells']) == len(endpoints)-1, 'partition cell count')
    totals = dict(conflict=F(0), capacity=F(0), global_capacity=F(0), hand_excess=F(0), global_excess=F(0))
    perhand = {key: dict(L=F(0), R=F(0)) for key in ('conflict', 'capacity')}
    maxhand, maxglobal = dict(L=0, R=0), 0
    independent_edges = set()
    # A direct exact interval-intersection oracle independent of the sweep.
    for (sid, x), (tid, y) in combinations(events.items(), 2):
        if (x['hand'] == y['hand'] and x['finger'] == y['finger'] and x['pitch'] != y['pitch']
                and max(start,x['start'],y['start']) < min(end,x['end'],y['end'])):
            independent_edges.add((sid,tid))
    global_witness_indices, hand_witness_indices = [], []
    for index, (cell, a, b) in enumerate(zip(report['cells'], endpoints, endpoints[1:])):
        require(F(cell['start']) == a and F(cell['end']) == b, 'partition endpoint mismatch')
        mid = (a+b)/2
        active = {sid:e for sid,e in events.items() if e['start'] <= mid < e['end']}
        require(cell['active_source_ids'] == sorted(active), 'active set mismatch')
        global_keys = sorted({e['pitch'] for e in active.values()})
        require(cell['global_distinct_keys'] == global_keys, 'global key set mismatch')
        overloaded = len(global_keys) > 10
        require(cell['global_capacity_violation'] == overloaded, 'global capacity mismatch')
        maxglobal = max(maxglobal, len(global_keys))
        if overloaded:
            totals['global_capacity'] += b-a
            totals['global_excess'] += (b-a)*(len(global_keys)-10)
            global_witness_indices.append(index)
        conflicts, capacity, repeated = [], [], []
        for hand in ('L', 'R'):
            hh = {sid:e for sid,e in active.items() if e['hand'] == hand}
            pitches = sorted({e['pitch'] for e in hh.values()})
            maxhand[hand] = max(maxhand[hand],len(pitches))
            if len(pitches) > 5:
                capacity.append(dict(hand=hand,pitches=pitches,source_ids=sorted(hh)))
                perhand['capacity'][hand] += b-a
                totals['hand_excess'] += (b-a)*(len(pitches)-5)
                hand_witness_indices.append((index, hand))
            hand_conflicts = []
            for finger in range(5):
                group = {sid:e for sid,e in hh.items() if e['finger'] == finger}
                keys = sorted({e['pitch'] for e in group.values()})
                if len(keys) > 1:
                    hand_conflicts.append(dict(hand=hand,finger=finger,pitches=keys,source_ids=sorted(group)))
            if hand_conflicts:
                perhand['conflict'][hand] += b-a
                conflicts.extend(hand_conflicts)
            for pitch in pitches:
                group = sorted(sid for sid,e in hh.items() if e['pitch'] == pitch)
                if len(group)>1:
                    repeated.append(dict(hand=hand,pitch=pitch,source_ids=group))
        require(cell['finger_conflicts'] == conflicts, 'conflict witness mismatch')
        require(cell['capacity_violations'] == capacity, 'capacity witness mismatch')
        require(cell['overlapping_same_key'] == repeated, 'same-key mismatch')
        if conflicts:
            totals['conflict'] += b-a
        if capacity:
            totals['capacity'] += b-a
    require(report['conflict_edges'] == [list(e) for e in sorted(independent_edges)], 'pairwise edge mismatch')
    for key, output in [('conflict','conflict_seconds'),('capacity','capacity_violation_seconds'),
            ('global_capacity','global_capacity_violation_seconds'),('hand_excess','fixed_hand_minimum_unserved_key_seconds'),
            ('global_excess','global_minimum_unserved_key_seconds')]:
        require(totals[key] == F(report[output]), 'exact duration mismatch: '+key)
    for key, output in [('conflict','conflict_hand_seconds'),('capacity','capacity_hand_seconds')]:
        require(all(perhand[key][h] == F(report[output][h]) for h in ('L','R')), 'hand total mismatch')
    require(report['max_distinct_keys_per_hand'] == maxhand and report['max_global_distinct_keys'] == maxglobal, 'max capacity mismatch')
    require([w['cell_index'] for w in report['global_capacity_witnesses']] == global_witness_indices, 'missing global witnesses')
    require([(w['cell_index'],w['hand']) for w in report['per_hand_capacity_witnesses']] == hand_witness_indices, 'missing hand witnesses')
    # Replay minimum cover via MAXIMUM INDEPENDENT SET, not the producer's cover search.
    covered_vertices, covered_edges, minimum, subsets = set(), set(), 0, 0
    for component in report['minimum_reassignment']['components']:
        vertices = component['vertices']
        require(not (set(vertices)&covered_vertices), 'component overlaps')
        covered_vertices.update(vertices)
        local_edges = {e for e in independent_edges if e[0] in vertices or e[1] in vertices}
        require(all(a in vertices and b in vertices for a,b in local_edges), 'split graph component')
        require([list(e) for e in sorted(local_edges)] == component['edges'], 'component edge mismatch')
        covered_edges |= local_edges
        found = None
        for size in range(len(vertices),-1,-1):
            for subset in combinations(vertices,size):
                subsets += 1
                chosen=set(subset)
                if all(not (a in chosen and b in chosen) for a,b in local_edges):
                    found=size
                    break
            if found is not None:
                break
        expected=len(vertices)-found
        require(expected == component['minimum_changes'], 'minimum cover not exact')
        cover=set(component['example_changed_ids'])
        require(len(cover)==expected and cover <= set(vertices)
                and all(a in cover or b in cover for a,b in local_edges), 'invalid cover witness')
        minimum+=expected
    require(covered_edges == independent_edges, 'missing graph edges')
    require(covered_vertices == {v for e in independent_edges for v in e}, 'missing graph vertices')
    require(minimum == report['minimum_reassignment']['minimum_changed_source_ids'], 'total cover mismatch')
    # Reproduce the older 24-fps overlap count without treating it as a proof.
    sampled_conflicts=0
    missed_overload=[]
    for frame in animation['frames']:
        t=F(float(animation['start'])+frame['t'])
        active=[e for e in events.values() if e['start'] <= t < e['end']]
        if any(x['hand']==y['hand'] and x['finger']==y['finger'] and x['pitch']!=y['pitch']
               for x,y in combinations(active,2)):
            sampled_conflicts+=1
    for w in report['global_capacity_witnesses']:
        cell=report['cells'][w['cell_index']];a,b=F(cell['start']),F(cell['end'])
        indices=[i for i,f in enumerate(animation['frames']) if a<=F(float(animation['start'])+f['t'])<b]
        require(indices==w['visible_frame_indices'], 'frame observation mismatch')
        if not indices:
            missed_overload.append(w['cell_index'])
    for key,digest in report['input_sha256'].items():
        require(sha(ROOT/key)==digest, 'input drift during replay')
    require(sha(report_path)==report_hash, 'report drift during replay')
    result=dict(schema='source-hold-replay/v1',status='reported', replay_result='all_exact_checks_match',
        input_sha256={name(report_path):report_hash,name(Path(__file__).resolve()):sha(__file__)},
        classifier_imports=0,exact_event_cells_checked=len(report['cells']),
        pairwise_conflict_edges=len(independent_edges), graph_components=len(report['minimum_reassignment']['components']),
        independent_set_subsets_examined=subsets,minimum_changed_source_ids=minimum,
        sampled_conflict_frames=sampled_conflicts,global_overload_cells_missed_by_frames=missed_overload,
        exact_totals={k:str(v) for k,v in totals.items()},max_distinct_keys_per_hand=maxhand,
        max_global_distinct_keys=maxglobal,performance_accepted=False,rig_promoted=False)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x') as stream:
        json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(result,indent=2))
    print('EXACT_SOURCE_HOLD_REPLAY_MATCH; PERFORMANCE_NOT_ACCEPTED')


if __name__ == '__main__':
    main()
