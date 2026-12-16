"""Exact event-time necessary grades for original source finger holds.

Research-only: a one-key-per-finger contact policy, fixed source-hand labels and
one constant finger per source note. No pose, reach, pedal or sound validation.
All times are exact rational interpretations of the saved finite binary64 values.
"""
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
import math


def exact_time(value):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError('finite numeric event time required')
    return Fraction(value)


@dataclass(frozen=True)
class Hold:
    source_id: int
    start: Fraction
    end: Fraction
    pitch: int
    hand: str
    finger: int

    def __post_init__(self):
        if (type(self.source_id) is not int or self.source_id < 0
                or type(self.pitch) is not int or not 0 <= self.pitch <= 127
                or self.hand not in ('L', 'R')
                or type(self.finger) is not int or not 0 <= self.finger < 5
                or not isinstance(self.start, Fraction) or not isinstance(self.end, Fraction)
                or self.start < 0 or self.end <= self.start):
            raise ValueError('valid identity, hand, digit and positive rational hold required')

    @classmethod
    def from_record(cls, record):
        source = record['source']
        sid, pitch = source['source_id'], source['pitch']
        actions = record['scheduled_actions']
        if (type(sid) is not int or sid < 0 or type(pitch) is not int
                or not 0 <= pitch <= 127 or record['hand'] not in ('L', 'R')):
            raise ValueError('invalid source identity, MIDI pitch or hand')
        if len(actions) != 1:
            raise ValueError('exactly one constant-finger action per source required')
        action = actions[0]
        if any(action[k] != source[k] for k in ('source_id', 'pitch', 'start', 'end')):
            raise ValueError('action altered an original source identity or hold')
        finger = action['finger']
        if type(finger) is not int or not 0 <= finger < 5:
            raise ValueError('finger in 0..4 required')
        start, end = exact_time(source['start']), exact_time(source['end'])
        if start < 0 or end <= start:
            raise ValueError('positive source hold at nonnegative time required')
        return cls(sid, start, end, pitch, record['hand'], finger)


def select(holds, start, end):
    if not isinstance(start, Fraction) or not isinstance(end, Fraction) or end <= start:
        raise ValueError('increasing rational clip endpoints required')
    if any(not isinstance(h, Hold) for h in holds):
        raise ValueError('validated Hold records required')
    if len({h.source_id for h in holds}) != len(holds):
        raise ValueError('duplicate source id')
    return [h for h in holds if h.start < end and h.end > start]


def event_cells(holds, start, end):
    """Half-open cells [a,b); releases precede starts at an equal endpoint."""
    holds = select(holds, start, end)
    starts, ends = {}, {}
    for h in holds:
        starts.setdefault(max(start, h.start), []).append(h)
        ends.setdefault(min(end, h.end), []).append(h.source_id)
    times = sorted({start, end} | starts.keys() | ends.keys())
    active = {}
    for a, b in zip(times, times[1:]):
        for sid in ends.get(a, []):
            active.pop(sid, None)
        for h in starts.get(a, []):
            active[h.source_id] = h
        yield a, b, tuple(active[sid] for sid in sorted(active))


def classify(holds, start, end, fingers=None):
    """Return complete exact event partition, conflict edges and capacity witnesses.

    Distinct pitches on one finger violate the declared policy. Multiple source
    IDs for the SAME key are not counted as extra fingers; their articulation is
    separately unresolved. Five-key capacity is necessary, never sufficient.
    """
    selected = select(holds, start, end)
    if fingers is None:
        fingers = {h.source_id: h.finger for h in selected}
    if set(fingers) != {h.source_id for h in selected} or any(
            type(f) is not int or not 0 <= f < 5 for f in fingers.values()):
        raise ValueError('complete 0..4 constant-finger assignment required')
    cells, edges = [], set()
    conflict_time, capacity_time, global_capacity_time = (Fraction(0) for _ in range(3))
    conflict_hand_time = dict(L=Fraction(0), R=Fraction(0))
    capacity_hand_time = dict(L=Fraction(0), R=Fraction(0))
    max_keys = dict(L=0, R=0)
    max_global_keys = 0
    for a, b, active in event_cells(selected, start, end):
        conflicts, capacity, repeated = [], [], []
        global_keys = sorted({h.pitch for h in active})
        max_global_keys = max(max_global_keys, len(global_keys))
        global_overload = len(global_keys) > 10
        if global_overload:
            global_capacity_time += b-a
        for hand in ('L', 'R'):
            hh = [h for h in active if h.hand == hand]
            pitches = sorted({h.pitch for h in hh})
            max_keys[hand] = max(max_keys[hand], len(pitches))
            if len(pitches) > 5:
                capacity.append(dict(hand=hand, pitches=pitches,
                                     source_ids=[h.source_id for h in hh]))
                capacity_hand_time[hand] += b-a
            hand_conflict = False
            for finger in range(5):
                group = [h for h in hh if fingers[h.source_id] == finger]
                keys = sorted({h.pitch for h in group})
                if len(keys) > 1:
                    hand_conflict = True
                    conflicts.append(dict(hand=hand, finger=finger, pitches=keys,
                                          source_ids=[h.source_id for h in group]))
                    for x, y in combinations(group, 2):
                        if x.pitch != y.pitch:
                            edges.add(tuple(sorted((x.source_id, y.source_id))))
            if hand_conflict:
                conflict_hand_time[hand] += b-a
            for pitch in pitches:
                group = [h.source_id for h in hh if h.pitch == pitch]
                if len(group) > 1:
                    repeated.append(dict(hand=hand, pitch=pitch, source_ids=group))
        if conflicts:
            conflict_time += b-a
        if capacity:
            capacity_time += b-a
        cells.append(dict(start=str(a), end=str(b),
                          active_source_ids=[h.source_id for h in active],
                          finger_conflicts=conflicts, capacity_violations=capacity,
                          global_distinct_keys=global_keys,
                          global_capacity_violation=global_overload,
                          overlapping_same_key=repeated))
    return dict(schema='source-hold-ownership/v1',
                status='witnessed_violation' if conflict_time else 'necessary_gate_clear',
                source_notes=len(selected), cells=cells,
                conflict_edges=[list(e) for e in sorted(edges)],
                conflict_seconds=str(conflict_time),
                capacity_violation_seconds=str(capacity_time),
                global_capacity_violation_seconds=str(global_capacity_time),
                conflict_hand_seconds={k: str(v) for k, v in conflict_hand_time.items()},
                capacity_hand_seconds={k: str(v) for k, v in capacity_hand_time.items()},
                max_distinct_keys_per_hand=max_keys,
                max_global_distinct_keys=max_global_keys,
                performance_accepted=False,
                policy='original half-open holds, fixed hand, constant finger, one distinct key per finger; no pedal exemption')


def minimum_reassignment_bound(edges, max_component=22):
    """Exact vertex cover of OLD assignment conflicts, a necessary lower bound.

    Every old edge needs at least one changed endpoint. A minimum cover is NOT a
    valid new fingering: replacement fingers can collide, and >5-key holds may
    make any fingering impossible. Return component certificates for replay.
    Refuse rather than guess when exhaustive component enumeration is too large.
    """
    if type(max_component) is not int or not 1 <= max_component <= 24:
        raise ValueError('exhaustive component bound in 1..24 required')
    pairs = set()
    for edge in edges:
        if (len(edge) != 2 or any(type(x) is not int or x < 0 for x in edge)
                or edge[0] == edge[1]):
            raise ValueError('distinct nonnegative source id edge required')
        pairs.add(tuple(sorted(edge)))
    adj = {}
    for a, b in pairs:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    unseen = set(adj)
    components = []
    while unseen:
        pending, component = [min(unseen)], set()
        while pending:
            node = pending.pop()
            if node in component:
                continue
            component.add(node)
            pending.extend(adj[node]-component)
        unseen -= component
        vertices = sorted(component)
        if len(vertices) > max_component:
            raise ValueError('component exceeds exact lower-bound budget')
        local_edges = sorted((a, b) for a, b in pairs if a in component)
        cover = None
        searched = 0
        for size in range(len(vertices)+1):
            for candidate in combinations(vertices, size):
                searched += 1
                chosen = set(candidate)
                if all(a in chosen or b in chosen for a, b in local_edges):
                    cover = list(candidate)
                    break
            if cover is not None:
                break
        components.append(dict(vertices=vertices, edges=[list(e) for e in local_edges],
                               minimum_changes=len(cover), example_changed_ids=cover,
                               subsets_examined=searched))
    return dict(status='exact_necessary_lower_bound', components=components,
                minimum_changed_source_ids=sum(c['minimum_changes'] for c in components),
                sufficient_for_refingering=False, performance_accepted=False)
