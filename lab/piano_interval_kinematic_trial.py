"""Archive exact-real kinematic grades and independent perturbation controls."""
import argparse
import json
from pathlib import Path

import numpy as np

from blockout.rig.interval_kinematics import KinematicIntervals
from lab.piano_interval_contact_trial import coefficients, digest
from lab.piano_interval_self_trial import partition
from lab.piano_context_preparation_audit import value, differentiate
from lab.piano_pose_slack_trial import graph_from_protocol


def run(root, out):
    out.mkdir(parents=True, exist_ok=False)
    proto=json.loads((root/'PROTOCOL.json').read_text())
    patch=json.loads((root/'PATCH.json').read_text())
    graph=graph_from_protocol(proto)
    ci=KinematicIntervals(graph.limits)
    q,v,a,ts=[np.asarray(patch[k],float) for k in ('coordinates','velocities','accelerations','times')]
    grades=[]
    for s,h in enumerate(np.diff(ts)):
        controls=ci.bernstein(q[s],v[s],a[s],q[s+1],v[s+1],a[s+1],h)
        grade=ci.classify(controls,h,max_depth=24,max_cells=8191)
        partition(grade)
        assert grade['status']=='certified',grade['status']
        shallow=ci.classify(controls,h,max_depth=0,max_cells=1)
        partition(shallow)
        grade.update(segment=s,shallow_status=shallow['status'])
        grades.append(grade)
    # Counterexample A: constant pose beyond a joint limit.
    # Counterexample B: midpoint wrist speed exceeds Euclidean limit although
    # both nonzero coordinate speeds remain below their separate axis limits.
    center=(np.asarray(graph.limits.lower)+np.asarray(graph.limits.upper))/2
    controls=[]
    c=center.copy();c[3]=graph.limits.upper[3]+.001
    zero=np.zeros_like(c)
    controls.append(('position_outside',1.,ci.bernstein(c,zero,zero,c,zero,zero,1.),
                     coefficients(c,zero,zero,c,zero,zero,1.)))
    start=center.copy();end=center.copy();end[:2]+=.08*graph.limits.root_speed
    vel=zero.copy();vel[:2]=.8*graph.limits.root_speed
    controls.append(('root_speed_norm',.1,ci.bernstein(start,vel,zero,end,vel,zero,.1),
                     coefficients(start,vel,zero,end,vel,zero,.1)))
    saved=[]
    for kind,h,c,power in controls:
        grade=ci.classify(c,h,max_depth=0,max_cells=1);partition(grade)
        assert grade['status']=='witnessed_violation'
        assert grade['cells'][0]['witness_fraction']==.5
        pose=value(power,.5);vel=value(differentiate(power),.5)/h
        if kind=='position_outside':
            assert pose[3]>graph.limits.upper[3]
        else:
            assert np.linalg.norm(vel[:3])>graph.limits.root_speed
            assert np.all(np.abs(vel)<=np.asarray(graph.limits.speed))
        saved.append(dict(kind=kind,grade=grade,native_position=float(pose[3]),native_root_speed=float(np.linalg.norm(vel[:3]))))
    paths=[root/'PATCH.json',root/'PROTOCOL.json',Path(__file__),Path('blockout/rig/interval_kinematics.py'),Path('blockout/rig/interval_contact.py')]
    hashes={str(p):digest(p) for p in paths};(out/'source_snapshot').mkdir()
    for p,h in hashes.items():(out/'source_snapshot'/h).write_bytes(Path(p).read_bytes())
    result=dict(schema='piano-kinematic-interval-trial/v1',status='reported',grades=grades,controls=saved,input_hashes=hashes,performance_accepted=False)
    (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(statuses=[g['status'] for g in grades],cells=sum(g['evaluated_cells'] for g in grades),negative_controls=[c['kind'] for c in saved]),indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.root,a.out)
