"""Source-bound compensated-thumb moving-key cover, opt-in research only."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path

from blockout.rig.interval_compensated_upper import CompensatedUpperIntervals
from lab.piano_centered_cover_replay import (digest, runtime_snapshot, validate_spans,
    graph_from_protocol, PROTOCOL)


def run(bundle, out, budget):
    if out.exists():
        raise FileExistsError(out)
    sources = json.loads((bundle/'SOURCES.json').read_text())
    if not sources:
        raise ValueError('nonempty original source bindings required')
    for path, h in sources.items():
        if digest(path) != h or digest(bundle/'sources'/h) != h:
            raise ValueError('stale original source/blob: '+path)
    proto = json.loads(PROTOCOL.read_text())
    inp = json.loads((bundle/'INPUT.json').read_text())
    proposal = json.loads((bundle/'PROPOSAL_0.json').read_text())
    ac, dc, knots = validate_spans(proposal, inp)
    g = graph_from_protocol(proto)
    snapshot = runtime_snapshot(g)
    snapshot['upper_constants'] = {k:getattr(g.piano, k) for k in ('THUMB_PRESS_GIVE', 'OWN_KEY_GIVE')}
    paths = [Path(__file__).relative_to(Path.cwd()), PROTOCOL,
             Path('lab/piano_centered_cover_replay.py'), Path('lab/piano_pose_slack_trial.py'),
             Path('lab/piano_contact_pose_trial.py')]
    paths += [Path('blockout/rig')/(n+'.py') for n in (
        'interval_compensated_upper', 'interval_upper', 'interval_centered_thumb',
        'interval_composite_thumb', 'interval_taylor', 'interval_pad_acceleration',
        'interval_contact', 'interval_keybed', 'piano_potential', 'hand_potential')]
    paths += [Path(p) for p in proto['input_hashes']]
    paths += [bundle/n for n in ('PROPOSAL_0.json','INPUT.json','SOURCES.json')]
    bindings = {str(p):digest(p) for p in paths}
    ci = CompensatedUpperIntervals(g, inp, dps=35)
    ci.set_anchor(ac[0]); rows = []
    duty = g.by_id[15]
    # Exact binary64 policy constants; no fuzzy tolerance near permission edges.
    lower = F(inp['T'])-F(g.spec.attack_lead)
    upper = F(inp['T'])+F(duty.end)-F(duty.start)+F(g.spec.release_tail)
    for i in range(len(ac)):
        if not lower <= F(knots[i]) <= F(knots[i+1]) <= upper:
            raise ValueError('span crosses source permission edge: split first')
        net = ci.controls(ac[i], [v[0] for v in dc[i]], knots[i+1]-knots[i])
        result = ci.classify(net, permitted=True, max_cells=budget)
        rows.append(dict(span=i,start=knots[i],end=knots[i+1],**result))
        print('SOURCE_ROLE',i,result['status'],result['evaluated_cells'],result['partition_fraction'],flush=True)
    first = ci.controls(ac[0], [v[0] for v in dc[0]], knots[1]-knots[0])
    entry = [[r[0]] for r in first]
    entry_result = ci.classify(entry, permitted=False, max_cells=1, max_depth=1)
    last = ci.controls(ac[-1], [v[0] for v in dc[-1]], knots[-1]-knots[-2])
    negative = ci.classify(last, permitted=False, max_cells=3)
    print('ENTRY_LEFT_LIMIT',entry_result['status'],'WITHHELD_ROLE_CONTROL',negative['status'],flush=True)
    for mapping in (sources, bindings):
        for path, h in mapping.items():
            if digest(path) != h:
                raise ValueError('source changed during run: '+path)
    check = runtime_snapshot(g)
    check['upper_constants'] = {k:getattr(g.piano,k) for k in ('THUMB_PRESS_GIVE','OWN_KEY_GIVE')}
    if check != snapshot:
        raise ValueError('configuration changed during run')
    result = dict(schema='compensated-upper-cover/v1', rows=rows,
        entry_no_permission_left_limit=entry_result, withheld_role_negative_control=negative,
        policy=dict(source_id=15,finger=0,pitch=69,extra_roles=[[15,0]],
                    other_digit_roles='absent',local_time_origin='duty.start - INPUT.T',
                    closed_permission_interval=[str(lower),str(upper)],
                    actual_schedule_withheld_control=False),
        scope='isolated-thumb upper-key residual only; inferred depth, QA ownership and conditional give',
        dps=35,budget_per_span=budget,bindings=bindings,runtime_snapshot=snapshot,
        historical_protocol_drift={p:dict(historical=h,current=digest(p)) for p,h in proto['input_hashes'].items() if digest(p)!=h},
        bundle_source_bindings=len(sources),source_mismatches=0,performance_accepted=False)
    with out.open('x') as f:
        f.write(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--budget', type=int, default=511)
    a=p.parse_args(); run(a.bundle,a.out,a.budget)
