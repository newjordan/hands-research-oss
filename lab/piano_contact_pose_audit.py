"""Independent receipt replay: Fraction kinematics and composed-curve geometry.

No optimizer rerun, no solver-success admission, no native rounded-pose contact
substitution. Exact-real polynomial convention freezes binary64 durations.
"""
import argparse
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path
import numpy as np

from blockout.rig.interval_contact import ContactIntervals
from blockout.rig.interval_key_boundary import KeyBoundaryIntervals
from blockout.rig.interval_pad_acceleration import PadAccelerationIntervals
from lab.piano_normal_contact_trial import bounds, midpoint, sha, put
from lab.piano_normal_contact_audit import Q, controls, split, restrict, diff, margins, interval_eval, point
from lab.piano_pose_slack_trial import graph_from_protocol


def audit(bundle, out):
    out.mkdir(parents=True, exist_ok=False)
    src=json.loads((bundle/'SOURCES.json').read_text())
    for p,h in src.items():
        assert sha(bundle/'sources'/h)==h, p
        # Current files are checked separately. A source frozen by a historical
        # trial may have subsequently changed; the snapshot is authoritative.
    drift=[p for p,h in src.items() if not Path(p).is_file() or sha(Path(p))!=h]
    protocol=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    assert sha(protocol)==src[str(protocol)]
    g=graph_from_protocol(json.loads(protocol.read_text()))
    ci=ContactIntervals(g.rig,g.rotation,g.keyboard,dps=50)
    di=KeyBoundaryIntervals(g.rig,g.rotation,g.keyboard,dps=50)
    ji=PadAccelerationIntervals(g.rig,g.rotation,g.keyboard,dps=50)
    rows=json.loads((bundle/'ROWS.json').read_text())
    assert len(rows)==16 and len({r['name'] for r in rows})==len(rows)
    leaves=cert=witness=geometry_sites=heldsites=jet_sites=0
    native_overlap=0
    derived=[];rejections=[];jetrecords=[];actual_geometry=Counter();contact_failures=[]
    all_files={str(protocol):sha(protocol),str(bundle/'SOURCES.json'):sha(bundle/'SOURCES.json')}
    for fn in ('ROWS.json','SUMMARY.json'):
        p=bundle/fn;all_files[str(p)]=sha(p)
    for row in rows:
        d=bundle/row['name'];ov=json.loads((d/'OVERLAY.json').read_text())
        basepath=Path(ov['base_candidate']);base=json.loads(basepath.read_text())
        assert sha(basepath)==ov['base_sha256']==src[str(basepath)]
        ids=ov['indices'];j=row['held_knot'];f=row['finger'];sid=row['source']
        assert ids==list(range(3+g.rig.sl[f],3+g.rig.sl[f+1]))
        assert ov['times'][0]==base['times'][0] and ov['times'][-1]==base['times'][j]
        assert ov['times'][1]==row['event_time_s']
        assert g.by_id[sid].start-g.spec.attack_lead<=ov['times'][1]<g.by_id[sid].start
        for k in ('coordinates','velocities','accelerations'):
            assert ov[k][0]==[base[k][0][i] for i in ids]
            assert ov[k][-1]==[base[k][j][i] for i in ids]
        grades=json.loads((d/'KINEMATICS.json').read_text());assert len(grades)==2
        for part,gr in enumerate(grades):
            B,h=controls(ov,part,range(len(ids)));edge=F(0);counts=Counter()
            for cell in gr['cells']:
                l,r=Q(cell['start']),Q(cell['end']);assert l==edge and l<r;edge=r;leaves+=1;counts[cell['status']]+=r-l
                ns=[]
                for b in B:
                    b=restrict(b,l,r);v=diff(b,h*(r-l));a=diff(v,h*(r-l));ns.append((b,v,a))
                if cell['status']=='certified':
                    cert+=1
                    for idx,(b,v,a) in zip(ids,ns):
                        assert min(b)>=Q(g.limits.lower[idx]) and max(b)<=Q(g.limits.upper[idx])
                        assert max(map(abs,v))<=Q(g.limits.speed[idx])
                        assert max(map(abs,a))<=Q(g.limits.acceleration[idx])
                elif cell['status']=='witnessed_violation':
                    witness+=1;vs={}
                    for k,(idx,nsj) in enumerate(zip(ids,ns)):
                        lim=[getattr(g.limits,kk)[idx]for kk in ('lower','upper','speed','acceleration')]
                        vs.update(margins(*(split(v,F(1,2))[0][-1]for v in nsj),lim,k+3))
                    assert cell['failing_margins']
                    for key,bb in cell['failing_margins'].items():assert Q(bb[0])<=vs[key]<=Q(bb[1])<0
                else:assert cell['status']=='unresolved'
            assert edge==1
            for k in ('certified','witnessed_violation','unresolved'):assert counts[k]==Q(gr['partition_fraction'][k])
            assert gr['status']==('witnessed_violation' if counts['witnessed_violation'] else 'unresolved' if counts['unresolved'] else 'certified')
        status='witnessed_violation' if any(v['status']=='witnessed_violation'for v in grades) else 'unresolved' if any(v['status']=='unresolved'for v in grades) else 'certified'
        assert status==row['digit_kinematic_status'];derived.append(status)
        # Contact-jet diagnostics on the saved event knot, independently checked
        # against the established first-order evaluator, not optimizer finite differences.
        qs=[ji.s(x)for x in base['coordinates'][0]];vv=[ji.s(0)for _ in qs];aa=[ji.s(0)for _ in qs]
        for idx,k in zip(ids,range(len(ids))):
            qs[idx]=ji.s(ov['coordinates'][1][k]);vv[idx]=ji.s(ov['velocities'][1][k]);aa[idx]=ji.s(ov['accelerations'][1][k])
        jets=ji.pad_jet(qs,vv,aa,f);pair=di.directional(qs,vv,f);assert pair is not None
        for k in range(3):
            assert not(jets[k].x.b<pair[0][k].a or pair[0][k].b<jets[k].x.a)
            assert not(jets[k].v.b<pair[1][k].a or pair[1][k].b<jets[k].v.a)
            native_overlap+=2
        for value,bb in ((jets[2].x,row['contact_height_interval_m']),
                         (jets[2].v,row['normal_rate_interval_m_s']),
                         (jets[2].a,row['normal_acceleration_interval_m_s2'])):
            assert ji.s(bb[0]).a<=value.a<=value.b<=ji.s(bb[1]).b
        jet_sites+=1
        assert jets[2].v.b<0   # All saved proposals fail a smooth zero-rate entry.
        jetrecords.append(dict(name=row['name'],height_m=bounds(jets[2].x),normal_rate_m_s=bounds(jets[2].v),normal_acceleration_m_s2=bounds(jets[2].a)))
        # Replay the full polynomial at the saved sample times. Stored floating
        # poses are not used. This remains a diagnostic, not all-time geometry.
        sites=json.loads((d/'GEOMETRY_DIAGNOSTICS.json').read_text());assert len({x['time_s']for x in sites})==len(sites)
        for site in sites:
            t=site['time_s'];q=interval_eval(ci,base,t);digit=interval_eval(ci,ov,t)
            for idx,x in zip(ids,digit):q[idx]=x
            if status=='certified':
                active=[(s,k)for s,k in base['roles']if g.by_id[s].start<=t<=g.by_id[s].end]
                for s,k in active:
                    near=any(g.piano.is_black(g.by_id[x].pitch)for x,_ in active)
                    mm,_=ci.margins(ci.pad(q,k),g.by_id[s].pitch,g.piano.hitpad(g.by_id[s].pitch,k,near),g.spec.minimum_hold_depth,g.spec.contact_tolerance)
                    heldsites+=1
                    failed={key:bounds(v)for key,v in mm.items()if v.b<0}
                    if failed:contact_failures.append(dict(name=row['name'],time_s=t,source=s,finger=k,margins=failed))
            # Exact-real normal sign relative to policy at sampled pre-approach
            # sites is a separate early-entry witness, not a native QA replay.
            if t<g.by_id[sid].start-g.spec.attack_lead:
                z=ci.pad(q,f)[2]
                if z.b<ci.s(g.keyboard[g.by_id[sid].pitch]['top']).a:
                    actual_geometry['selected_pad_below_key_before_approach']+=1
            geometry_sites+=1
        if status=='witnessed_violation':reason='exact_fraction_kinematic_witness'
        elif not row['solver_success']:reason='contact_construction_equalities_unsatisfied_at_saved_knot'
        elif row['diagnostic_geometry_failures']:reason='native_geometry_diagnostic_failure_and_nonzero_saved_knot_normal_rate'
        else:reason='nonzero_saved_knot_normal_rate_not_a_root_claim'
        rejections.append(dict(name=row['name'],reason=reason,performance_accepted=False))
        for fn in ('OVERLAY.json','KINEMATICS.json','ROW.json','GEOMETRY_DIAGNOSTICS.json'):
            p=d/fn;all_files[str(p)]=sha(p)
    for p in [Path(__file__),Path('blockout/rig/interval_pad_acceleration.py'),Path('lab/piano_normal_contact_audit.py')]:all_files[str(p)]=sha(p)
    (out/'sources').mkdir()
    for p,h in all_files.items():
        dest=out/'sources'/h
        if not dest.exists():dest.write_bytes(Path(p).read_bytes())
    summary=dict(schema='contact-pose-independent-audit/v1',status='reported',rows=len(rows),kinematic_counts=dict(Counter(derived)),
        trial_source_snapshots_checked=len(src),trial_source_snapshot_mismatches=0,current_source_drift=drift,
        audit_source_bindings=len(all_files),audited_leaves=leaves,certified_leaves_exact_hull_checked=cert,
        violating_leaves_exact_midpoint_checked=witness,coverage_gaps=0,arithmetic_mismatches=0,
        contact_jet_sites=jet_sites,first_order_interval_overlap_checks=native_overlap,
        replay_sites=geometry_sites,certified_proposal_held_contact_sites=heldsites,held_contact_failures=contact_failures,
        selected_pre_approach_pad_witnesses=dict(actual_geometry),all_event_normal_rates_strictly_negative=True,
        smooth_entry_accepted=0,all_saved_proposals_rejected=True,rejections=rejections,
        full_geometry_certified=False,exact_root_certified=False,native_roundoff_certified=False,
        performance_accepted=False,input_hashes=all_files)
    put(out/'CONTACT_JETS.json',jetrecords);put(out/'RESULT.json',summary)
    print(json.dumps({k:v for k,v in summary.items()if k not in ('input_hashes','rejections','held_contact_failures')},indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();audit(a.bundle,a.out)
