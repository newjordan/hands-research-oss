"""Bound section acquisition and policy branches on two saved rejected motions.

No optimization, tolerance changes, or new motion. Root brackets are local
existence brackets, NOT uniqueness/first-contact/whole-performance certificates.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from blockout.rig.interval_envelope_entry import EnvelopeEntryIntervals
from blockout.rig.interval_keybed import KeybedIntervals
from lab.piano_normal_contact_audit import Q, controls, restrict
from lab.piano_normal_contact_trial import bounds, put, sha
from lab.piano_pose_slack_trial import graph_from_protocol

PROTOCOL = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
SECTION = 'bone2:u1'


def segment(c, left, right):
    parts = [i for i in range(len(c['times'])-1)
             if c['times'][i] <= left <= right <= c['times'][i+1]]
    if not parts or (left < right and len(parts) != 1):
        raise ValueError('split at original curve joins')
    # A zero-width point at a join uses the right segment. The source quintics
    # retain identical positions there; no left-policy assignment is inferred.
    return parts[-1]


def composed_controls(ci, base, overlay, left, right):
    """Exact Fraction restriction, original base outside the edited digit."""
    # A zero-width restriction is a pose enclosure, never a time certificate.
    if right < left:
        raise ValueError('ordered window required')
    def one(c, indices):
        part = segment(c, left, right)
        B, h = controls(c, part, indices)
        # Sterbenz-exact durations in this retained source window. Otherwise
        # frozen-duration convention does not itself establish exact joins.
        assert Q(c['times'][part+1])-Q(c['times'][part]) == h
        l = (Q(left)-Q(c['times'][part]))/h
        r = (Q(right)-Q(c['times'][part]))/h
        return [restrict(row, l, r) for row in B]
    full = one(base, range(len(base['coordinates'][0])))
    for j, row in zip(overlay['indices'], one(overlay, range(len(overlay['indices'])))):
        full[j] = row
    return [[ci.iv.mpf(v.numerator)/v.denominator for v in row] for row in full]


def box(ci, base, overlay, left, right):
    net = composed_controls(ci, base, overlay, left, right)
    return ci.box(net)


def serialize_states(states):
    return {name: {k: bounds(v) for k, v in state.items()} for name, state in states.items()}


def continuous_surface_branch(ci, coordinate_box, finger, allowed, tolerance):
    """Continuity guard: every native searchsorted probe stays in one branch.

    With a fixed branch, the rest-key soft surface, ellipse low, and max probes
    are continuous. Full policy residual continuity also needs stable ownership/
    give, which is reported separately, not inferred from this guard.
    """
    records = []
    for bone, u, c, low, w in ci.sections(coordinate_box, finger):
        probes = []
        for dx, dy in ((0., 0.), (.8, 0.), (-.8, 0.), (0., .8), (0., -.8)):
            x = c[0]+ci.s(dx)*ci.s(.8)*w
            k = sum(x.a > ci.s(b).b for b in ci.piano._BLACK_X)
            strict = ((not k or x.a > ci.s(ci.piano._BLACK_X[k-1]).b)
                      and (k == len(ci.piano._BLACK_X) or x.b < ci.s(ci.piano._BLACK_X[k]).a))
            if not strict:
                raise ValueError('searchsorted boundary in section continuity window')
            probes.append(k)
        records.append(dict(section=f'bone{bone}:u{u:g}',probe_branches=probes))
    return records


def run(bundle, out):
    out.mkdir(parents=True, exist_ok=True)
    if (out/'RESULT.json').exists():
        raise FileExistsError('immutable completed result')
    g = graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ci = EnvelopeEntryIntervals(g.rig,g.rotation,g.keyboard,g.piano,dps=50)
    bed = KeybedIntervals(g.rig,g.rotation,g.keyboard,g.piano,dps=50)
    rows = json.loads((bundle/'ROWS.json').read_text())
    records = []
    files = {str(PROTOCOL): sha(PROTOCOL), str(bundle/'ROWS.json'): sha(bundle/'ROWS.json')}
    for row in rows:
        if row['digit_kinematic_status'] != 'certified' or not row['solver_success']:
            continue
        op = bundle/row['name']/'OVERLAY.json'
        overlay = json.loads(op.read_text()); bp = Path(overlay['base_candidate'])
        assert sha(bp) == overlay['base_sha256']
        base = json.loads(bp.read_text())
        files[str(op)] = sha(op); files[str(bp)] = sha(bp)
        f = row['finger']; pitch = g.by_id[row['source']].pitch
        assert f == 0
        edge = g.by_id[row['source']].start-g.spec.attack_lead
        assert overlay['times'][1] == edge and edge in base['times']
        absent = (None,)*5; present = (pitch, None, None, None, None)
        # Native diagnostics proposed these brackets; interval endpoint signs
        # and continuity guards, not that diagnostic, authorize existence.
        events = []
        for kind, threshold, l, r in (
                ('uncompressed_section_surface',0.,1.546037664391354,1.546037684391354),
                ('unchanged_upper_gate',g.spec.environment_tolerance,1.5470644209735935,1.5470644409735935)):
            entire = box(ci,base,overlay,l,r)
            branches = continuous_surface_branch(ci,entire,f,absent,g.spec.environment_tolerance)
            ends = []
            signed = []
            for t in (l,r):
                q = box(ci,base,overlay,t,t)
                s = ci.states(q,f,allowed=absent,tolerance=g.spec.environment_tolerance)[SECTION]
                value = s['signed_penetration']-ci.s(threshold)
                signed.append(value)
                ends.append(dict(time_s=t,event_function_m=bounds(value),
                                 pad_z_m=bounds(ci.pad(q,f)[2]),section=serialize_states({SECTION:s})[SECTION]))
            status = ci.sign_bracket(*signed)
            reverse = ci.sign_bracket(*signed[::-1])
            assert status == 'crossing_exists_if_continuous'
            assert reverse == 'witnessed_wrong_endpoint_sign'
            events.append(dict(kind=kind,threshold_m=threshold,bracket_s=[l,r],
                               endpoint_states=ends,continuity_searchsorted_guards=branches,
                               status='local_crossing_exists',reversed_control=reverse,
                               local_unique_crossing_certified=False,first_contact_certified=False,
                               pad_z_over_bracket_m=bounds(ci.pad(entire,f)[2]),
                               time_before_permission_s=bounds(ci.s(edge)-ci.iv.mpf([l,r]))))
        # Interior pre-permission times are actual-policy failures, not an
        # inactive-policy evaluation mislabeled at the closed boundary.
        witnesses = []
        for t in (1.5475139, 1.5483197999999998):
            assert t < edge
            q = box(ci,base,overlay,t,t)
            state = ci.states(q,f,allowed=absent,tolerance=g.spec.environment_tolerance)
            assert state[SECTION]['margin'].b < 0 and ci.pad(q,f)[2].a > 0
            witnesses.append(dict(time_s=t,allowed=list(absent),pad_z_m=bounds(ci.pad(q,f)[2]),
                                  states=serialize_states(state)))
        # Same exact composed pose under two policies isolates allowance, with
        # zero physical key displacement. Left policy at edge is counterfactual.
        qe = box(ci,base,overlay,edge,edge)
        at_edge = []
        for policy, is_actual in ((absent,False),(present,True)):
            state = ci.states(qe,f,allowed=policy,tolerance=g.spec.environment_tolerance)
            depths, ownership = ci.moving_keys(qe,policy)
            assert all(v.a == 0 and v.b == 0 for v in depths.values())
            at_edge.append(dict(allowed=list(policy),actual_policy_at_closed_edge=is_actual,
                                key_depths={str(k):bounds(v)for k,v in depths.items()},
                                ownership=ownership,states=serialize_states(state)))
        assert at_edge[0]['states'][SECTION]['margin'][1] < 0
        assert at_edge[1]['states'][SECTION]['margin'][0] > 0
        # Positive-width closures: right/left cells are graded separately at
        # the policy AND exact curve join. Bounds on left closure include edge
        # under old policy only to enclose its one-sided temporal limit.
        slabs = []
        for side,l,r,policy in (('left_policy_closure',edge-1e-6,edge,absent),
                               ('right_actual_policy',edge,edge+1e-6,present)):
            q = box(ci,base,overlay,l,r)
            branches = continuous_surface_branch(ci,q,f,policy,g.spec.environment_tolerance)
            state = ci.states(q,f,allowed=policy,tolerance=g.spec.environment_tolerance)
            bm = bed.margins(q,f,g.spec.environment_tolerance)
            depths,ownership = ci.moving_keys(q,policy)
            assert all(v.a > 0 for v in bm.values())
            if side.startswith('left'):
                assert state[SECTION]['margin'].b < 0
            else:
                assert all(v['margin'].a > 0 for v in state.values())
                assert ownership[f] == (True, True)
                assert state[SECTION]['give'].a > 0
            slabs.append(dict(side=side,window_s=[l,r],allowed=list(policy),
                              states=serialize_states(state),bed_margins_m={k:bounds(v)for k,v in bm.items()},
                              surface_continuity_guards=branches,ownership=ownership,
                              key_depths={str(k):bounds(v)for k,v in depths.items()}))
        records.append(dict(name=row['name'],overlay_sha256=sha(op),base_sha256=sha(bp),
                            finger=f,source=row['source'],pitch=pitch,permission_boundary_s=edge,
                            local_events=events,pre_permission_witnesses=witnesses,
                            identical_pose_policy_comparison=at_edge,one_sided_slabs=slabs,
                            actual_closed_edge_not_rejected_by_old_policy=True,
                            performance_accepted=False))
    assert len(records) == 2
    put(out/'RECORDS.json',records)
    # Explicit closure, preserving old sources unchanged.
    for root in ('blockout','lab'):
        for p in Path(root).rglob('*.py'): files[str(p)] = sha(p)
    for p in (out/'RECORDS.json',out/'PREEXISTING_REGRESSION.txt'):
        if p.exists():files[str(p)] = sha(p)
    historical = json.loads((bundle/'SOURCES.json').read_text())
    for p,h in historical.items():
        assert sha(Path(p)) == sha(bundle/'sources'/h) == h
    files[str(bundle/'SOURCES.json')] = sha(bundle/'SOURCES.json')
    (out/'sources').mkdir(exist_ok=False)
    for p,h in files.items():
        dest = out/'sources'/h
        if not dest.exists():dest.write_bytes(Path(p).read_bytes())
    put(out/'SOURCES.json',files)
    result = dict(schema='sampled-envelope-entry/v1',status='reported',rows=len(records),
                  distinct_serialized_digit_curves=len({r['overlay_sha256']for r in records}),
                  distinct_base_curves=len({r['base_sha256']for r in records}),
                  local_existence_brackets=sum(len(r['local_events'])for r in records),
                  reversed_controls_rejected=4,pre_permission_negative_witnesses=4,
                  one_sided_slab_certificates=4,source_bindings=len(files),source_mismatches=0,
                  historical_live_and_blob_bindings_checked=len(historical),
                  first_contact_certified=False,unique_crossings_certified=False,
                  full_safety_certified=False,physical_contact_certified=False,performance_accepted=False)
    put(out/'RESULT.json',result)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.bundle,a.out)
