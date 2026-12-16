"""Frozen-candidate thumb-facing evidence, not selected motion or acceptance.

Run from repository root. Reads a saved finite candidate bank and reuses its
existing zero-end-derivative quintic primitives. No coordinates/times/roles are
optimized. Native FK replay and original geometry reasons remain separate.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import numpy as np

from blockout.rig.interval_thumb import ThumbIntervals
from lab.piano_context_preparation_audit import value
from lab.piano_interval_contact_trial import coefficients
from lab.piano_pose_slack_trial import graph_from_protocol


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def native_margin(g, pose):
    # Native implementation; no interval FK or interval trajectory evaluation.
    ch = g.rig.chains[0]
    base, pos = g.rig.bases(g.rotation, np.zeros(3))[0]
    _, rotations = ch.fk(base, pos, pose[3+g.rig.sl[0]:3+g.rig.sl[1]])
    return ch.pad_down_margin(rotations)+1e-9


def primitive(obj, a, b, h):
    z = np.zeros(len(a))
    return obj.bernstein(a, z, z, b, z, z, h)


def partition_check(r):
    cells = r['cells']
    assert cells and cells[0]['start'] == 0 and cells[-1]['end'] == 1
    assert all(a['end'] == b['start'] for a, b in zip(cells, cells[1:]))
    assert all(c['start'] < c['end'] for c in cells)
    assert sum(r['partition_fraction'].values()) == 1
    assert (r['status'] == 'certified') == all(c['status'] == 'certified' for c in cells)


def run(root, out, max_depth, max_cells):
    out.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    proto = json.loads((root/'PROTOCOL.json').read_text())
    layers = json.loads((root/'candidates.json').read_text())
    g = graph_from_protocol(proto)
    obj = ThumbIntervals(g.rig, g.rotation, g.keyboard)
    assert [l['time'] for l in layers] == proto['times']
    by_id = {r['source_id']: r for r in proto['source_records']}
    point_results, thumb = [], {}
    assertions = 0
    for i, layer in enumerate(layers):
        for j, state in enumerate(layer['states']):
            active = [(sid, f) for sid, f in state['assignments'] if f == 0
                      and by_id[sid]['start'] <= layer['time'] < by_id[sid]['end']]
            if not active:
                continue
            assert len(active) == 1
            sid = active[0][0]
            q = np.asarray(state['q'])
            native = native_margin(g, q)
            controls = primitive(obj, q, q, 1.)
            r = obj.classify(controls, max_depth=0, max_cells=1)
            partition_check(r)
            exact = obj.margin(obj.box(controls))
            assert exact is not None
            # Native float is observational, NOT required to lie in a rigorous
            # exact-real interval of width far smaller than machine epsilon.
            gap = max(0., float(exact.a)-native, native-float(exact.b))
            assert abs(native) > 1e-12
            assert r['status'] == ('certified' if native >= 0 else 'witnessed_violation')
            roles = tuple(map(tuple, state['assignments']))
            reasons = g.geometry_reasons(layer['time'], q, roles, roles)
            point_results.append(dict(layer=i, state=j, source_id=sid, native_margin=native,
                exact_interval=[str(exact.a), str(exact.b)], native_outside_exact_interval_gap=gap,
                existing_geometry_reasons=reasons, interval_result=r))
            thumb[i, j] = dict(q=q, sid=sid, margin=native)
            assertions += 5
    assert thumb, 'Thumb duty coverage must not be vacuous'
    # Existing adjacent primitives whose same source stays physically held for
    # the COMPLETE segment. No attack/release allowance is invented here.
    groups = {}
    edge_count = 0
    for i in range(len(layers)-1):
        for (ia, j), a in thumb.items():
            if ia != i:
                continue
            for (ib, k), b in thumb.items():
                if ib != i+1 or a['sid'] != b['sid']:
                    continue
                duty = by_id[a['sid']]
                if not duty['start'] <= layers[i]['time'] < layers[i+1]['time'] <= duty['end']:
                    continue
                edge_count += 1
                sign = 'safe_safe' if min(a['margin'], b['margin']) >= 0 else (
                    'fail_fail' if max(a['margin'], b['margin']) < 0 else 'mixed')
                groups.setdefault((a['sid'], sign), []).append((i, j, k))
    # Two extremal endpoint-margin pairs per duty/sign stratum, selected BEFORE
    # any interval result or interior replay. This is a bounded diagnostic set,
    # not a representative or accepted performance benchmark.
    selected = set()
    for group in groups.values():
        ordered = sorted(group, key=lambda x: (min(thumb[x[0],x[1]]['margin'],
                                                     thumb[x[0]+1,x[2]]['margin']), x))
        selected.update((ordered[0], ordered[-1]))
    edges = []
    for i, j, k in sorted(selected):
        a, b = thumb[i,j], thumb[i+1,k]
        start, end = layers[i]['time'], layers[i+1]['time']
        h = end-start
        controls = primitive(obj, a['q'], b['q'], h)
        coarse = obj.classify(controls, max_depth=0, max_cells=1)
        r = obj.classify(controls, max_depth=max_depth, max_cells=max_cells)
        partition_check(coarse)
        partition_check(r)
        z = np.zeros(len(a['q']))
        c = coefficients(a['q'], z, z, b['q'], z, z, h)
        sites = sorted(set(np.linspace(0., 1., 257).tolist()) |
            {t for cell in r['cells'] for t in (cell['start'], (cell['start']+cell['end'])/2, cell['end'])})
        values = {u: native_margin(g, value(c, u)) for u in sites}
        for cell in r['cells']:
            mid = (cell['start']+cell['end'])/2
            if cell['status'] == 'certified':
                assert min(values[u] for u in (cell['start'], mid, cell['end'])) >= 0
            elif cell['status'] == 'witnessed_violation':
                assert values[mid] < 0
            assertions += 1
        worst_u = min(values, key=values.get)
        movement = np.linalg.norm(b['q'][3:3+g.rig.sl[1]]-a['q'][3:3+g.rig.sl[1]])
        row = dict(layer=i, before_state=j, after_state=k, source_id=a['sid'],
            start=start, end=end, endpoint_margins=[a['margin'], b['margin']],
            thumb_joint_displacement_norm=float(movement), coarse=coarse, refined=r,
            native_replay_sites=len(sites), native_replay_failures=sum(v < 0 for v in values.values()),
            native_minimum_margin=values[worst_u], native_minimum_at_u=worst_u,
            native_witness_time=start+h*worst_u)
        edges.append(row)
        print('EDGE', i, j, k, r['status'], r['evaluated_cells'], 'native_min', values[worst_u], flush=True)
    assert edges and any(e['thumb_joint_displacement_norm'] > 0 for e in edges)
    # Diagnostic: wrist/other-digit changes are irrelevant to this fixed-root
    # subgrade, NOT irrelevant to the other physical gates.
    q = next(iter(thumb.values()))['q'].copy()
    c0 = primitive(obj, q, q, 1.)
    altered = q.copy()
    altered[:3] += [.02, -.01, .01]
    altered[3+g.rig.sl[1]:] += .001
    c1 = primitive(obj, altered, altered, 1.)
    assert str(obj.margin(obj.box(c0))) == str(obj.margin(obj.box(c1)))
    diagnostics = dict(translation_and_other_digit_invariance=True)
    # Empty/incomplete, NaN and malformed-budget calls must not certify.
    invalid = [([], {}), (c0, dict(max_cells=0)), (c0, dict(max_depth=-1)),
               (c0, dict(max_depth=True))]
    nan_controls = [r.copy() for r in c0]
    nan_controls[0][0] = obj.iv.mpf('nan')
    invalid.append((nan_controls, {}))
    rejected = 0
    for controls, kwargs in invalid:
        try:
            obj.classify(controls, **kwargs)
        except ValueError:
            rejected += 1
    assert rejected == len(invalid)
    diagnostics['invalid_inputs_rejected'] = rejected
    # Archive actual imported source plus every read data constant and bank.
    sources = {str(Path(m.__file__).resolve().relative_to(Path.cwd()))
        for name, m in list(sys.modules.items())
        if name.startswith(('blockout', 'lab.piano')) and getattr(m, '__file__', None)
        and Path(m.__file__).resolve().is_relative_to(Path.cwd())}
    sources.add(str(Path(__file__).resolve().relative_to(Path.cwd())))
    sources.update(str(root/n) for n in ('PROTOCOL.json', 'candidates.json'))
    sources.update(('blockout/hand_model/skeleton.json', 'blockout/hand_model/mpfb_hands.json',
        'blockout/human_ref.json', 'blockout/rig/furelise_cal.json', 'blockout/rig/composure.json',
        'blockout/rig/comfort.json'))
    sources = sorted(s for s in sources if Path(s).is_file())
    hashes = {}
    for s in sources:
        data = Path(s).read_bytes()
        hashes[s] = hashlib.sha256(data).hexdigest()
        dest = out/'sources'/s
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    assert all(digest(s) == sha == digest(out/'sources'/s) for s, sha in hashes.items())
    summary = dict(thumb_states=len(point_results),
        point_statuses=dict(Counter(r['interval_result']['status'] for r in point_results)),
        invalid_facing_with_source_contact=sum(r['native_margin'] < 0 and 'source hold contact' not in
                                              r['existing_geometry_reasons'] for r in point_results),
        invalid_facing_with_other_geometry_clear=sum(r['native_margin'] < 0 and not
                                              r['existing_geometry_reasons'] for r in point_results),
        eligible_existing_primitive_edges=edge_count, measured_edges=len(edges),
        held_thumb_source_ids=sorted({e['source_id'] for e in edges}),
        moving_edges=sum(e['thumb_joint_displacement_norm'] > 0 for e in edges),
        coarse_statuses=dict(Counter(e['coarse']['status'] for e in edges)),
        refined_statuses=dict(Counter(e['refined']['status'] for e in edges)),
        native_replay_sites=sum(e['native_replay_sites'] for e in edges),
        native_replay_failure_sites=sum(e['native_replay_failures'] for e in edges),
        maximum_point_native_exact_gap=max(r['native_outside_exact_interval_gap'] for r in point_results),
        local_evidence_assertions=assertions, archived_inputs=len(hashes))
    report = dict(schema='piano-interval-thumb-evidence/v1', root=str(root),
        policy=dict(maximum_up=-.05, actuation_allowance=1e-9, dps=obj.iv.dps),
        budget=dict(max_depth=max_depth, max_cells=max_cells), points=point_results, edges=edges,
        diagnostics=diagnostics, summary=summary, input_hashes=hashes,
        hand_scale=os.environ.get('HAND_SCALE'), elapsed=time.perf_counter()-started,
        saved_candidate_coordinates_times_roles_changed=False,
        full_physical_actuation_certified=False, performance_accepted=False)
    (out/'RESULT.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print('RESULT', json.dumps(summary), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid'))
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--max-depth', type=int, default=18)
    p.add_argument('--max-cells', type=int, default=8191)
    args = p.parse_args()
    run(args.root, args.out, args.max_depth, args.max_cells)
