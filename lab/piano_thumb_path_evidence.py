"""Independent power/native/emitter audit of frozen C2 path and stop comparator.

Does not call synthesis or interval trajectory evaluators for replay. Interval
classification negative controls are distinct from sampled native diagnostics.
No physical piano, perceptual grace, uncertainty or full-skin claim.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from blockout import piano
from blockout.rig_qa import key_surface
from blockout.rig.interval_path import certify_path
from lab.piano_pose_slack_trial import graph_from_protocol


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False)+'\n')


def power_coeff(q0, v0, a0, q1, v1, a1, h):
    c = np.zeros((6, len(q0)))
    c[0], c[1], c[2] = q0, h*v0, h*h*a0/2
    rhs = np.array([q1-sum(c[:3]), h*v1-c[1]-2*c[2], h*h*a1-2*c[2]])
    c[3:] = np.linalg.solve(np.array([[1.,1.,1.],[3.,4.,5.],[6.,12.,20.]]), rhs)
    return c


def derivative(c):
    return np.array([i*c[i] for i in range(1, len(c))])


def value(c, u):
    x = np.zeros(c.shape[1])
    for row in c[::-1]:
        x = x*u+row
    return x


def replay(g, candidate, samples=1025):
    ts = np.asarray(candidate['times'])
    q, v, a = (np.asarray(candidate[k]) for k in ('coordinates','velocities','accelerations'))
    roles = tuple(map(tuple, candidate['roles']))
    failures = Counter()
    minimum_depth = minimum_self = minimum_face = minimum_reserve = float('inf')
    jerk_total = speed = acc = 0.
    pose_count = 0
    ends, seam = [], []
    for i, h in enumerate(np.diff(ts)):
        c = power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
        dc, ddc = derivative(c)/h, derivative(derivative(c))/h**2
        j = derivative(ddc)/h
        # Exact polynomial integral in binary64, independent of proposal formula.
        for m in range(len(j)):
            for n in range(len(j)):
                jerk_total += h*float(j[m,3:]@j[n,3:])/(m+n+1)
        seam.append(dict(left=[value(net,0.).tolist() for net in (c,dc,ddc)],
                         right=[value(net,1.).tolist() for net in (c,dc,ddc)]))
        for u in np.linspace(0,1,samples):
            pose_count += 1
            pose = value(c,u)
            t = ts[i] if u == 0 else ts[i+1] if u == 1 else ts[i]+h*u
            failures.update(g.geometry_reasons(t,pose,roles,roles))
            if np.any(pose < g.limits.lower) or np.any(pose > g.limits.upper):
                failures['joint or wrist position'] += 1
            vel, acl = value(dc,u), value(ddc,u)
            speed = max(speed,float(max(abs(vel[3:]))))
            acc = max(acc,float(max(abs(acl[3:]))))
            if np.any(abs(vel)>g.limits.speed) or np.any(abs(acl)>g.limits.acceleration):
                failures['kinematic rate'] += 1
            x = np.r_[pose[:3], np.zeros(3), pose[3:]]
            rr, rp, points = g.rig.points(x,g.rotation)
            rots = g.rig._rots
            pads = g.rig.effectors(points,rots)
            facing = g.rig.chains[0].pad_down_margin(rots[0])+1e-9
            minimum_face = min(minimum_face,facing)
            if facing < 0:
                failures['thumb facing'] += 1
            minimum_self = min(minimum_self,float(min(g.rig._skin_clearances(g.rig._skin_geometry(points,rots)))))
            act = [(69,g.keyboard[69]['x'],g.keyboard[69]['top'])]+[None]*4
            hands = {g.side:dict(act=[act])}
            solved = {g.side:(x,rr,rp,points,[True]+[False]*4,pads,pose[:3],[0.]*5)}
            depths, _ = piano._solved_key_depth(hands,0,solved,g.keyboard)
            minimum_depth = min(minimum_depth,depths.get(69,0.))
            if depths.get(69,0.) < g.spec.minimum_hold_depth or set(depths)-{69}:
                failures['gated emitted key depth'] += 1
            pad = np.asarray(pads[0])
            reserve = key_surface(g.keyboard[69],pad[1],g.spec.minimum_hold_depth)-pad[2]
            minimum_reserve = min(minimum_reserve,float(reserve))
            if (i,u) in ((0,0.),(len(ts)-2,1.)):
                ends.append(pad)
    seam_diffs = [max(float(max(abs(np.asarray(a)-np.asarray(b))))
                      for a,b in zip(l['right'],r['left'])) for l,r in zip(seam,seam[1:])]
    return dict(poses=pose_count,failures=dict(failures),minimum_gated_depth=minimum_depth,
        minimum_contact_reserve=minimum_reserve,minimum_self_clearance=minimum_self,
        minimum_facing=minimum_face,peak_joint_speed_sampled=speed,
        peak_joint_acceleration_sampled=acc,integrated_squared_joint_jerk=jerk_total,
        endpoint_thumb_travel=float(np.linalg.norm(ends[1]-ends[0])),
        power_replay_maximum_jet_join_discrepancy=max(seam_diffs,default=0.),
        dense_replay_is_certificate=False)


def verify_partition(g, result):
    expected = {'contact:15:0','ownership:15:0','thumb','kinematics'}
    expected |= {f'{k}:{i}' for k in ('upper','bed','depression') for i in range(5)}
    expected |= {f'self:{i}' for i in range(len(g.rig._skin_pairs))}
    assert result['status'] == 'certified'
    assert result['c2_by_shared_knot_jets'] is True
    assert result['performance_accepted'] is False
    assert result['native_roundoff_certified'] is False
    assert len(result['segments']) == 2
    leaves = 0
    reserves = []
    for s in result['segments']:
        assert s['status'] == 'certified'
        assert len(s['checks']) == len(expected) == 97
        assert {c['name'] for c in s['checks']} == expected
        for c in s['checks']:
            cells = c['cells']
            assert c['status'] == 'certified'
            assert cells[0]['start'] == 0 and cells[-1]['end'] == 1
            assert all(a['end'] == b['start'] for a,b in zip(cells,cells[1:]))
            assert all(x['start']<x['end'] and x['status']=='certified' for x in cells)
            assert c['partition_fraction']['certified'] == 1.
            leaves += len(cells)
            if c['name'] == 'contact:15:0':
                reserves += [x['lower_margin'] for x in cells]
    return dict(obligations=2*len(expected),leaves=leaves,
                minimum_certified_contact_reserve=min(reserves))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate',type=Path,required=True)
    ap.add_argument('--bank',type=Path,default=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid'))
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    load=lambda p:json.loads(p.read_text())
    c=load(args.candidate/'CANDIDATE.json')
    grade=load(args.candidate/'RESULT.json')
    proto=load(args.bank/'PROTOCOL.json')
    g=graph_from_protocol(proto)
    assert c['times'][0] == proto['times'][3] and c['times'][-1] == proto['times'][4]
    assert c['roles'] == [[15,0]]
    assert all(np.array(row[:3]).tobytes() == np.array(c['coordinates'][0][:3]).tobytes()
               for row in c['coordinates'])
    assert np.count_nonzero(c['velocities'][1]) > 0
    assert all(np.count_nonzero(c['velocities'][i])==0 for i in (0,2))
    assert not np.count_nonzero(c['accelerations'])
    # Do not trust a stale or unrelated RESULT.json. Reclassify these exact
    # coordinates/jets under the current graph before admitting the audit.
    rebound=certify_path(g,c['times'],c['roles'],c['coordinates'],
                        c['velocities'],c['accelerations'])
    dump(args.out/'MOTION_RECHECK.json',rebound)
    assert grade == json.loads(json.dumps(rebound)), 'saved certificate does not bind to current candidate/graph'
    structure=verify_partition(g,rebound)
    baseline=dict(c)
    baseline['velocities']=np.zeros_like(c['velocities']).tolist()
    stop=certify_path(g,baseline['times'],baseline['roles'],baseline['coordinates'],
                      baseline['velocities'],baseline['accelerations'])
    dump(args.out/'STOP_RESULT.json',stop)
    stop_structure=verify_partition(g,stop)
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
        motion=replay(g,c)
        stops=replay(g,baseline)
    assert not motion['failures'] and not stops['failures']
    assert motion['power_replay_maximum_jet_join_discrepancy']<1e-8
    ratio=stops['integrated_squared_joint_jerk']/motion['integrated_squared_joint_jerk']
    assert 15.999999<ratio<16.000001
    # A deliberately too-fast shared jet keeps knot positions valid. Endpoints
    # alone cannot see the interior rate failure. No extra source times edited.
    bad_v=np.array(c['velocities'])
    j=int(np.argmax(abs(bad_v[1])))
    bad_v[1,j]=g.spec.joint_speed*2
    bad=certify_path(g,c['times'],c['roles'],c['coordinates'],bad_v,c['accelerations'],
                     max_depth=4,max_cells=31)
    dump(args.out/'NEGATIVE_RESULT.json',bad)
    assert bad['status']=='witnessed_violation'
    assert any(x['name']=='kinematics' and x['status']=='witnessed_violation'
               for s in bad['segments'] for x in s['checks'])
    budget=certify_path(g,c['times'],c['roles'],c['coordinates'],c['velocities'],
                       c['accelerations'],max_depth=0,max_cells=1)
    dump(args.out/'BUDGET_RESULT.json',budget)
    assert budget['status']=='unresolved'
    refused={}
    for name,ts,roles,q,v,a in [
        ('empty_path',[],c['roles'],[],[],[]),
        ('missing_role',c['times'],[],c['coordinates'],c['velocities'],c['accelerations']),
        ('changed_role_window',[c['times'][0],g.by_id[16].start+.001],c['roles'],
             np.array(c['coordinates'])[[0,2]],np.array(c['velocities'])[[0,2]],np.array(c['accelerations'])[[0,2]]),
        ('moving_wrist',c['times'],c['roles'],np.asarray(c['coordinates'])+np.array([0.,0.,.001]+[0.]*(len(g.limits.lower)-3))*np.array([[0.],[0.],[1.]]),c['velocities'],c['accelerations'])]:
        try:
            certify_path(g,ts,roles,q,v,a)
        except ValueError as e:
            refused[name]=str(e)
        else:
            raise AssertionError('unsupported input admitted: '+name)
    # Explicit sources only; archive content and its hash. Prior artifacts never
    # overwritten. Production and interval dependencies included for reproducibility.
    paths=set(Path('blockout').rglob('*.py')) | set(Path('blockout/rig').glob('*.json'))
    paths|={Path('blockout/hand_model/skeleton.json'),Path('blockout/human_ref.json'),
        Path('requirements-interval-contact.txt'),Path('lab/piano_pose_slack_trial.py'),
        Path('lab/piano_context_preparation_audit.py'),Path('lab/piano_interval_contact_trial.py'),
        Path('lab/piano_interval_thumb_trial.py'),Path('lab/piano_thumb_feasibility_trial.py'),
        Path('lab/piano_thumb_path_trial.py'),Path(__file__),args.bank/'PROTOCOL.json'}
    paths|=set(args.candidate.glob('*.json'))
    hashes={}
    for p,h in load(args.candidate/'INPUTS.json').items():
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
        paths.add(Path(p))
    for p in sorted(paths):
        data=p.read_bytes()
        h=hashlib.sha256(data).hexdigest()
        # Content addressing never joins an absolute input path onto the output.
        dest=args.out/'sources'/h
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        assert hashlib.sha256(dest.read_bytes()).hexdigest()==h
        hashes[str(p)]=h
    report=dict(schema='thumb-c2-path-independent-audit/v1',motion=motion,stops=stops,
        motion_structure=structure,stop_structure=stop_structure,jerk_ratio_stop_over_flow=ratio,
        negative_status=bad['status'],budget_status=budget['status'],refused_inputs=refused,
        source_count=len(hashes),hashes=hashes,performance_accepted=False)
    dump(args.out/'AUDIT.json',report)
    print('PATH_AUDIT',json.dumps({k:v for k,v in report.items() if k!='hashes'}),flush=True)


if __name__=='__main__':
    main()
