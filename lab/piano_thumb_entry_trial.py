"""Bounded fixed-wrist entry synthesis, exact policy certificate, native replay.

Does not change timing, fingering, tolerances, emitter or production motion.
Refuses output replacement. Sampling is screening/diagnostic, never admission.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np
from scipy.optimize import least_squares

from blockout import piano
from blockout.rig.interval_entry import certify_entry_path, policy_schedule
from blockout.rig_qa import key_surface
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_feasibility_trial import native_margin
from lab.piano_thumb_path_evidence import power_coeff, value, derivative


def dump(path, x):
    path.write_text(json.dumps(x, indent=2, allow_nan=False)+'\n')


def synthesize(g, held, out):
    """Candidate family: two quintics, through-hover shared velocity/acceleration.

    Only four thumb joints may change. First knot remains the original protocol
    start, permission edge and source onset stay exactly native. Entry is joined
    to the previously certified held start at exactly zero jets.
    """
    base = np.array(held['coordinates'][0])
    ids = slice(3+g.rig.sl[0],3+g.rig.sl[1])
    lo, hi = np.array(g.limits.lower)[ids], np.array(g.limits.upper)[ids]
    duty = g.by_id[15]
    start, edge, end = 1.45, duty.start-g.spec.attack_lead, duty.start
    pad = g._geometry(base)[2][0]
    records = []
    def solve(z, initial):
        target = pad.copy()
        target[2] = z
        def residual(x):
            q = base.copy(); q[ids] = x
            rr, rp, pads, samples, clear = g._geometry(q)
            # Proposal constraints at a nonpressing hover, no own-key give.
            env = np.array(piano._key_env({},[False]*5,rig=g.rig,
                        pressing_keys=[None]*5)(samples,rr,rp))
            return np.r_[(pads[0]-target)/.001,
                np.maximum(env-.0003,0)/.0002,
                np.maximum(-.0003-clear,0)/.0002,
                max(.1-native_margin(g,q),0)*10,
                .0001*(x-base[ids])]
        opt = least_squares(residual,np.clip(initial[ids],lo+1e-12,hi-1e-12),
                bounds=(lo,hi),max_nfev=200,ftol=1e-10,xtol=1e-10,gtol=1e-10)
        q = base.copy(); q[ids] = opt.x
        records.append(dict(target_z=z,q=q.tolist(),cost=float(opt.cost),nfev=int(opt.nfev),
                            pad=g._geometry(q)[2][0].tolist()))
        return q
    # Finite explicit family; no claimed completeness when all candidates fail.
    hpre, hattack = edge-start, end-edge
    attempts = []
    survivors = []
    for edge_height in (.0003,.0008,.0015):
        qe = solve(edge_height,base)
        for height in (.004,.008,.012):
            q0 = solve(height,qe)
            for gain in (1.,1.5,2.):
                vel = (base-qe)/hattack*gain
                vel[:3] = 0.
                # End segment constant deceleration-inspired jet, varied in family.
                for again in (0.,-2.,-4.):
                    acc = (base-qe)/hattack**2*again
                    acc[:3] = 0.
                    q = np.array([q0,qe,base]); v = np.array([np.zeros(len(base)),vel,np.zeros(len(base))])
                    a = np.array([np.zeros(len(base)),acc,np.zeros(len(base))])
                    ts = np.array([start,edge,end])
                    failure = Counter(); peakv = peaka = 0.
                    minimum_gap = float('inf')
                    for i,h in enumerate(np.diff(ts)):
                        coeff = power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
                        dc,ddc = derivative(coeff)/h,derivative(derivative(coeff))/h**2
                        for u in np.linspace(0,1,33):
                            pose = value(coeff,u)
                            t = ts[i] if u==0 else ts[i+1] if u==1 else ts[i]+h*u
                            active = ((15,0),) if t >= end else ()
                            failure.update(g.geometry_reasons(t,pose,active,((15,0),)))
                            if native_margin(g,pose) < -1e-9: failure['thumb facing'] += 1
                            vv,aa = value(dc,u),value(ddc,u)
                            peakv=max(peakv,float(max(abs(vv[3:]))));peaka=max(peaka,float(max(abs(aa[3:]))))
                            if np.any(pose<g.limits.lower) or np.any(pose>g.limits.upper): failure['position']+=1
                            if np.any(abs(vv)>g.limits.speed): failure['speed']+=1
                            if np.any(abs(aa)>g.limits.acceleration): failure['acceleration']+=1
                    rec=dict(edge_height=edge_height,hover_height=height,gain=gain,acceleration_gain=again,
                        failures=dict(failure),peak_joint_speed=peakv,peak_joint_acceleration=peaka)
                    attempts.append(rec)
                    if not failure:
                        candidate=dict(schema='thumb-entry-proposal/v1',times=ts.tolist(),roles=[[15,0]],
                            coordinates=q.tolist(),velocities=v.tolist(),accelerations=a.tolist(),proposal=rec)
                        survivors.append(candidate)
            print('ENTRY_SCREEN',edge_height,height,'survivors',len(survivors),flush=True)
            dump(out/'SEARCH.json',dict(poses=records,attempts=attempts,survivors=survivors))
    return sorted(survivors,key=lambda c:c['proposal']['peak_joint_acceleration'])


def synthesize_braking(g, held, out):
    """Coupled thumb lift avoids IK's large redundant posture changes.

    A scalar polynomial drives four locked-direction thumb joints. Resting hover
    is followed by a nonzero edge jet that brakes into the exact held pose. The
    finite scalar family is filtered analytically for speed and acceleration
    extrema before native screening. No screen result is a continuous grade.
    """
    base=np.array(held['coordinates'][0]);direction=np.zeros(len(base))
    direction[3:7]=[-1.,1.,1.,1.]
    duty=g.by_id[15];ts=np.array([1.45,duty.start-g.spec.attack_lead,duty.start])
    hpre,ha=np.diff(ts);attempts=[];survivors=[]
    def extrema(coeff):
        dc=derivative(coeff)
        roots=np.polynomial.polynomial.polyroots(dc[:,0]) if len(dc)>1 else []
        sites=[0.,1.]+[float(z.real) for z in roots if abs(z.imag)<1e-10 and 0<z.real<1]
        return max(abs(float(value(coeff,u)[0])) for u in sites)
    family=[]
    for e in (.063,.064,.065,.066):
        for vel in (-4.3,-4.4,-4.5,-4.6,-4.7):
            for acc in (150.,175.,190.,195.):
                s=power_coeff(*[np.array([z]) for z in (e,vel,acc,0.,0.,0.)],ha)
                pv=extrema(derivative(s)/ha);pa=extrema(derivative(derivative(s))/ha**2)
                if pv>g.spec.joint_speed-.01 or pa>g.spec.joint_acceleration-.1: continue
                for hover in (.16,.20,.24,.28):
                    pre=power_coeff(*[np.array([z]) for z in (hover,0.,0.,e,vel,acc)],hpre)
                    pairv=max(pv,extrema(derivative(pre)/hpre));paira=max(pa,extrema(derivative(derivative(pre))/hpre**2))
                    if pairv<=g.spec.joint_speed-.01 and paira<=g.spec.joint_acceleration-.1:
                        family.append((paira,pairv,e,vel,acc,hover))
    for pa,pv,e,vel,acc,hover in sorted(family):
        q=np.array([base+hover*direction,base+e*direction,base]);v=np.array([0*base,vel*direction,0*base]);a=np.array([0*base,acc*direction,0*base])
        fail=Counter()
        for i,h in enumerate(np.diff(ts)):
            coeff=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
            for u in np.linspace(0,1,65):
                pose=value(coeff,u);t=ts[i] if u==0 else ts[i+1] if u==1 else ts[i]+h*u
                fail.update(g.geometry_reasons(t,pose,((15,0),) if t>=duty.start else (),((15,0),)))
                if native_margin(g,pose)<-1e-9:fail['thumb facing']+=1
                if np.any(pose<g.limits.lower) or np.any(pose>g.limits.upper):fail['position']+=1
        rec=dict(edge_scalar=e,edge_velocity=vel,edge_acceleration=acc,hover_scalar=hover,
                 exact_polynomial_peak_speed_diagnostic=pv,exact_polynomial_peak_acceleration_diagnostic=pa,failures=dict(fail))
        attempts.append(rec)
        if not fail:
            survivors.append(dict(schema='thumb-entry-braking-proposal/v1',times=ts.tolist(),roles=[[15,0]],
                coordinates=q.tolist(),velocities=v.tolist(),accelerations=a.tolist(),proposal=rec))
            break
    dump(out/'BRAKING_SEARCH.json',dict(analytic_screen_survivors=len(family),native_attempts=attempts,survivors=survivors))
    print('BRAKING_SCREEN',len(family),'native_attempts',len(attempts),'survivors',len(survivors),flush=True)
    return survivors


def replay(g,c,samples=257):
    """Power-basis replay independent of interval trajectory evaluation.

    At policy edges use exact original times plus representable neighbors; source
    onset emitter contact is tested, but not interpreted as physical hammer onset.
    """
    q,v,a=(np.array(c[k]) for k in ('coordinates','velocities','accelerations'))
    ts=np.array(c['times']); roles=tuple(map(tuple,c['roles']))
    failure=Counter(); count=0; emit_bad=0
    max_pre=0.; min_held=1.; peakv=peaka=0.; minself=float('inf')
    seam=[]; edge_sites=[]; jerk=0.
    for i,h in enumerate(np.diff(ts)):
        coeff=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
        dc,ddc=derivative(coeff)/h,derivative(derivative(coeff))/h**2
        j=derivative(ddc)/h
        for m in range(len(j)):
            for n in range(len(j)): jerk+=h*float(j[m,3:]@j[n,3:])/(m+n+1)
        seam.append(dict(left=[value(z,0.).tolist() for z in (coeff,dc,ddc)],right=[value(z,1.).tolist() for z in (coeff,dc,ddc)]))
        events=[t for s,_ in roles for t in (g.by_id[s].start-g.spec.attack_lead,g.by_id[s].start,g.by_id[s].end,g.by_id[s].end+g.spec.release_tail)]
        sites=set(np.linspace(ts[i],ts[i+1],samples))
        sites|={float(z) for t in events for z in (np.nextafter(t,-np.inf),t,np.nextafter(t,np.inf)) if ts[i]<=z<=ts[i+1]}
        for t in sorted(sites):
            u=(t-ts[i])/h;pose=value(coeff,u);count+=1
            active=tuple((s,f) for s,f in roles if g.by_id[s].start<=t<=g.by_id[s].end)
            failure.update(g.geometry_reasons(t,pose,active,roles))
            if native_margin(g,pose)<-1e-9: failure['thumb facing']+=1
            if np.any(pose<g.limits.lower) or np.any(pose>g.limits.upper):failure['position']+=1
            vv,aa=value(dc,u),value(ddc,u)
            peakv=max(peakv,float(max(abs(vv[3:]))));peaka=max(peaka,float(max(abs(aa[3:]))))
            if np.any(abs(vv)>g.limits.speed) or np.any(abs(aa)>g.limits.acceleration):failure['kinematics']+=1
            x=np.r_[pose[:3],np.zeros(3),pose[3:]]
            rr,rp,points=g.rig.points(x,g.rotation);rots=g.rig._rots;pads=g.rig.effectors(points,rots)
            minself=min(minself,float(min(g.rig._skin_clearances(g.rig._skin_geometry(points,rots)))))
            d=g.by_id[15]; permitted=bool(d.start-g.spec.attack_lead<=t<=d.end+g.spec.release_tail)
            act=[(69,g.keyboard[69]['x'],g.keyboard[69]['top']) if permitted else None]+[None]*4
            hands={g.side:dict(act=[act])}
            solved={g.side:(x,rr,rp,points,[permitted]+[False]*4,pads,pose[:3],[0.]*5)}
            depths,_=piano._solved_key_depth(hands,0,solved,g.keyboard)
            depth=depths.get(69,0.)
            if set(depths)-{69} or (not permitted and depths) or (active and depth<g.spec.minimum_hold_depth):emit_bad+=1
            if t<d.start:max_pre=max(max_pre,depth)
            else:min_held=min(min_held,depth)
            if any(t==z for e in events for z in (np.nextafter(e,-np.inf),e,np.nextafter(e,np.inf))):
                edge_sites.append(dict(segment=i,time=t,active=list(active),permitted=permitted,depth=depth))
    jumps=[max(float(max(abs(np.array(a)-np.array(b)))) for a,b in zip(l['right'],r['left'])) for l,r in zip(seam,seam[1:])]
    return dict(poses=count,failures=dict(failure),emitter_failures=emit_bad,minimum_held_depth=min_held,
        maximum_pre_onset_emitted_depth=max_pre,peak_joint_speed_sampled=peakv,
        peak_joint_acceleration_sampled=peaka,minimum_self_clearance=minself,
        max_power_join_jet_discrepancy=max(jumps,default=0.),integrated_squared_joint_jerk=jerk,
        edge_sites=edge_sites,dense_replay_is_certificate=False)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--bank',type=Path,default=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid'))
    ap.add_argument('--held',type=Path,default=Path('artifacts/realism/piano_thumb_mean_20261015_iteration23_v1'))
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--braking',action='store_true')
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    load=lambda p:json.loads(p.read_text())
    proto=load(args.bank/'PROTOCOL.json');g=graph_from_protocol(proto);held=load(args.held/'CANDIDATE.json')
    proposals=(synthesize_braking if args.braking else synthesize)(g,held,args.out)
    if not proposals:
        dump(args.out/'BLOCKER.json',dict(status='inconclusive',reason='bounded entry family has no sampled survivor; not a no-path proof'))
        print('ENTRY_BLOCKED no sampled survivor',flush=True);return
    dump(args.out/'PROPOSALS.json',proposals)
    c=proposals[0]
    # Complete entry and immutable saved held gesture with one shared zero jet.
    for k in ('times','coordinates','velocities','accelerations'):
        c[k]=c[k]+held[k][1:]
    dump(args.out/'CANDIDATE.json',c)
    before=time.monotonic()
    result=certify_entry_path(g,c['times'],c['roles'],c['coordinates'],c['velocities'],c['accelerations'])
    dump(args.out/'RESULT.json',result)
    print('ENTRY_RESULT',result['status'],result['evaluated_cells'],time.monotonic()-before,flush=True)
    if result['status'] != 'certified':
        raise RuntimeError('entry candidate is not continuously certified')
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
        motion=replay(g,c,1025)
    dump(args.out/'REPLAY.json',motion)
    print('ENTRY_REPLAY',json.dumps(motion),flush=True)
    if motion['failures'] or motion['emitter_failures']:
        raise RuntimeError('native geometry or gated emitter replay failed')
    paths=set(Path('blockout').rglob('*.py')) | set(Path('blockout/rig').glob('*.json'))
    paths |= {Path('blockout/hand_model/skeleton.json'),Path('blockout/human_ref.json'),Path(__file__),
        Path('lab/piano_pose_slack_trial.py'),Path('lab/piano_thumb_path_evidence.py'),
        Path('lab/piano_thumb_feasibility_trial.py'),Path('requirements-interval-contact.txt'),args.bank/'PROTOCOL.json'}
    paths |= set(args.held.glob('*.json')) | set(args.out.glob('*.json'))
    hashes={}
    for p in sorted(paths):
        data=p.read_bytes();h=hashlib.sha256(data).hexdigest();dest=args.out/'sources'/h
        dest.parent.mkdir(exist_ok=True)
        if dest.exists():assert dest.read_bytes()==data
        else:dest.write_bytes(data)
        hashes[str(p)]=h
    dump(args.out/'AUDIT.json',dict(status=result['status'],motion=motion,hashes=hashes,
        physical_note_on_certified=False,performance_accepted=False))


if __name__=='__main__':
    main()
