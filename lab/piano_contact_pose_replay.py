"""Separate local crossing receipt replay; no optimizer/classifier invocation."""
import argparse
import json
from pathlib import Path
from blockout.rig.interval_key_boundary import KeyBoundaryIntervals
from lab.piano_normal_contact_audit import Q, controls, restrict, interval_eval
from lab.piano_normal_contact_trial import sha, put
from lab.piano_pose_slack_trial import graph_from_protocol


def run(bundle, crossing, out):
    out.mkdir(parents=True,exist_ok=False)
    result=json.loads((crossing/'RESULT.json').read_text())
    bindings=result['input_hashes']
    for p,h in bindings.items():
        assert sha(crossing/'sources'/h)==sha(Path(p))==h,p
    protocol=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(json.loads(protocol.read_text()))
    ci=KeyBoundaryIntervals(g.rig,g.rotation,g.keyboard,dps=60)
    crossings=json.loads((crossing/'CROSSINGS.json').read_text())
    rows={r['name']:r for r in json.loads((bundle/'ROWS.json').read_text())}
    endpoints=leaves=reverse=0
    for c in crossings:
        row=rows[c['name']];ov=json.loads((bundle/row['name']/'OVERLAY.json').read_text())
        base=json.loads(Path(ov['base_candidate']).read_text());ids=ov['indices'];f=row['finger'];pitch=g.by_id[row['source']].pitch
        l,r=c['bracket_s'];ib=max(i for i,t in enumerate(base['times'][:-1])if t<=l)
        assert ov['times'][1]<l<r<min(base['times'][ib+1],ov['times'][2])
        assert g.by_id[row['source']].start-g.spec.attack_lead<=l
        Bb,hb=controls(base,ib,range(len(base['coordinates'][0])))
        Bd,hd=controls(ov,1,range(len(ids)))
        def net(left,right):
            full=[restrict(b,(Q(left)-Q(base['times'][ib]))/hb,(Q(right)-Q(base['times'][ib]))/hb)for b in Bb]
            for idx,b in zip(ids,Bd):full[idx]=restrict(b,(Q(left)-Q(ov['times'][1]))/hd,(Q(right)-Q(ov['times'][1]))/hd)
            return [[ci.iv.mpf(x.numerator)/x.denominator for x in b]for b in full]
        for i,t in enumerate((l,r)):
            pose=interval_eval(ci,base,t);digit=interval_eval(ci,ov,t)
            for idx,x in zip(ids,digit):pose[idx]=x
            p=ci.pad(pose,f);value=ci.signed_depth(p,pitch,0)
            assert ci.engaged(p,pitch)
            bb=c['endpoint_signs'][i]['surface_m']
            assert ci.s(bb[0]).a<=value.a<=value.b<=ci.s(bb[1]).b
            assert value.b<0 if i==0 else value.a>0
            endpoints+=1
        # Cells are stored in normalized bracket time. Reconstruct each exact
        # dyadic restriction directly (no repeated floating-time subdivision).
        n=net(l,r);duration=ci.s(r)-ci.s(l);edge=Q(0)
        for leaf in c['rate_grade']['cells']:
            a,b=Q(leaf['start']),Q(leaf['end']);assert a==edge and a<b;edge=b
            exact=[]
            # Fraction reconstruction is independent of interval split machinery.
            full=[restrict(b0,(Q(l)-Q(base['times'][ib]))/hb,(Q(r)-Q(base['times'][ib]))/hb)for b0 in Bb]
            for idx,b0 in zip(ids,Bd):full[idx]=restrict(b0,(Q(l)-Q(ov['times'][1]))/hd,(Q(r)-Q(ov['times'][1]))/hd)
            for b0 in full:
                exact.append([ci.iv.mpf(x.numerator)/x.denominator for x in restrict(b0,a,b)])
            dt=duration*(ci.iv.mpf((b-a).numerator)/(b-a).denominator)
            pair=ci.rate_bounds(exact,f,pitch,0,dt)
            assert pair and ci.engaged(pair[0],pitch) and pair[1].a>0
            for value,bb in ((pair[1],leaf['surface_rate_m_per_s']),(pair[2],leaf['raw_depth_rate_at_roots_per_s'])):
                assert ci.s(bb[0]).a<=value.a<=value.b<=ci.s(bb[1]).b
            leaves+=1
        assert edge==1
        # Negative-control opposite-sign witness, evaluated at its exact midpoint.
        for leaf in c['reversed_control']['cells']:
            if leaf['status']=='witnessed_violation':
                assert leaf['start']==0 and leaf['end']==1
                p=ci.rate_bounds(n,f,pitch,0,duration,midpoint=True)
                assert p and ci.engaged(p[0],pitch) and p[1].a>0
                reverse+=1
    assert len(crossings)==2 and endpoints==4 and leaves==2 and reverse==2
    put(out/'RESULT.json',dict(schema='contact-pose-local-crossing-independent-replay/v1',status='reported',
        source_bindings=len(bindings),source_mismatches=0,crossings=len(crossings),endpoint_signs=endpoints,
        rate_leaves=leaves,reversed_controls=reverse,arithmetic_mismatches=0,coverage_gaps=0,
        whole_horizon_uniqueness_certified=False,full_safety_certified=False,performance_accepted=False,
        input_hashes={str(crossing/'RESULT.json'):sha(crossing/'RESULT.json'),str(crossing/'CROSSINGS.json'):sha(crossing/'CROSSINGS.json'),str(Path(__file__)):sha(Path(__file__))}))
    print((out/'RESULT.json').read_text())


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--crossing',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.bundle,a.crossing,a.out)
