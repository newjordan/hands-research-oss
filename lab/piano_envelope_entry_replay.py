"""Replay saved entry receipts without trial controls or the entry helper.

Alternative power-to-Bernstein and blossom restriction; shared nominal interval
FK/heightfield library (not an independent physical geometry implementation).
"""
import argparse
from fractions import Fraction as F
from math import comb
import json
from pathlib import Path

from blockout.rig.interval_upper import UpperKeyIntervals
from blockout.rig.interval_keybed import KeybedIntervals
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_normal_contact_trial import put, sha, bounds

PROTOCOL = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
SECTION = 'bone2:u1'


def rational(x):
    return F.from_float(float(x))


def restricted(c, left, right):
    candidates = [i for i in range(len(c['times'])-1)
                  if c['times'][i] <= left <= right <= c['times'][i+1]]
    assert candidates and (left == right or len(candidates) == 1)
    i = candidates[-1]
    h = rational(c['times'][i+1]-c['times'][i])
    assert h == rational(c['times'][i+1])-rational(c['times'][i])
    l = (rational(left)-rational(c['times'][i]))/h
    r = (rational(right)-rational(c['times'][i]))/h
    result = []
    for j in range(len(c['coordinates'][0])):
        q0,v0,a0 = [rational(c[k][i][j]) for k in ('coordinates','velocities','accelerations')]
        q1,v1,a1 = [rational(c[k][i+1][j]) for k in ('coordinates','velocities','accelerations')]
        d0 = q1-q0-h*v0-h*h*a0/2
        d1 = h*v1-h*v0-h*h*a0
        d2 = h*h*(a1-a0)
        powers = [q0,h*v0,h*h*a0/2,10*d0-4*d1+d2/2,-15*d0+7*d1-d2,6*d0-3*d1+d2/2]
        original = [sum(powers[m]*F(comb(k,m),comb(5,m)) for m in range(k+1)) for k in range(6)]
        row = []
        for k in range(6):
            values = original[:]
            for u in [l]*(5-k)+[r]*k:
                values = [(1-u)*a+u*b for a,b in zip(values,values[1:])]
            row.append(values[0])
        result.append(row)
    return result


def coordinate_box(ci, base, overlay, left, right):
    net = restricted(base,left,right)
    for j,row in zip(overlay['indices'],restricted(overlay,left,right)):
        net[j] = row
    return [ci.iv.mpf([min(ci.iv.mpf(x.numerator)/x.denominator for x in row).a,
                       max(ci.iv.mpf(x.numerator)/x.denominator for x in row).b]) for row in net]


def states(ci, q, finger, allowed, tolerance):
    depths, owners = ci.moving_keys(q,allowed)
    result = {}
    for section in ci.sections(q,finger):
        bone,u,c,low,w = section
        probes = [ci.surface(c[0]+ci.s(dx)*ci.s(.8)*w,c[1]+ci.s(dy)*ci.s(.8)*w,depths)
                  for dx,dy in ((0.,0.),(.8,0.),(-.8,0.),(0.,.8),(0.,-.8))]
        top = ci.iv.mpf([max(x.a for x in probes),max(x.b for x in probes)])
        give = ci.give(finger,bone,u,c,w,allowed[finger],owners[finger])
        margin = ci.s(tolerance)-ci.positive(top-low-give)
        if low.a > ci.s(.02).b:
            margin = ci.s(tolerance)
        elif low.b > ci.s(.02).a:
            margin = ci.hull([margin,ci.s(tolerance)])
        result[f'bone{bone}:u{u:g}'] = dict(low=low,top=top,signed_penetration=top-low,give=give,margin=margin)
    return result


def run(bundle, out):
    out.mkdir(parents=True,exist_ok=False)
    sources = json.loads((bundle/'SOURCES.json').read_text())
    for path,h in sources.items():
        assert sha(Path(path)) == sha(bundle/'sources'/h) == h, path
    receipts = json.loads((bundle/'RECORDS.json').read_text())
    g = graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ci = UpperKeyIntervals(g.rig,g.rotation,g.keyboard,g.piano,dps=60)
    bed = KeybedIntervals(g.rig,g.rotation,g.keyboard,g.piano,dps=60)
    checks = 0
    def contain(saved, value):
        nonlocal checks
        assert ci.s(saved[0]).a <= value.a and value.b <= ci.s(saved[1]).b, (saved,str(value))
        checks += 1
    def all_states(saved, value):
        assert set(saved) == set(value)
        for section,st in saved.items():
            assert set(st) == set(value[section])
            for k,b in st.items(): contain(b,value[section][k])
    overlays = []
    for record in receipts:
        # Bind each overlay by the hash in the explicit source map, not a glob.
        paths = [Path(p) for p,h in sources.items() if h == record['overlay_sha256'] and p.endswith('/OVERLAY.json')]
        assert len(paths) == 1
        ov = json.loads(paths[0].read_text())
        base = json.loads(Path(ov['base_candidate']).read_text())
        assert sha(Path(ov['base_candidate'])) == record['base_sha256']
        overlays.append({k:ov[k] for k in ('indices','times','coordinates','velocities','accelerations')})
        f=record['finger'];edge=record['permission_boundary_s'];absent=(None,)*5
        for e in record['local_events']:
            l,r=e['bracket_s'];q=coordinate_box(ci,base,ov,l,r)
            contain(e['pad_z_over_bracket_m'],ci.pad(q,f)[2])
            contain(e['time_before_permission_s'],ci.s(edge)-ci.iv.mpf([l,r]))
            for endpoint in e['endpoint_states']:
                q=coordinate_box(ci,base,ov,endpoint['time_s'],endpoint['time_s'])
                st=states(ci,q,f,absent,g.spec.environment_tolerance)[SECTION]
                value=st['signed_penetration']-ci.s(e['threshold_m'])
                contain(endpoint['event_function_m'],value)
                contain(endpoint['pad_z_m'],ci.pad(q,f)[2])
                all_states({SECTION:endpoint['section']},{SECTION:st})
            assert e['endpoint_states'][0]['event_function_m'][1] < 0 < e['endpoint_states'][1]['event_function_m'][0]
            # Independent searchsorted branch replay on the WHOLE bracket.
            q=coordinate_box(ci,base,ov,l,r)
            for section,guard in zip(ci.sections(q,f),e['continuity_searchsorted_guards']):
                bone,u,c,low,w=section
                assert guard['section'] == f'bone{bone}:u{u:g}'
                for (dx,dy),k in zip(((0.,0.),(.8,0.),(-.8,0.),(0.,.8),(0.,-.8)),guard['probe_branches']):
                    x=c[0]+ci.s(dx)*ci.s(.8)*w
                    assert not k or x.a > ci.s(g.piano._BLACK_X[k-1]).b
                    assert k == len(g.piano._BLACK_X) or x.b < ci.s(g.piano._BLACK_X[k]).a
                    checks += 1
        for w in record['pre_permission_witnesses']:
            assert w['time_s'] < edge
            q=coordinate_box(ci,base,ov,w['time_s'],w['time_s'])
            st=states(ci,q,f,tuple(w['allowed']),g.spec.environment_tolerance)
            all_states(w['states'],st);contain(w['pad_z_m'],ci.pad(q,f)[2])
            assert st[SECTION]['margin'].b < 0 < ci.pad(q,f)[2].a
        for w in record['identical_pose_policy_comparison']:
            q=coordinate_box(ci,base,ov,edge,edge);policy=tuple(w['allowed'])
            all_states(w['states'],states(ci,q,f,policy,g.spec.environment_tolerance))
            depths,owners=ci.moving_keys(q,policy)
            assert owners == [tuple(x) for x in w['ownership']]
            for k,v in depths.items():
                contain(w['key_depths'][str(k)],v);assert v.a == 0 and v.b == 0
        for w in record['one_sided_slabs']:
            l,r=w['window_s'];q=coordinate_box(ci,base,ov,l,r);policy=tuple(w['allowed'])
            st=states(ci,q,f,policy,g.spec.environment_tolerance)
            all_states(w['states'],st)
            for k,v in bed.margins(q,f,g.spec.environment_tolerance).items():
                contain(w['bed_margins_m'][k],v);assert v.a > 0
            if w['side'].startswith('left'): assert st[SECTION]['margin'].b < 0
            else: assert all(s['margin'].a > 0 for s in st.values())
    assert len(receipts) == 2 and overlays[0] == overlays[1]
    result=dict(schema='envelope-entry-independent-restriction-replay/v1',status='reported',
        rows=2,exact_composed_enclosures_and_branch_checks=checks,missing_or_mismatched_enclosures=0,
        live_and_blob_source_bindings=len(sources),source_mismatches=0,
        distinct_digit_curves_excluding_metadata=1,distinct_base_curves=2,
        shared_nominal_interval_geometry=True,independent_physical_geometry=False,
        first_contact_certified=False,performance_accepted=False)
    files={str(Path(__file__)):sha(Path(__file__)),str(bundle/'SOURCES.json'):sha(bundle/'SOURCES.json'),
           str(bundle/'RESULT.json'):sha(bundle/'RESULT.json'),str(bundle/'RECORDS.json'):sha(bundle/'RECORDS.json')}
    (out/'sources').mkdir()
    for p,h in files.items(): (out/'sources'/h).write_bytes(Path(p).read_bytes())
    put(out/'SOURCES.json',files);put(out/'RESULT.json',result)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.bundle,a.out)
