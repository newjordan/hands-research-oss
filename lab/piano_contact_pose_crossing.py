"""Focused exact-real crossing brackets on independently saved digit overlays.

Not whole-window uniqueness or a global contact/safety grade. All unchanged
coordinates continue to evaluate the original base curve.
"""
import argparse
import json
from pathlib import Path
from fractions import Fraction as F
import math

from blockout.rig.interval_key_boundary import KeyBoundaryIntervals
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_normal_contact_trial import bounds, put, sha
from lab.piano_normal_contact_audit import Q, controls, interval_eval


def run(bundle, out):
    out.mkdir(parents=True, exist_ok=False)
    protocol=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(json.loads(protocol.read_text()))
    ci=KeyBoundaryIntervals(g.rig,g.rotation,g.keyboard,dps=50)
    rows=json.loads((bundle/'ROWS.json').read_text())
    records=[]
    files={str(protocol):sha(protocol),str(bundle/'ROWS.json'):sha(bundle/'ROWS.json'),str(Path(__file__)):sha(Path(__file__))}
    for row in rows:
        if row['digit_kinematic_status']!='certified' or not row['solver_success']:
            continue
        op=bundle/row['name']/'OVERLAY.json'
        ov=json.loads(op.read_text());bp=Path(ov['base_candidate']);base=json.loads(bp.read_text())
        assert sha(bp)==ov['base_sha256']
        files[str(op)]=sha(op);files[str(bp)]=sha(bp)
        ids=ov['indices'];f=row['finger'];pitch=g.by_id[row['source']].pitch
        event=ov['times'][1]
        left=math.nextafter(event,math.inf)
        right=event+1e-6
        part=1
        # All changes in this bracket are on one original base segment and one
        # digit overlay segment. Exact Fraction controls avoid native refits.
        ib=max(i for i,t in enumerate(base['times'][:-1])if t<=left)
        assert right<base['times'][ib+1] and right<ov['times'][part+1]
        Bb,hb=controls(base,ib,range(len(base['coordinates'][0])))
        Bd,hd=controls(ov,part,range(len(ids)))
        from lab.piano_normal_contact_audit import restrict
        lb=(Q(left)-Q(base['times'][ib]))/hb
        rb=(Q(right)-Q(base['times'][ib]))/hb
        ld=(Q(left)-Q(ov['times'][part]))/hd
        rd=(Q(right)-Q(ov['times'][part]))/hd
        full=[restrict(b,lb,rb)for b in Bb]
        for idx,b in zip(ids,Bd):full[idx]=restrict(b,ld,rd)
        net=[[ci.iv.mpf(x.numerator)/x.denominator for x in b]for b in full]
        # Complete endpoint geometry including the policy ownership guards.
        ends=[]
        for t in (left,right):
            q=interval_eval(ci,base,t);digit=interval_eval(ci,ov,t)
            for idx,x in zip(ids,digit):q[idx]=x
            p=ci.pad(q,f);value=ci.signed_depth(p,pitch,0)
            ends.append(dict(time_s=t,surface_m=bounds(value),engaged=ci.engaged(p,pitch)))
        good_sign=all(x['engaged']for x in ends) and ends[0]['surface_m'][1]<0<ends[1]['surface_m'][0]
        rate=ci.classify_boundary(net,f,pitch,0,'increasing',ci.s(right)-ci.s(left),max_depth=18,max_cells=2047)
        reversed_rate=ci.classify_boundary(net,f,pitch,0,'decreasing',ci.s(right)-ci.s(left),max_depth=4,max_cells=63)
        assert good_sign and rate['status']=='certified'
        assert reversed_rate['status']=='witnessed_violation'
        rates=[c['raw_depth_rate_at_roots_per_s']for c in rate['cells']]
        r=dict(name=row['name'],bracket_s=[left,right],endpoint_signs=ends,rate_grade=rate,
            reversed_control=reversed_rate,one_original_segment=True,
            local_unique_zero_depth_crossing=True,
            approach_boundary_s=g.by_id[row['source']].start-g.spec.attack_lead,
            local_root_inside_allowed_approach=True,
            clipped_depth_not_C1_at_this_root=True,
            raw_depth_rate_at_local_root_per_s=[min(x[0]for x in rates),max(x[1]for x in rates)],
            whole_horizon_root_count_unresolved=True,full_safety_certified=False,performance_accepted=False)
        records.append(r)
    assert len(records)==2
    files={}
    for root in ('blockout','lab'):
        for p in Path(root).rglob('*.py'):files[str(p)]=sha(p)
    source_checks=0
    for historic in (Path('artifacts/realism/piano_anchored_contact_20261016_iteration36_v1'),bundle):
        files[str(historic/'SOURCES.json')]=sha(historic/'SOURCES.json')
        for p,h in json.loads((historic/'SOURCES.json').read_text()).items():
            assert sha(historic/'sources'/h)==sha(Path(p))==h,p
            source_checks+=1;files[p]=h
    for r in records:
        for endpoint in r['endpoint_signs']:
            assert all(math.isfinite(x)for x in endpoint['surface_m'])
        assert r['bracket_s'][0]>=r['approach_boundary_s']
    put(out/'CROSSINGS.json',records)
    # Explicit closure over source imports and all trial/audit receipts. Copies
    # are content addressed; later reports do not require trusting live files.
    for historical in (bundle,Path('artifacts/realism/piano_contact_pose_20261016_iteration37_audit_v3')):
        for p in historical.rglob('*.json'):
            if 'sources' not in p.parts:files[str(p)]=sha(p)
    (out/'sources').mkdir()
    for p,h in files.items():
        dst=out/'sources'/h
        if not dst.exists():dst.write_bytes(Path(p).read_bytes())
    put(out/'RESULT.json',dict(schema='contact-pose-local-crossing/v1',status='reported',local_brackets_certified=len(records),
        source_snapshot_bindings_checked=source_checks,source_mismatches=0,closure_bindings=len(files),
        reversed_controls_rejected=len(records),whole_horizon_uniqueness_certified=False,
        clipped_depth_nonC1_at_local_root=len(records),performance_accepted=False,input_hashes=files))
    print(json.dumps({k:v for k,v in json.loads((out/'RESULT.json').read_text()).items()if k!='input_hashes'},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.bundle,a.out)
