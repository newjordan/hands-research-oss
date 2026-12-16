"""Independent Decimal/native/emitter audit; never calls interval FK/classification.

Leaf topology and outward boxes are checked with exact Decimal arithmetic.
Native samples diagnose the interval exclusions; they do NOT prove all-box safety.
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
    args=ap.parse_args(); b=args.candidate
    load=lambda p:json.loads(p.read_text())
    hashes=load(b/'SOURCES.json')
    for name,digest in hashes.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
        assert hashlib.sha256((b/'sources'/digest).read_bytes()).hexdigest()==digest,name
    root=Path('artifacts/realism')
    g=graph_from_protocol(load(root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json'))
    target=np.array(load(b/'TARGET.json')['q']); ids=list(range(7,11))
    assert ids==list(range(3+g.rig.sl[1],3+g.rig.sl[2]))
    rng=np.random.default_rng(27015); failures=Counter(); count=0; reports=[]
    D=Decimal.from_float
    def topology(item):
        initial=item['initial_box']
        with localcontext() as ctx:
            ctx.prec=80
            h=D(item['end'])-D(item['time'])
            for j in ids:
                V,A=D(float(g.limits.speed[j])),D(float(g.limits.acceleration[j]))
                radius=A*h*h/2 if h<=V/A else V*h-V*V/(2*A)
                lo=max(D(float(g.limits.lower[j])),D(float(target[j]))-radius)
                hi=min(D(float(g.limits.upper[j])),D(float(target[j]))+radius)
                assert D(initial[j][0])<=lo<=hi<=D(initial[j][1])
            leaf={x['route']:x for x in item['leaves']}
            split={x['route']:x for x in item['splits']}
            assert len(leaf)==len(item['leaves']) and len(split)==len(item['splits'])
            assert set(leaf).isdisjoint(split)
            seen=set()
            def visit(route,domain):
                assert route not in seen;seen.add(route)
                if route in leaf:
                    x=leaf[route];assert x['status']=='excluded'
                    for j,(a,z) in enumerate(domain):
                        assert D(x['box'][j][0])<=a<=z<=D(x['box'][j][1])
                    return
                x=split[route];j=x['coordinate'];a,z=map(D,x['midpoint'])
                left,right=list(domain),list(domain)
                # Recorded split brackets are outward. Contract left to midpoint
                # lower and right to midpoint upper; their gap is covered by both
                # actual children only up to the exact split. Instead partition
                # at the lower bracket endpoint: right may need one extra ULP of
                # serialization. Reconstruct the exact midpoint recursively from
                # the exact Decimal original bounds and compare children below.
                lo,hi=domain[j];m=(lo+hi)/2
                assert a<=m<=z
                left[j]=(lo,m);right[j]=(m,hi)
                visit(route+'L',left);visit(route+'R',right)
            # Reconstruct exact initial rate envelope, not outward float display.
            domain=[(D(float(z)),D(float(z))) for z in target]
            for j in ids:
                V,A=D(float(g.limits.speed[j])),D(float(g.limits.acceleration[j]))
                radius=A*h*h/2 if h<=V/A else V*h-V*V/(2*A)
                domain[j]=(max(D(float(g.limits.lower[j])),D(float(target[j]))-radius),
                           min(D(float(g.limits.upper[j])),D(float(target[j]))+radius))
            visit('',domain)
            assert seen==set(leaf)|set(split)
            assert len(split)+len(leaf)==item['evaluated_cells']
    def native(q,expect_collision,upper_bound=None):
        nonlocal count
        rr,rp,pads,samples,_=g._geometry(q)
        section=samples[1][-1]
        assert section[0]==2 and section[1]==1.
        only=[[],[section],[],[],[]]
        # Lowering every OTHER permitted key as far as possible minimizes the
        # heightfield. The selected index has no pressing permission/exemption.
        residual=np.asarray(piano._key_env({69:1.},[False]*5,rig=g.rig,
                         pressing_keys=[None]*5)(only,rr,rp))
        upper=float(residual[0]);margin=g.spec.environment_tolerance-upper
        if expect_collision and not upper>g.spec.environment_tolerance:
            failures['native upper residual did not violate']+=1
        if upper_bound is not None and margin>upper_bound+1e-11:
            failures['native margin above interval displayed upper (1e-11 diagnostic)']+=1
        x=np.r_[q[:3],np.zeros(3),q[3:]]
        _,_,points=g.rig.points(x,g.rotation)
        pads=g.rig.effectors(points,g.rig._rots)
        act=[(69,g.keyboard[69]['x'],g.keyboard[69]['top'])]+[None]*4
        solved={g.side:(x,rr,rp,points,[True]+[False]*4,pads,q[:3],[0.]*5)}
        depths,_=piano._solved_key_depth({g.side:dict(act=[act])},0,solved,g.keyboard)
        if set(depths)-{69}:failures['emitter emitted forbidden key']+=1
        count+=1
        return upper
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
        for name in ('REVERSE_0.030001.json','REVERSE_0.035000.json'):
            item=load(b/name);assert item['status']=='certified_infeasible'
            assert item['time']<g.by_id[16].start-g.spec.attack_lead
            assert item['possible_other_pitches']==[69]
            topology(item);total=0;min_upper=float('inf')
            for leaf in item['leaves']:
                assert leaf['reason']=='forced_unpermitted_upper_key_collision'
                assert leaf['upper_margin']<0
                box=np.array(leaf['box']);lo,hi=box[:,0],box[:,1]
                # Locked values use the frozen target, not the outer float box.
                for u in [(.5,)*4]+list(itertools.product((0.,1.),repeat=4)):
                    q=target.copy();q[ids]=lo[ids]+(hi[ids]-lo[ids])*np.array(u)
                    min_upper=min(min_upper,native(q,True,leaf['upper_margin']));total+=1
            box=np.array(item['initial_box']);lo,hi=box[:,0],box[:,1]
            for u in rng.uniform(0,1,(512,4)):
                q=target.copy();q[ids]=lo[ids]+(hi[ids]-lo[ids])*u
                min_upper=min(min_upper,native(q,True));total+=1
            reports.append(dict(file=name,leaf_topology_and_decimal_envelope_checked=True,
                leaves=len(item['leaves']),poses=total,minimum_native_upper_residual=min_upper,
                environment_tolerance=g.spec.environment_tolerance))
        assert load(b/'CONTROLS.json')['budget']['status']=='unresolved'
        assert load(b/'CONTROLS.json')['hover_target']['status']=='unresolved'
        # A valid hovering counter-target must not be called a forbidden pose.
        hover=np.array(load(root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json')['coordinates'][0])
        assert native(hover,False)<=g.spec.environment_tolerance
        # The ORIGINAL stationary target remains valid when both duties/keys are
        # actually permitted. This isolates the earlier permission obstruction.
        assert not g.geometry_reasons(g.by_id[16].start,target,((15,0),(16,1)),((15,0),(16,1)))
        x=np.r_[target[:3],np.zeros(3),target[3:]]
        rr,rp,pts=g.rig.points(x,g.rotation);pads=g.rig.effectors(pts,g.rig._rots)
        act=[(p,g.keyboard[p]['x'],g.keyboard[p]['top']) for p in (69,71)]+[None]*3
        solved={g.side:(x,rr,rp,pts,[True,True,False,False,False],pads,target[:3],[0.]*5)}
        depths,_=piano._solved_key_depth({g.side:dict(act=[act])},0,solved,g.keyboard)
        assert set(depths)=={69,71} and min(depths.values())>=g.spec.minimum_hold_depth
        count+=1
    assert not failures,failures
    result=dict(status='reported',native_emitter_pose_evaluations=count,failures=dict(failures),
        diagnostics=reports,source_hashes_checked=len(hashes),static_target_emitted_depths=depths,
        source_manifest_sha256=hashlib.sha256((b/'SOURCES.json').read_bytes()).hexdigest(),
        replay_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        dense_replay_is_certificate=False,full_handoff_certified=False,performance_accepted=False)
    with (b/'INDEPENDENT.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print('TERMINAL_REST_INDEPENDENT_REPLAY_OK',json.dumps(result),flush=True)


if __name__=='__main__':
    main()
