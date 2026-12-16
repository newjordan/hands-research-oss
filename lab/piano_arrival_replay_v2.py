"""Independent Decimal envelope/tree + native geometry/emitter audit.

Never imports the arrival interval implementation. Dense native samples diagnose
interval enclosures; they are not continuous-path or all-box feasibility proofs.
"""
import argparse
from collections import Counter
from decimal import Decimal, localcontext
import hashlib
import itertools
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from blockout import piano
from lab.piano_pose_slack_trial import graph_from_protocol


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate',required=True,type=Path)
    b=ap.parse_args().candidate
    load=lambda p:json.loads(p.read_text())
    hashes=load(b/'SOURCES.json')
    for name,digest in hashes.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
        assert hashlib.sha256((b/'sources'/digest).read_bytes()).hexdigest()==digest,name
    g=graph_from_protocol(load(Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')))
    # Limits are tuples; convert before digit-local fancy indexing.
    lower,upper=np.array(g.limits.lower),np.array(g.limits.upper)
    info=load(b/'TARGET.json');target=np.array(info['q']);ids=info['ids']
    assert ids==list(range(3+g.rig.sl[1],3+g.rig.sl[2]))
    D=Decimal.from_float
    def F(v,V,A,h):
        return v*h+A*h*h/2 if h<=(V-v)/A else V*h-(V-v)**2/(2*A)
    def exact_box(item):
        h=D(item['end'])-D(item['time'])
        domain=[(D(float(x)),D(float(x))) for x in target]
        for k,j in enumerate(ids):
            V,A=D(float(g.limits.speed[j])),D(float(g.limits.acceleration[j]))
            lo=max(D(float(g.limits.lower[j])),D(float(target[j]))-F(D(item['velocity_upper'][k]),V,A,h))
            hi=min(D(float(g.limits.upper[j])),D(float(target[j]))+F(-D(item['velocity_lower'][k]),V,A,h))
            domain[j]=(lo,hi)
        return domain
    def topology(item):
        with localcontext() as ctx:
            ctx.prec=90
            domain=exact_box(item)
            for j,(lo,hi) in enumerate(domain):
                assert lo<=hi
                assert D(item['initial_box'][j][0])<=lo<=hi<=D(item['initial_box'][j][1])
            leaf={x['route']:x for x in item['leaves']};split={x['route']:x for x in item['splits']}
            assert len(leaf)==len(item['leaves']) and len(split)==len(item['splits'])
            assert set(leaf).isdisjoint(split)
            seen=set()
            def visit(route,box):
                assert route not in seen;seen.add(route)
                if route in leaf:
                    x=leaf[route]
                    if item['status']=='certified_infeasible':assert x['status']=='excluded'
                    if x['status']=='excluded':
                        for j,(a,z) in enumerate(box):
                            assert D(x['box'][j][0])<=a<=z<=D(x['box'][j][1])
                    return
                x=split[route];j=x['coordinate'];a,z=map(D,x['midpoint'])
                left,right=list(box),list(box);lo,hi=box[j];m=(lo+hi)/2
                assert a<=m<=z
                left[j]=(lo,m);right[j]=(m,hi)
                visit(route+'L',left);visit(route+'R',right)
            visit('',domain)
            assert seen==set(leaf)|set(split)
            assert item['evaluated_cells']<=len(leaf)+len(split)
    count=0;failures=Counter();reports=[]
    def native(q,leaf=None):
        nonlocal count
        rr,rp,pads,samples,_=g._geometry(q)
        section=samples[1][-1]
        assert section[0]==2 and section[1]==1.
        residual=float(piano._key_env({69:1.},[False]*5,rig=g.rig,pressing_keys=[None]*5)([[],[section],[],[],[]],rr,rp)[0])
        if leaf is not None and leaf['reason']=='forced_unpermitted_upper_key_collision':
            if residual<=g.spec.environment_tolerance:failures['native residual did not violate']+=1
            if g.spec.environment_tolerance-residual>leaf['upper_margin']+1e-11:
                failures['native margin above interval upper;1e-11 diagnostic']+=1
        x=np.r_[q[:3],np.zeros(3),q[3:]]
        _,_,pts=g.rig.points(x,g.rotation);pads=g.rig.effectors(pts,g.rig._rots)
        act=[(69,g.keyboard[69]['x'],g.keyboard[69]['top'])]+[None]*4
        solved={g.side:(x,rr,rp,pts,[True]+[False]*4,pads,q[:3],[0.]*5)}
        depths,_=piano._solved_key_depth({g.side:dict(act=[act])},0,solved,g.keyboard)
        if set(depths)-{69}:failures['forbidden key emitted']+=1
        count+=1
        return residual
    rng=np.random.default_rng(28015)
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
        for case in load(b/'SUMMARY.json')['results']:
            item=load(b/(case['name']+'.json'))
            assert item['time']<g.by_id[16].start-g.spec.attack_lead
            assert item['possible_other_pitches']==[69]
            topology(item)
            minimum=float('inf');total=0
            for leaf in item['leaves']:
                if leaf['status']!='excluded':continue
                lo,hi=np.array(leaf['box']).T
                for u in [(.5,)*4]+list(itertools.product((0.,1.),repeat=4)):
                    q=target.copy();q[ids]=np.maximum(lower[ids],np.minimum(upper[ids],lo[ids]+(hi[ids]-lo[ids])*np.array(u)))
                    minimum=min(minimum,native(q,leaf));total+=1
            lo,hi=np.array(item['initial_box']).T
            for u in rng.uniform(0,1,(256,4)):
                q=target.copy();q[ids]=lo[ids]+(hi[ids]-lo[ids])*u
                minimum=min(minimum,native(q));total+=1
            reports.append(dict(name=case['name'],status=item['status'],leaf_topology_checked=True,
                poses=total,minimum_native_distal_residual=minimum))
            print('ARRIVAL_REPLAY_CASE',case['name'],total,minimum,flush=True)
        controls=load(b/'CONTROLS.json')
        for key in ('budget','broad','hover'):assert controls[key]['status']=='unresolved'
        assert controls['rest_tree_equal'] and controls['invalid_velocity_boxes_refused']==5
        topology(controls['rest'])
        empty=controls['empty']
        assert empty['exclusion_kind']=='rate_position_empty' and empty['status']=='certified_infeasible'
        with localcontext() as ctx:
            ctx.prec=90
            domain=exact_box(empty);j=empty['empty_coordinate']
            assert domain[j][0]>domain[j][1]
            assert D(empty['empty_bounds'][0])<=domain[j][0]
            assert D(empty['empty_bounds'][1])>=domain[j][1]
        # Frozen target remains unchanged; an almost-active bound is NOT equality.
        assert float(g.limits.upper[ids[0]]-target[ids[0]])==info['upper_bound_gap']
        assert info['upper_bound_exact_equal']==(info['upper_bound_gap']==0)
        # Broad speed box must include a native-safe counterpose for the SELECTED
        # distal section. This is NOT a valid hand pose, jet, or full path.
        lo,hi=np.array(controls['broad']['initial_box']).T
        q=target.copy();q[ids]=[.38,.75,1.08,.82]
        assert np.all(q[ids]>=lo[ids]) and np.all(q[ids]<=hi[ids])
        broad_residual=native(q)
        assert broad_residual<=g.spec.environment_tolerance
    assert not failures,failures
    result=dict(status='reported',native_emitter_pose_evaluations=count,failures=dict(failures),
        cases=reports,source_hashes_checked=len(hashes),
        broad_control_distal_residual=broad_residual,
        source_manifest_sha256=hashlib.sha256((b/'SOURCES.json').read_bytes()).hexdigest(),
        replay_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        dense_replay_is_certificate=False,full_handoff_certified=False,performance_accepted=False)
    with (b/'INDEPENDENT.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print('ARRIVAL_INDEPENDENT_REPLAY_OK',json.dumps(result),flush=True)


if __name__=='__main__':
    main()
