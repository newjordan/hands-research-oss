"""Structural evidence gate for native-proxy-entry-path/v1 receipts.

This is NOT a geometry prover or trusted attestation. A consistent receipt can
still contain a faulty predicate. Reconstruct the complete query, require every
subgrade and exact normalized leaf partition, then preserve all three outcomes.
No motion is generated and no acoustic/perceptual/robustness claim is promoted.
Only standard-library dependencies, so evidence can be inspected without a GPU.
"""
from fractions import Fraction
import math
import struct


STATES = ('certified', 'witnessed_violation', 'unresolved')


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _aggregate(states):
    _require(bool(states) and all(s in STATES for s in states), 'nonempty known grades required')
    return ('witnessed_violation' if 'witnessed_violation' in states else
            'unresolved' if 'unresolved' in states else 'certified')


def _count(value):
    return type(value) is int and value > 0


def validate_entry_evidence(candidate, receipt, *, duties, attack_lead,
                            release_tail, coordinate_count, self_pair_count):
    """Validate against original graph context, not context asserted by receipt.

    duties: original source/pitch/start/end dictionaries. Pair count and coordinate
    count must come from the native rig. Caller must separately bind files,
    protocol and source hashes; this function establishes structural consistency
    only. Malformed or incomplete evidence raises ValueError, never certification.
    """
    try:
        return _validate(candidate, receipt, duties=duties, attack_lead=attack_lead,
                         release_tail=release_tail, coordinate_count=coordinate_count,
                         self_pair_count=self_pair_count)
    except (KeyError, TypeError, IndexError, OverflowError) as exc:
        raise ValueError('malformed entry evidence: ' + str(exc)) from exc


def _validate(c, r, *, duties, attack_lead, release_tail, coordinate_count, self_pair_count):
    _require(r['schema'] == 'native-proxy-entry-path/v1', 'unsupported receipt schema')
    for key in ('performance_accepted', 'physical_note_on_certified',
                'native_roundoff_certified', 'exterior_splice_certified'):
        _require(r[key] is False, 'unsupported scope promotion: ' + key)
    for key in ('performance_accepted', 'physical_note_on_certified', 'exterior_splice_certified'):
        _require(c.get(key, False) is False, 'unsupported candidate scope: ' + key)
    _require(r['c2_by_shared_knot_jets'] is True and r['contact_enclosure'] == 'mean_value',
             'unsupported continuity/enclosure contract')
    _require(type(coordinate_count) is int and coordinate_count > 3 and
             type(self_pair_count) is int and self_pair_count >= 0, 'invalid native rig context')
    _require(all(_number(t) and t >= 0 for t in (attack_lead, release_tail)),
             'invalid original permission windows')
    ts = c['times']
    _require(isinstance(ts, (list, tuple)) and len(ts) >= 2 and all(_number(t) for t in ts)
             and all(a < b and math.isfinite(b-a) for a,b in zip(ts, ts[1:])), 'invalid knot times')
    arrays = [c[k] for k in ('coordinates', 'velocities', 'accelerations')]
    for a in arrays:
        _require(len(a) == len(ts) and all(len(row) == coordinate_count and
                 all(_number(v) for v in row) for row in a), 'incomplete finite knot jets required')
    q, v, a = arrays
    root = tuple(struct.pack('!d', float(x)) for x in q[0][:3])
    _require(all(tuple(struct.pack('!d', float(x)) for x in row[:3]) == root for row in q)
             and all(x == 0 for arr in (v,a) for row in arr for x in row[:3]),
             'fixed wrist contract mismatch')
    by_id = {}
    for d in duties:
        s = d['source']
        _require(type(s) is int and s not in by_id and type(d['pitch']) is int and
                 all(_number(d[k]) for k in ('start','end')) and d['start'] < d['end'],
                 'invalid original duty context')
        _require(all(math.isfinite(t) for t in (d['start']-attack_lead,d['end']+release_tail)),
                 'nonfinite original permission edges')
        by_id[s] = d
    roles = c['roles']
    _require(bool(roles) and all(len(role) == 2 and type(role[0]) is int and
             role[0] in by_id and type(role[1]) is int and 0 <= role[1] < 5 for role in roles),
             'invalid roles')
    _require(len({s for s,f in roles}) == len(roles) and len({f for s,f in roles}) == len(roles)
             and len({by_id[s]['pitch'] for s,f in roles}) == len(roles), 'duplicate source/digit/pitch')
    _require({s for s,f in roles} == {s for s,d in by_id.items() if d['start'] <= ts[-1] and d['end'] >= ts[0]},
             'incomplete closed-horizon source coverage')
    _require(r['roles'] == roles, 'receipt role mismatch')

    def policy(l, h):
        allowed = [None] * 5
        active = []
        for s,f in roles:
            d = by_id[s]
            if d['start']-attack_lead <= l and h <= d['end']+release_tail:
                allowed[f] = d['pitch']
            if d['start'] <= l and h <= d['end']:
                active.append([s,f])
        return dict(allowed=allowed, active=active)

    def schedule(l, h):
        edges = {l,h}
        for s,f in roles:
            d = by_id[s]
            edges.update(t for t in (d['start']-attack_lead,d['start'],d['end'],d['end']+release_tail) if l < t < h)
        edges = sorted(edges)
        return dict(cells=[dict(start=x,end=y,**policy(x,y)) for x,y in zip(edges,edges[1:])],
                    boundaries=[dict(time=t,**policy(t,t)) for t in edges])

    _require(r['schedule'] == schedule(ts[0],ts[-1]), 'global duty schedule mismatch')
    totals = dict(checked_subgrades=0, continuous_certificate_leafs=0, evaluated_cells=0)

    def check(p):
        leaves = p['cells']
        _require(bool(leaves), 'empty subgrade is not evidence')
        edge = Fraction(0)
        fractions = {s:Fraction(0) for s in STATES}
        for leaf in sorted(leaves, key=lambda x:x['start']):
            l,h = leaf['start'],leaf['end']
            _require(_number(l) and _number(h) and 0 <= l < h <= 1, 'invalid normalized leaf')
            l,h = Fraction(l),Fraction(h)
            _require(l == edge, 'leaf partition gap or overlap')
            _require(leaf['status'] in STATES, 'unknown leaf grade')
            fractions[leaf['status']] += h-l
            edge = h
        _require(edge == 1, 'incomplete leaf coverage')
        state = _aggregate([x['status'] for x in leaves])
        _require(p['status'] == state, 'leaf/subgrade aggregate mismatch')
        _require(p['partition_fraction'] == {s:float(fractions[s]) for s in STATES},
                 'leaf partition fractions mismatch')
        _require(_count(p['evaluated_cells']) and p['evaluated_cells'] >= len(leaves),
                 'invalid subgrade evaluation count')
        totals['checked_subgrades'] += 1
        totals['continuous_certificate_leafs'] += len(leaves)
        totals['evaluated_cells'] += p['evaluated_cells']
        return state

    base = {f'{kind}:{f}' for kind in ('upper','bed','depression') for f in range(5)}
    base |= {f'self:{j}' for j in range(self_pair_count)}
    if any(f == 0 for s,f in roles):
        base.add('thumb')

    def geometry(item, expected):
        for k,value in expected.items():
            _require(item[k] == value, 'temporal cell or boundary policy mismatch: ' + k)
        _require(all(x is None or type(x) is int for x in item['allowed']) and
                 all(type(x) is int for role in item['active'] for x in role), 'invalid policy identity types')
        required = base | {f'{kind}:{s}:{f}' for s,f in expected['active'] for kind in ('contact','ownership')}
        checks = item['checks']
        names = [p['name'] for p in checks]
        _require(len(names) == len(set(names)) and set(names) == required, 'missing/duplicate/extra required subgrade')
        state = _aggregate([check(p) for p in checks])
        _require(item['status'] == state, 'geometry aggregate mismatch')
        _require(type(item['evaluated_cells']) is int and item['evaluated_cells'] == sum(p['evaluated_cells'] for p in checks),
                 'geometry evaluation count mismatch')
        return state

    segments = r['segments']
    _require(len(segments) == len(ts)-1, 'missing/extra polynomial segments')
    states = []
    for i,seg in enumerate(segments):
        l,h = ts[i:i+2]
        _require(type(seg['index']) is int and seg['index'] == i and seg['start'] == l and seg['end'] == h
                 and seg['duration'] == h-l, 'polynomial identity mismatch')
        expected = schedule(l,h)
        parts = []
        for kind in ('cells','boundaries'):
            _require(len(seg[kind]) == len(expected[kind]), 'missing temporal ' + kind)
            parts.extend(geometry(item,e) for item,e in zip(seg[kind],expected[kind]))
        _require(seg['kinematics']['name'] == 'kinematics', 'missing kinematics')
        parts.append(check(seg['kinematics']))
        state = _aggregate(parts)
        _require(seg['status'] == state, 'segment aggregate mismatch')
        _require(type(seg['evaluated_cells']) is int and seg['evaluated_cells'] ==
                 sum(x['evaluated_cells'] for x in seg['cells']+seg['boundaries']+[seg['kinematics']]),
                 'segment evaluation count mismatch')
        states.append(state)
    state = _aggregate(states)
    _require(r['status'] == state, 'receipt aggregate mismatch')
    _require(type(r['evaluated_cells']) is int and r['evaluated_cells'] == totals['evaluated_cells'],
             'receipt evaluation count mismatch')
    return dict(schema='entry-evidence-validation/v1', status=state, **totals,
                structural_evidence_only=True, geometry_reproved=False,
                physical_note_on_certified=False, performance_accepted=False)
