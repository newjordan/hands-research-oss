"""Decimal tree/envelope and native half-depth audit; no interval classifier imports."""
import argparse
from collections import Counter
from decimal import Decimal,localcontext
import hashlib
import itertools
import json
import os
from pathlib import Path
from unittest.mock import patch

import numpy as np

from blockout import piano
from blockout.rig_qa import pad_on_key,key_surface
from lab.piano_handoff_trial import archive,put
from lab.piano_pose_slack_trial import graph_from_protocol


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284':raise ValueError('frozen scale required')
    load=lambda p:json.loads(p.read_text())
    b=a.candidate;hashes=load(b/'SOURCES.json')
    for name,digest in hashes.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
        assert hashlib.sha256((b/'sources'/digest).read_bytes()).hexdigest()==digest,name
    proto=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(load(proto));target=load(b/'TARGET.json');q=np.array(target['q'])
    x=load(b/'LEAD_0.001.json');ids=np.arange(7,11)
    assert x['status']=='certified_infeasible' and x['unresolved_leaves']==0
    assert x['excluded_leaves']==len(x['leaves'])==8391
    assert x['end']==target['time']==g.by_id[16].start
    assert x['velocity_lower']==[-12.]*4 and x['velocity_upper']==[12.]*4
    assert x['environment_tolerance'] is None and x['possible_other_pitches']==[]
    assert not x['digit_has_no_permission_assumed']
    D=Decimal.from_float
    with localcontext()as ctx:
        ctx.prec=90
        h=D(x['end'])-D(x['time']);assert 0<h<D(.001000000001)
        domain=[(D(float(v)),D(float(v)))for v in q]
        # For unrestricted terminal speed, reverse displacement is exactly V*h.
        # Acceleration cannot shrink this necessary box since v=+/-V is allowed.
        for j in ids:
            v=D(float(g.limits.speed[j]));domain[j]=(max(D(float(g.limits.lower[j])),D(float(q[j]))-v*h),
                min(D(float(g.limits.upper[j])),D(float(q[j]))+v*h))
        for j,(lo,hi)in enumerate(domain):assert D(x['initial_box'][j][0])<=lo<=hi<=D(x['initial_box'][j][1])
        leaves={n['route']:n for n in x['leaves']};splits={n['route']:n for n in x['splits']}
        assert len(leaves)==len(x['leaves'])and len(splits)==len(x['splits'])
        assert not set(leaves)&set(splits);seen=set()
        def visit(route,box):
            assert route not in seen;seen.add(route)
            if route in leaves:
                z=leaves[route];assert z['status']=='excluded'and z['reason']=='forced_forbidden_half_depression'
                for j,(l,u)in enumerate(box):assert D(z['box'][j][0])<=l<=u<=D(z['box'][j][1])
                return
            z=splits[route];j=z['coordinate'];assert j in ids
            lo,hi=box[j];mid=(lo+hi)/2;assert D(z['midpoint'][0])<=mid<=D(z['midpoint'][1])
            L,R=list(box),list(box);L[j]=(lo,mid);R[j]=(mid,hi)
            visit(route+'L',L);visit(route+'R',R)
        visit('',domain);assert seen==set(leaves)|set(splits)
    failures=Counter();count=0;minimum_margin=float('inf');minimum_depth=1.
    lower,upper=np.array(g.limits.lower),np.array(g.limits.upper)
    sites=[(.5,)*4]+list(itertools.product((0.,1.),repeat=4))
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
        for ix,leaf in enumerate(x['leaves']):
            lo,hi=np.array(leaf['box']).T
            for u in sites:
                z=q.copy();z[ids]=np.maximum(lower[ids],np.minimum(upper[ids],lo[ids]+(hi[ids]-lo[ids])*u))
                rr,rp,pads,_,_=g._geometry(z);pad=pads[1]
                if not pad_on_key(pad,g.keyboard[71],g.keyboard):failures['ownership']+=1
                margin=key_surface(g.keyboard[71],pad[1],.5)-pad[2]
                minimum_margin=min(minimum_margin,float(margin))
                if margin<=0:failures['half_depth']+=1
                full=np.r_[z[:3],np.zeros(3),z[3:]];_,_,points=g.rig.points(full,g.rotation)
                act=[(69,g.keyboard[69]['x'],g.keyboard[69]['top']),(71,g.keyboard[71]['x'],g.keyboard[71]['top'])]+[None]*3
                depths,_=piano._solved_key_depth({g.side:dict(act=[act])},0,
                    {g.side:(full,rr,rp,points,[True,True,False,False,False],pads,z[:3],[0.]*5)},g.keyboard)
                depth=float(depths.get(71,0.));minimum_depth=min(minimum_depth,depth)
                if depth<=.5:failures['actual_emitter_half_depth']+=1
                count+=1
            if(ix+1)%2000==0:print('ENDPOINT_HALF_DEPTH_AUDIT_PROGRESS',ix+1,count,flush=True)
    assert not failures,dict(failures)
    a.out.mkdir(parents=True,exist_ok=False)
    result=dict(status='reported',conditional_grade=x['status'],leaf_topology_checked=True,
        decimal_full_speed_reverse_box_checked=True,excluded_leaves=len(leaves),
        native_emitter_pose_evaluations=count,failures=dict(failures),minimum_native_half_depth_margin_metres=minimum_margin,
        minimum_gated_emitted_depth=minimum_depth,source_hashes_checked=len(hashes),
        source_manifest_sha256=hashlib.sha256((b/'SOURCES.json').read_bytes()).hexdigest(),
        result_sha256=hashlib.sha256((b/'LEAD_0.001.json').read_bytes()).hexdigest(),
        audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        dense_replay_is_certificate=False,hardware_roundoff_certified=False,
        threshold_acoustically_calibrated=False,performance_accepted=False)
    put(a.out/'AUDIT.json',result);archive(a.out,[proto,b/'LEAD_0.001.json',b/'SOURCES.json',b/'TARGET.json',Path(__file__)])
    print('ENDPOINT_HALF_DEPTH_INDEPENDENT_AUDIT',json.dumps(result),flush=True)


if __name__=='__main__':main()
