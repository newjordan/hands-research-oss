"""Independent rational-point audit of upper-key covers (not full recertification).

Does not import the new compensated/centered evaluators or their Taylor algebra.
Reconstructs the nonlinear wrist, world pad, ownership, inferred depth and all
12 sections via pre-existing second-order FK and UpperKeyIntervals. Heightfield
predicate code IS shared. Native binary64 comparisons are diagnostics only.
"""
import argparse
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path

import numpy as np
from blockout.rig.interval_pad_acceleration import PadAccelerationIntervals
from blockout.rig.interval_upper import UpperKeyIntervals
from blockout.rig_qa import pad_on_key, key_surface
from lab.piano_free_entry_replay import exact, at, rat
import hashlib
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(bundle, cover_path, out):
    if out.exists():
        raise FileExistsError(out)
    cover = json.loads(cover_path.read_text())
    bindings = dict(cover['bindings'])
    for p,h in json.loads((bundle/'SOURCES.json').read_text()).items():
        if p in bindings and bindings[p] != h:
            raise ValueError('conflicting source binding: '+p)
        bindings[p]=h
        if digest(bundle/'sources'/h) != h:
            raise ValueError('stale original source blob')
    bindings[str(cover_path)] = digest(cover_path)
    bindings[str(Path(__file__).relative_to(Path.cwd()))] = digest(__file__)
    bindings['lab/piano_free_entry_replay.py'] = digest('lab/piano_free_entry_replay.py')
    for p,h in bindings.items():
        if digest(p)!=h:
            raise ValueError('stale source: '+p)
    proposal = json.loads((bundle/'PROPOSAL_0.json').read_text())
    inp = json.loads((bundle/'INPUT.json').read_text())
    g = graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ci = PadAccelerationIntervals(g.rig,g.rotation,g.keyboard,dps=75)
    upper = UpperKeyIntervals(g.rig,g.rotation,g.keyboard,g.piano,dps=75)
    upper.iv = ci.iv
    ac = [[[exact(x) for x in channel] for channel in np.array(part).T]
          for part in proposal['angular_coefficients']]
    dc = [[exact(r[0]) for r in part] for part in proposal['depth_coefficients']]
    base = [ci.s(x) for x in inp['reference']]
    base[:3] = [ci.s(0)]*3
    entry = base.copy(); entry[3:7] = [rat(ci.iv,c[0]) for c in ac[0]]
    zero = [ci.s(0)]*len(base)
    p0 = ci.pad_jet(entry,zero,zero,0)
    anchor = [ci.s(inp['pad_xy'][j])-p0[j].x for j in range(2)]
    key=g.keyboard[69]
    parity_max=0.; native_scalar_checks=0
    def values(i,u,permitted):
        nonlocal parity_max, native_scalar_checks
        q=base.copy(); q[3:7] = [rat(ci.iv,at(c,u)) for c in ac[i]]
        raw = ci.pad_jet(q,zero,zero,0)
        d=rat(ci.iv,at(dc[i],u))/ci.s(inp['travel'])
        lever=ci.s(.010)*(ci.s(key['y0'])+ci.s(key['l'])-raw[1].x-anchor[1])/ci.s(key['l'])
        q[:3]=anchor+[ci.s(key['top'])-d*lever-raw[2].x]
        allowed=[69 if permitted else None,None,None,None,None]
        depths,ownership=upper.moving_keys(q,allowed)
        sections=upper.sections(q,0)
        result={f'upper:bone{i}:u{t:g}':upper.section_margin(0,section,g.spec.environment_tolerance,
                   depths,allowed,ownership) for section in sections for i,t,*_ in [section]}
        # Separate native binary64 FK, effector/QA depth and _key_env route.
        pose=np.array([(float(x.a)+float(x.b))/2 for x in q])
        W,H=g.rig.bases(g.rotation,pose[:3])[0]; ch=g.rig.chains[0]
        points,rots=ch.fk(W,H,pose[3:7]); samples=ch.samples(points,rots)
        pad=ch.effector(points,rots); own=permitted and pad_on_key(pad,key,g.keyboard)
        depth=float(np.clip((key['top']-pad[2])/max(key['top']-key_surface(key,pad[1],1.),1e-9),0.,1.)) if own else 0.
        env=g.piano._key_env({69:depth} if own else {},[own,False,False,False,False],
                            rig=g.rig,pressing_keys=[69 if own else None,None,None,None,None])
        residual=np.asarray(env([samples,[],[],[],[]],g.rotation,pose[:3]))[:12]
        expected=np.array([g.spec.environment_tolerance-(float(v.a)+float(v.b))/2 for v in result.values()])
        parity_max=max(parity_max,float(abs(residual-expected).max())); native_scalar_checks+=12
        return result,residual
    rows=[]; points=0; checks=0; minimum=None
    for part in cover['rows']:
        i=part['span']; cursor=F(0); fractions=Counter(); rowpoints=0
        for cell in part['cells']:
            lo,hi=exact(cell['start']),exact(cell['end'])
            if lo!=cursor or not lo<hi<=1:
                raise ValueError('partition gap/overlap')
            cursor=hi; fractions[cell['status']]+=hi-lo
            if cell['status']!='certified':
                raise ValueError('main candidate is not fully certified')
            for u in (lo,(lo+hi)/2,hi):
                m,native=values(i,u,True); points+=1; rowpoints+=1
                if set(m)!=set(cell['lower_margins']):
                    raise ValueError('predicate mismatch')
                for name,lower in cell['lower_margins'].items():
                    if m[name].a<ci.s(lower).b:
                        raise ValueError('bound containment failed: '+name)
                    minimum=lower if minimum is None else min(minimum,lower); checks+=1
                if max(native)>g.spec.environment_tolerance+2e-12:
                    raise ValueError('native positive control mismatch')
        if cursor!=1 or any(fractions[k]!=exact(v) for k,v in part['partition_fraction'].items()):
            raise ValueError('partition sum mismatch')
        rows.append(dict(span=i,cells=len(part['cells']),rational_partition='1',points=rowpoints))
    entry=cover['entry_no_permission_left_limit']
    if entry['status']!='certified' or len(entry['cells'])!=1:
        raise ValueError('missing no-permission entry limit')
    m,_=values(0,F(0),False)
    for name,lower in entry['cells'][0]['lower_margins'].items():
        if m[name].a<ci.s(lower).b:
            raise ValueError('entry lower bound containment')
        checks+=1
    witnesses=[]
    for cell in cover['withheld_role_negative_control']['cells']:
        if cell['status']!='witnessed_violation':
            continue
        u=exact(cell['witness_fraction']); m,native=values(len(ac)-1,u,False)
        for name,(lo,hi) in cell['failed_margins'].items():
            if m[name].b>=0 or ci.s(lo).a>m[name].a or ci.s(hi).b<m[name].b:
                raise ValueError('negative control not independently confirmed: '+name)
        if max(native)<=g.spec.environment_tolerance:
            raise ValueError('native negative control failed to reject')
        witnesses.append(dict(span=len(ac)-1,u=str(u),failed_margins={
            k:[float(v.a),float(v.b)] for k,v in m.items() if v.b<0},
            native_max_residual_m=float(max(native))))
    if not witnesses or parity_max>2e-12:
        raise ValueError('missing control or native parity discrepancy')
    for p,h in bindings.items():
        if digest(p)!=h:
            raise ValueError('source changed during audit: '+p)
    result=dict(schema='compensated-upper-independent-point-audit/v1',dps=75,
        partitions=rows,certified_leaf_points=points,entry_points=1,
        lower_margin_containment_checks=checks,mismatches=0,minimum_saved_lower_margin_m=minimum,
        independently_confirmed_withheld_role_witnesses=witnesses,
        native_scalar_comparisons=native_scalar_checks,native_max_discrepancy_m=parity_max,
        bindings=bindings,source_mismatches=0,performance_accepted=False,
        scope='every covering leaf endpoint and midpoint, plus entry and negative control; NOT a second all-time proof; upper heightfield/policy evaluator shared')
    with out.open('x') as f:
        f.write(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('bindings',)},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle',type=Path,required=True)
    p.add_argument('--cover',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(); run(a.bundle,a.cover,a.out)
