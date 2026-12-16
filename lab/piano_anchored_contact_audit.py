"""Saved anchored-spline audit: Fraction leaf replay and timing obstructions.

Does not run the optimizer or the kinematic classifier. Frozen affine-normal
necessary bounds are recomputed by a different, direct Fraction derivation.
Native environment replay is diagnostic, NOT an interval collision certificate.
"""
import argparse
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path

import numpy as np

from blockout.rig.anchored_contact import anchor_window
from blockout.rig.interval_contact import ContactIntervals
from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_normal_contact_audit import controls,restrict,diff,margins,interval_eval
from lab.piano_normal_contact_trial import sha,put,nets,pose_at,bounds
from lab.piano_pose_slack_trial import graph_from_protocol


def Q(x):return F.from_float(float(x))


def run(bundle,out):
    out.mkdir(parents=True,exist_ok=False)
    sources=json.loads((bundle/'SOURCES.json').read_text())
    for p,h in sources.items():assert sha(Path(p))==sha(bundle/'sources'/h)==h,p
    protocol=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(json.loads(protocol.read_text()));ci=ContactIntervals(g.rig,g.rotation,g.keyboard)
    cases=json.loads((bundle/'CASES.json').read_text());rows=json.loads((bundle/'ROWS.json').read_text())
    assert len(rows)==len({r['name'] for r in rows})==44
    assert {p.name for p in bundle.iterdir() if p.is_dir() and (p/'OVERLAY.json').exists()}=={r['name'] for r in rows}
    nleaf=Counter();nrows=Counter();certified=[];geometry=[];early_witnesses=[]
    for row in rows:
        d=bundle/row['name'];ov=json.loads((d/'OVERLAY.json').read_text());bp=Path(ov['base_candidate'])
        base=json.loads(bp.read_text());assert sha(bp)==ov['base_sha256']
        ids=ov['indices'];assert ids==list(range(3+g.rig.sl[row['finger']],3+g.rig.sl[row['finger']+1]))
        assert ov['times'][0]==base['times'][0] and ov['times'][-1]==g.by_id[row['source']].start==base['times'][row['right_knot']]
        for k in ('coordinates','velocities','accelerations'):
            assert ov[k][0]==[base[k][0][j] for j in ids]
            assert ov[k][-1]==[base[k][row['right_knot']][j] for j in ids]
        assert ov['schema']=='native-digit-normal-contact-overlay/v1'
        part_status=[]
        for part,gr in enumerate(json.loads((d/'KINEMATICS.json').read_text())):
            B,h=controls(ov,part,range(len(ids)))
            assert h==Q(ov['times'][part+1])-Q(ov['times'][part])
            ordered=sorted(gr['cells'],key=lambda c:c['start']);end=F(0)
            for leaf in ordered:
                l,r=Q(leaf['start']),Q(leaf['end']);assert l==end and l<r<=1;end=r
                nleaf[leaf['status']]+=1
                if leaf['status']=='certified':
                    for j,bb in zip(ids,B):
                        cc=restrict(bb,l,r);hh=h*(r-l);v=diff(cc,hh);a=diff(v,hh)
                        assert min(cc)>=Q(g.limits.lower[j]) and max(cc)<=Q(g.limits.upper[j])
                        assert max(map(abs,v))<=Q(g.limits.speed[j])
                        assert max(map(abs,a))<=Q(g.limits.acceleration[j])
                elif leaf['status']=='witnessed_violation':
                    u=Q(leaf['witness_fraction']);assert u==(l+r)/2
                    found={}
                    for jj,(j,bb) in enumerate(zip(ids,B)):
                        v=diff(bb,h);a=diff(v,h)
                        def at(c):
                            while len(c)>1:c=[(1-u)*x+u*y for x,y in zip(c,c[1:])]
                            return c[0]
                        vals=margins(at(bb),at(v),at(a),(g.limits.lower[j],g.limits.upper[j],g.limits.speed[j],g.limits.acceleration[j]),jj+3)
                        for name,z in vals.items():
                            if z<0:found[name]=z
                    assert found
                    for name,bb in leaf['failing_margins'].items():
                        assert name in found and Q(bb[0])<=found[name]<=Q(bb[1])<0
                else:assert leaf['status']=='unresolved'
            assert end==1
            status='witnessed_violation' if any(c['status']=='witnessed_violation' for c in ordered) else 'unresolved' if any(c['status']=='unresolved' for c in ordered) else 'certified'
            assert status==gr['status'];part_status.append(status)
        status='witnessed_violation' if 'witnessed_violation' in part_status else 'unresolved' if 'unresolved' in part_status else 'certified'
        assert row['digit_kinematic_status']==status;nrows[status]+=1
        if status!='certified':continue
        certified.append(row['name']);bn,dn=nets(base),nets(ov)
        own=g.by_id[row['source']];permission=float(own.start-g.spec.attack_lead)
        sites=set(np.linspace(ov['times'][0],ov['times'][-1],129))|{permission,ov['times'][1],own.start}
        failures=Counter();before=after=0;peak=0.;best=None
        for t in sorted(sites):
            q=pose_at(base,bn,ov,dn,t)
            active=tuple((s,f) for s,f in base['roles'] if g.by_id[s].start<=t<=g.by_id[s].end)
            reasons=g.geometry_reasons(t,q,active,tuple(map(tuple,base['roles'])));failures.update(reasons)
            before+=int(t<permission and 'instrument envelope collision'in reasons)
            after+=int(t>=permission and 'instrument envelope collision'in reasons)
            rr,rp,pads,sections,_=g._geometry(q);depth={};keys=[None]*5
            for f,pad in enumerate(pads):
                allowed=[g.by_id[s].pitch for s,j in base['roles'] if j==f and g.by_id[s].start-g.spec.attack_lead<=t<=g.by_id[s].end+g.spec.release_tail]
                owned=[p for p in allowed if pad_on_key(pad,g.keyboard[p],g.keyboard)]
                if owned:
                    p=min(owned,key=lambda p:abs(pad[0]-g.keyboard[p]['x']));key=g.keyboard[p]
                    z=float(np.clip((key['top']-pad[2])/max(key['top']-key_surface(key,pad[1],1.),1e-9),0,1))
                    depth[p]=max(depth.get(p,0.),z);keys[f]=p
            peak=max(peak,float(np.max(g.piano._key_env(depth,[p is not None for p in keys],rig=g.rig,pressing_keys=keys)(sections,rr,rp))))
            # Find a non-infinitesimal early pad depression. Enclose the actual
            # composed polynomial, NOT the rounded native pose, below.
            if t<permission:
                pad=pads[row['finger']];raw=g.keyboard[own.pitch]['top']-pad[2]
                if best is None or raw>best[0]:best=(raw,t)
        assert failures['instrument envelope collision']>0
        assert not failures['source hold contact']
        geometry.append(dict(name=row['name'],sites=len(sites),failures=dict(failures),
            instrument_failures_before_permission=before,instrument_failures_at_or_after_permission=after,
            maximum_native_environment_residual_m=peak,environment_tolerance_m=g.spec.environment_tolerance,
            native_replay_is_diagnostic=True))
        if best is not None:
            _,t=best;q=interval_eval(ci,base,t);digit=interval_eval(ci,ov,t)
            for j,x in zip(ids,digit):q[j]=x
            pad=ci.pad(q,row['finger']);key=g.keyboard[own.pitch];raw=ci.s(key['top'])-pad[2]
            mm,occ=ci.margins(pad,own.pitch,g.piano.hitpad(own.pitch,row['finger'],False),0.,g.spec.contact_tolerance)
            ownership=all(mm[k].a>=0 for k in ('x_left','x_right','y_front','y_rear')) and all(x for x,_ in occ)
            if raw.a>0 and ownership:
                early_witnesses.append(dict(name=row['name'],time_s=t,permission_start_s=permission,
                    raw_unallowed_pad_penetration_m=bounds(raw),ownership_certified=True,
                    interval_composed_curve=True,instrument_section_collision_certified=False))
    timing=[]
    for case in cases:
        base=json.loads(Path(case['base_candidate']).read_text());ids=case['indices'];anchor=case['held_anchor_knot']
        q=[case['contact_pose'][j] for j in ids];r=[base['coordinates'][anchor][j] for j in ids]
        v=[base['velocities'][anchor][j] for j in ids];A=[g.limits.acceleration[j] for j in ids];J=case['gradient']
        anchor_t=base['times'][anchor];permission=float(anchor_t-g.spec.attack_lead)
        T=Q(anchor_t)-Q(permission);eps=1e-10
        got=anchor_window(J,q,r,v,A,T,normal_speed_cap=eps)
        jj,qq,rr,vv,aa=[list(map(Q,x)) for x in (J,q,r,v,A)]
        D=abs(sum(j*(b-a)for j,a,b in zip(jj,qq,rr)))
        B=sum(abs(j)*a for j,a in zip(jj,aa));V=abs(sum(j*w for j,w in zip(jj,vv)))
        expected=min(Q(eps)*T+B*T*T/2,(Q(eps)+V)*T/2+B*T*T/4)-D
        assert F(got['necessary_slack_m']['exact'])==expected<0
        # Broad windows and enormous event speed caps must NOT yield feasibility.
        assert anchor_window(J,q,r,v,A,1.)['status']=='unresolved'
        assert anchor_window(J,q,r,v,A,T,normal_speed_cap=1.)['status']=='unresolved'
        timing.append(dict(case=case['case'],permission_start_s=permission,held_anchor_s=anchor_t,
            **got,independent_fraction_replay=True))
    # Fail-closed input checks are part of this audit, not a test-suite claim.
    bad=0
    for kwargs in (dict(window=0.),dict(normal_speed_cap=-1.),dict(gradient=[0.]*4),dict(acceleration_limits=[0.]*4)):
        args=dict(gradient=J,contact_pose=q,anchor_pose=r,anchor_velocity=v,acceleration_limits=A,window=T)
        args.update(kwargs)
        try:anchor_window(**args)
        except ValueError:bad+=1
    assert bad==4
    put(out/'TIMING_EXCLUSIONS.json',timing);put(out/'GEOMETRY_REPLAY.json',geometry);put(out/'EARLY_PAD_WITNESSES.json',early_witnesses)
    evidence=[p for p in bundle.rglob('*.json')]+[Path(__file__),Path('blockout/rig/anchored_contact.py')]
    bindings={str(p):sha(p)for p in evidence};put(out/'EVIDENCE_BINDINGS.json',bindings)
    (out/'sources').mkdir()
    for p,h in bindings.items():
        blob=out/'sources'/h
        if not blob.exists():blob.write_bytes(Path(p).read_bytes())
        assert sha(blob)==h
    summary=dict(schema='held-anchored-normal-contact-audit/v1',status='reported',rows=len(rows),
        source_bindings=len(sources),audit_evidence_bindings=len(bindings),source_mismatches=0,
        row_status_counts=dict(nrows),leaf_status_counts=dict(nleaf),arithmetic_mismatches=0,coverage_gaps=0,
        exact_anchor_jet_identity_rows=len(rows),unmodified_suffix_uses_base_no_refit=True,
        certified_digit_rows=certified,geometry_replay_sites=sum(x['sites']for x in geometry),
        held_contact_failures_in_geometry_replay=sum(x['failures'].get('source hold contact',0)for x in geometry),
        certified_digit_rows_rejected_by_native_instrument_gate=len(geometry),
        certified_early_proxy_penetration_witnesses=len(early_witnesses),
        fixed_affine_family_timing_exclusions=len(timing),bad_input_controls_rejected=bad,
        full_safety_certified=False,exact_contact_certified=False,grace_calibrated=False,
        native_roundoff_certified=False,performance_accepted=False,production_motion_changed=False)
    put(out/'AUDIT.json',summary);print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.bundle,a.out)
