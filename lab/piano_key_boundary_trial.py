"""Saved-motion rest-height acquisition and clipped-depth smoothness experiment.

Native bisection proposes brackets only. Boundary-surface interval certificates
cover the entire declared horizon; native replay is diagnostic, not admission.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from blockout.contact import key_depth, on_key
from blockout.rig.interval_key_boundary import KeyBoundaryIntervals, boundary_event, boundary_window
from lab.piano_key_threshold_trial import put
from lab.piano_key_transversality_trial import partition, sha
from lab.piano_moving_arrival_audit_v3 import bezier, casteljau
from lab.piano_pose_slack_trial import graph_from_protocol


def measure(candidate, out):
    protocol = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    c = json.loads(candidate.read_text())
    g = graph_from_protocol(json.loads(protocol.read_text()))
    ci = KeyBoundaryIntervals(g.rig, g.rotation, g.keyboard)
    ts = np.asarray(c['times'], float)
    q, v, a = [np.asarray(c[k], float) for k in ('coordinates', 'velocities', 'accelerations')]
    nets = [bezier(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(h))[0]
            for i, h in enumerate(np.diff(ts))]

    def native(t, finger, pitch):
        i = min(len(nets)-1, max(0, int(np.searchsorted(ts, t, side='right')-1)))
        pad = g._geometry(casteljau(nets[i], (t-ts[i])/(ts[i+1]-ts[i])))[2][finger]
        k = g.keyboard[pitch]
        lever = (k['y0']+k['l']-pad[1])/k['l']
        raw = (k['top']-pad[2])/(.010*lever)
        return float(raw), key_depth(pitch, pad, g.keyboard, .010), on_key(pitch, pad, g.keyboard), pad

    out.mkdir(parents=True, exist_ok=False)
    paths = [p for root in ('blockout', 'lab') for p in Path(root).rglob('*.py')]
    paths += [candidate, protocol, Path('blockout/hand_model/skeleton.json')]
    sources = {str(p): sha(p) for p in paths}
    put(out/'SOURCES.json', sources)
    (out/'sources').mkdir()
    for path, digest in sources.items():
        blob = out/'sources'/digest
        if not blob.exists():
            blob.write_bytes(Path(path).read_bytes())
    put(out/'CANDIDATE.json', c)
    rows, seed = [], None
    for source, finger in c['roles']:
        pitch = g.by_id[source].pitch
        proposals = [(l, r) for l, r in zip(ts, ts[1:])
                     if native(l, finger, pitch)[0] < 0 < native(r, finger, pitch)[0]]
        if len(proposals) != 1:
            raise ValueError('expected one proposing segment, NOT a uniqueness proof')
        left, right = map(float, proposals[0])
        for _ in range(45):
            mid = (left+right)/2
            if native(mid, finger, pitch)[0] < 0:
                left = mid
            else:
                right = mid
        hint = (left+right)/2
        bracket = [hint-1e-6, hint+1e-6]
        event = boundary_event(g, c, source, finger, 0, bracket)
        saturation = boundary_window(g, c, source, finger, 1, 'below', [float(ts[0]), float(ts[-1])])
        diagnostics, failures = [], []
        for name, grade in [('REST', event), ('UNSATURATED', saturation)]:
            for part in grade['parts']:
                partition(part)
                i = part['segment']
                rate = part['relation'] in ('increasing', 'decreasing')
                for leaf in part['cells']:
                    if leaf['status'] != 'certified':
                        continue
                    u = (leaf['start']+leaf['end'])/2
                    t = part['start']+(part['end']-part['start'])*u
                    raw, clipped, owned, pad = native(t, finger, pitch)
                    k = g.keyboard[pitch]
                    lever = (k['y0']+k['l']-pad[1])/k['l']
                    field = 'surface_rate_m_per_s' if rate else 'surface_m'
                    if rate:
                        dt = min(1e-8, (part['end']-part['start'])*(leaf['end']-leaf['start'])/8)
                        b, e = native(t-dt, finger, pitch), native(t+dt, finger, pitch)
                        def surface(row):
                            pp = row[3]
                            return k['top']-pp[2]-grade['boundary']*.010*(k['y0']+k['l']-pp[1])/k['l']
                        value = float((surface(e)-surface(b))/(2*dt))
                    else:
                        value = float((raw-grade['boundary'])*.010*lever)
                    ok = bool(owned and leaf[field][0] <= value <= leaf[field][1])
                    predicate_ok = bool(owned and (value > 0 if part['relation'] in ('above', 'increasing') else value < 0))
                    distance = max(leaf[field][0]-value, value-leaf[field][1], 0.)
                    site = dict(kind=name, segment=i, time=float(t), value=value, raw_depth=raw,
                                clipped_depth=clipped, contained=ok, predicate_ok=predicate_ok,
                                distance_outside_interval=distance, diagnostic_field=field)
                    diagnostics.append(site)
                    if not ok:
                        failures.append(site)
            grade['diagnostic_sites'] = [s for s in diagnostics if s['kind'] == name]
            put(out/f'{name}_{source}.json', grade)
        b, e = native(bracket[0], finger, pitch), native(bracket[1], finger, pitch)
        # Root rate is a one-sided velocity-jump magnitude at boundary zero. It is
        # not a native secant across the CLIPPED kink (which would mix 0 and R').
        root_rate = event['raw_depth_rate_at_unique_root_per_s']
        raw_secant = (e[0]-b[0])/(bracket[1]-bracket[0])
        if event['status'] == 'certified':
            assert b[2] and e[2] and b[0] < 0 < e[0] and b[1] == 0 < e[1]
        # Native binary64 replay need not lie in an exact-real singleton-width
        # enclosure. Preserve EVERY discrepancy and predicate failure separately;
        # neither changes the interval theorem or grants a roundoff guarantee.
        predicate_failures = [s for s in diagnostics if not s['predicate_ok']]
        row = dict(source=source, finger=finger, pitch=pitch, bracket=bracket,
            rest_status=event['status'], saturation_exclusion_status=saturation['status'],
            unique_rest_crossing=event['root_uniqueness_certified'],
            clipped_depth_not_C1=event['clipped_depth_not_C1_at_unique_root'],
            one_sided_velocity_jump_per_s=root_rate,
            native_raw_depth_ends=[b[0], e[0]], native_clipped_depth_ends=[b[1], e[1]],
            native_raw_secant_per_s=raw_secant, native_bisection_hint=hint,
            rest_evaluated_cells=event['evaluated_cells'], rest_leaves=event['leaves'],
            saturation_evaluated_cells=saturation['evaluated_cells'], saturation_leaves=saturation['leaves'],
            diagnostic_sites=len(diagnostics), diagnostic_containment_mismatches=len(failures),
            diagnostic_predicate_failures=len(predicate_failures),
            maximum_native_surface_distance_outside_interval_m=max((s['distance_outside_interval'] for s in diagnostics if s['diagnostic_field'] == 'surface_m'), default=0.),
            maximum_native_surface_rate_distance_outside_interval_m_per_s=max((s['distance_outside_interval'] for s in diagnostics if s['diagnostic_field'] == 'surface_rate_m_per_s'), default=0.))
        rows.append(row)
        print('KEY_BOUNDARY', json.dumps(row), flush=True)
        if seed is None:
            seed = source, finger, pitch, bracket

    source, finger, pitch, bracket = seed
    i = next(i for i in range(len(ts)-1) if ts[i] < bracket[0] < bracket[1] < ts[i+1])
    B = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], float(ts[i+1]-ts[i]))
    net = ci.restrict_time(B, float(ts[i]), float(ts[i+1]), *bracket)
    reverse = ci.classify_boundary(net, finger, pitch, 0, 'decreasing', ci.s(bracket[1])-ci.s(bracket[0]))
    budget = ci.classify_boundary(B, finger, pitch, 0, 'increasing',
                                 ci.s(ts[i+1])-ci.s(ts[i]), max_depth=0, max_cells=1)
    # A real boundary-1/above query is incompatible with this saved attack bracket.
    wrong_phase = ci.classify_boundary(net, finger, pitch, 1, 'above', ci.s(bracket[1])-ci.s(bracket[0]))
    for name, grade in [('REVERSE', reverse), ('BUDGET', budget), ('WRONG_SATURATION', wrong_phase)]:
        partition(grade)
        put(out/f'{name}.json', grade)
    assert reverse['status'] == wrong_phase['status'] == 'witnessed_violation'
    assert budget['status'] == 'unresolved'
    rejected = []
    for name, call in [
        ('empty_window', lambda: boundary_window(g, c, source, finger, 0, 'below', [ts[0], ts[0]])),
        ('zero_duration', lambda: ci.classify_boundary(net, finger, pitch, 0, 'increasing', 0.)),
        ('interior_boundary', lambda: ci.classify_boundary(net, finger, pitch, .5, 'above', 1.)),
        ('endpoint_bracket', lambda: boundary_event(g, c, source, finger, 0, [ts[0], bracket[1]]))]:
        try:
            call()
        except ValueError:
            rejected.append(name)
        else:
            raise AssertionError(name+' accepted')
    result = dict(schema='native-key-clipping-boundary-trial/v1', status='reported',
        candidate=str(candidate), candidate_sha256=sha(candidate), protocol_sha256=sha(protocol),
        source_hashes=len(sources), rows=rows, reverse_status=reverse['status'],
        budget_status=budget['status'], wrong_saturation_status=wrong_phase['status'],
        invalid_inputs_rejected=rejected, diagnostic_replay_is_certificate=False,
        footprint_acquisition_certified=False, physical_note_on_certified=False,
        mechanical_keybed_safety_certified=False, native_roundoff_certified=False,
        full_safety_certified=False, grace_calibrated=False, performance_accepted=False)
    put(out/'SUMMARY.json', result)
    print('BOUNDARY_TRIAL', json.dumps(result), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    measure(a.candidate, a.out)


if __name__ == '__main__':
    main()
