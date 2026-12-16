"""Independent exact-rational coverage and native geometry/emitter diagnostics.

Does not import interval_timing_compatibility or any interval classifier. Exact
rational topology proves coverage of the declared endpoint and backward boxes;
native leaf replay is diagnostic, not proof of continuous interval geometry.
"""
import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
import itertools
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np

from blockout import piano
from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_handoff_trial import archive, put
from lab.piano_pose_slack_trial import graph_from_protocol


def dyadic(a):
    sign, man, exp, bits = a
    assert sign in (0,1) and man >= 0 and man.bit_length() == bits
    return (-1 if sign else 1)*F(man)*(F(2)**exp)


def exact_box(a):
    return [(dyadic(l),dyadic(u)) for l,u in a]


def visit_tree(tree, domain, ids, leaf_visit):
    leaves = {x['route']:x for x in tree['leaves']}
    splits = {x['route']:x for x in tree['splits']}
    assert len(leaves)==len(tree['leaves']) and len(splits)==len(tree['splits'])
    assert not set(leaves)&set(splits)
    seen=set()
    def visit(route, box):
        assert route not in seen
        seen.add(route)
        if route in leaves:
            leaf_visit(leaves[route],box)
            return
        assert route in splits
        node=splits[route];j=node['coordinate'];cut=dyadic(node['cut_exact'])
        assert j in ids and box[j][0]<cut<box[j][1]
        left,right=list(box),list(box)
        left[j]=(box[j][0],cut);right[j]=(cut,box[j][1])
        visit(route+'L',left);visit(route+'R',right)
    visit('',domain)
    assert seen==set(leaves)|set(splits)


def main():
    if not __debug__:
        raise RuntimeError("audit requires assertions enabled; refuses optimized Python")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if (os.environ.get('HAND_SCALE')!='.7284' or
            any(k.startswith('RIG_')or k in('HAND_MODEL','PIANO_OVR')for k in os.environ)):
        raise ValueError('frozen scale/no overrides required')
    load=lambda p:json.loads(p.read_text())
    b=a.candidate;hashes=load(b/'SOURCES.json')
    for name,digest in hashes.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
        assert hashlib.sha256((b/'sources'/digest).read_bytes()).hexdigest()==digest,name
    root=Path.cwd().resolve()
    required=set()
    required.update(str(b/name) for name in ('QUERY.json','RESULT.json','SUMMARY.json'))
    required.add('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    for module in tuple(sys.modules.values()):
        filename=getattr(module,'__file__',None)
        if filename:
            src=Path(filename).resolve()
            if src.is_relative_to(root) and src.suffix=='.py' and str(src)!=str(Path(__file__).resolve()):
                required.add(str(src.relative_to(root)))
    assert required <= set(hashes),sorted(required-set(hashes))
    query,result=load(b/'QUERY.json'),load(b/'RESULT.json')
    assert result['status']=='certified_infeasible' and not result['unresolved_leaves']
    proto=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(load(proto));q=np.asarray(query['reference'],dtype=np.float64)
    n=len(g.limits.lower)
    assert q.shape==(n,) and np.isfinite(q).all()
    assert len(query['lower'])==len(query['upper'])==n
    assert all(np.isfinite(query[k]).all() for k in ('lower','upper'))
    assert len(result['initial_box_exact'])==n
    assert all(len(pair)==2 for pair in result['initial_box_exact'])
    ids=result['digit_indices'];assert ids==list(range(7,11))
    exact=exact_box(result['initial_box_exact'])
    assert all(l<=u for l,u in exact)
    assert exact==[(F(l),F(u))for l,u in zip(query['lower'],query['upper'])]
    assert query['source']==16 and query['finger']==1 and query['pitch']==71
    assert query['onset']==g.by_id[16].start and query['minimum_depth']==g.spec.minimum_hold_depth
    assert query['contact_tolerance']==g.spec.contact_tolerance
    assert query['hitpad']==list(g.piano.hitpad(71,1,False))
    for k in ('lower','upper','speed','acceleration'):
        assert query['limits'][k]==list(getattr(g.limits,k))
    assert result['time']==query['time'] and result['onset']==query['onset']
    assert result['minimum_depth']==query['minimum_depth'] and result['contact_tolerance']==query['contact_tolerance']
    assert result['hitpad']==query['hitpad'] and result['pitch']==71 and result['finger']==1
    h=F(query['onset'])-F(query['time']);assert h>0
    for j in range(len(q)):
        if j not in ids:assert exact[j]==(F(float(q[j])),F(float(q[j])))
    trees={t['endpoint_route']:t for t in result['guard_trees']}
    assert len(trees)==len(result['guard_trees'])
    replay=[];endpoint_leaves=0;guard_leaves=0
    def endpoint_leaf(leaf,box):
        nonlocal endpoint_leaves,guard_leaves
        endpoint_leaves+=1
        assert leaf['status']=='excluded'
        # This audit deliberately admits only the constructive all-earlier-guard
        # exclusion, not unrelated or unevaluated endpoint-contact exclusions.
        assert leaf['reason']=='forced_earlier_owned_half_depth'
        t=trees[leaf['route']];assert t['status']=='excluded'
        assert len(t['initial_box_exact'])==n
        tube=exact_box(t['initial_box_exact'])
        assert all(l<=u for l,u in tube)
        for j in range(len(q)):
            lo,hi=box[j]
            if j in ids:
                v=F(query['limits']['speed'][j])
                lo=max(F(query['limits']['lower'][j]),lo-v*h)
                hi=min(F(query['limits']['upper'][j]),hi+v*h)
            assert tube[j][0]<=lo<=hi<=tube[j][1]
        def guard_leaf(node,cell):
            nonlocal guard_leaves
            assert node['status']=='excluded' and node['reason']=='forced_owned_half_depth'
            guard_leaves+=1;replay.append(cell)
        visit_tree(t,tube,ids,guard_leaf)
    visit_tree(result,exact,ids,endpoint_leaf)
    assert endpoint_leaves==result['excluded_leaves']
    assert set(trees)=={x['route']for x in result['leaves']}
    failures=Counter();count=0;min_margin=float('inf');min_depth=1.
    sites=[(.5,)*len(ids)]+list(itertools.product((0.,1.),repeat=len(ids)))
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
        for ix,cell in enumerate(replay):
            for site in sites:
                z=q.copy()
                for j,u in zip(ids,site):
                    l,r=cell[j];z[j]=float(l+F(u)*(r-l))
                rr,rp,pads,_,_=g._geometry(z);pad=pads[1]
                assert np.isfinite(z).all() and np.isfinite(pad).all()
                if not pad_on_key(pad,g.keyboard[71],g.keyboard):failures['ownership']+=1
                margin=key_surface(g.keyboard[71],pad[1],.5)-pad[2]
                assert np.isfinite(margin)
                min_margin=min(min_margin,float(margin))
                if margin<=0:failures['half_depth']+=1
                full=np.r_[z[:3],np.zeros(3),z[3:]]
                _,_,points=g.rig.points(full,g.rotation)
                act=[(69,g.keyboard[69]['x'],g.keyboard[69]['top']),
                     (71,g.keyboard[71]['x'],g.keyboard[71]['top'])]+[None]*3
                depths,_=piano._solved_key_depth({g.side:dict(act=[act])},0,
                    {g.side:(full,rr,rp,points,[True,True,False,False,False],pads,z[:3],[0.]*5)},g.keyboard)
                depth=float(depths.get(71,0.))
                assert np.isfinite(depth)
                min_depth=min(min_depth,depth)
                if depth<=.5:failures['actual_emitter_half_depth']+=1
                count+=1
            if (ix+1)%2000==0:print('TIMING_REGION_AUDIT_PROGRESS',ix+1,count,flush=True)
    assert count>0 and np.isfinite(min_margin) and np.isfinite(min_depth)
    assert not failures,dict(failures)
    a.out.mkdir(parents=True,exist_ok=False)
    audit=dict(status='reported',source_references_checked=len(hashes),
        exact_rational_endpoint_cover_checked=True,exact_rational_speed_tube_checked=True,
        optimized_python_refused=True,native_finiteness_checked=True,dimensions_checked=True,
        actual_imported_local_dependencies_bound=True,
        exact_rational_guard_cover_checked=True,endpoint_leaves=endpoint_leaves,
        guard_leaves=guard_leaves,native_emitter_pose_evaluations=count,
        failures=dict(failures),minimum_native_half_depth_excess_metres=min_margin,
        minimum_gated_emitted_depth=min_depth,independent_continuous_geometry_proof=False,
        sampled_replay_is_certificate=False,physical_note_on_certified=False,performance_accepted=False,
        input_sources_sha256=hashlib.sha256((b/'SOURCES.json').read_bytes()).hexdigest(),
        audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    put(a.out/'AUDIT.json',audit)
    archive(a.out,[proto,b/'QUERY.json',b/'RESULT.json',b/'SOURCES.json',Path(__file__)])
    print('TIMING_REGION_INDEPENDENT_AUDIT',json.dumps(audit),flush=True)


if __name__=='__main__':main()
