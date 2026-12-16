"""Independent diagnostic audit for experimental centered pad boxes; not a proof."""
import argparse
import hashlib
import itertools
import json
import os
import math
from pathlib import Path

import numpy as np

from blockout.rig.interval_pad_mean import CenteredPadArrivalIntervals
from lab.piano_handoff_trial import archive,put
from lab.piano_pose_slack_trial import graph_from_protocol


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284':raise ValueError('frozen scale required')
    proto=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    candidate=Path('artifacts/realism/piano_moving_arrival_20261015_iteration28_smoothed_v1/CANDIDATE.json')
    previous=Path('artifacts/realism/piano_moving_arrival_20261015_iteration28_onset_reach_v1/LEAD_0.001.json')
    g=graph_from_protocol(json.loads(proto.read_text()));c=json.loads(candidate.read_text())
    ci=CenteredPadArrivalIntervals(g.rig,g.rotation,g.keyboard)
    q=np.array(c['coordinates'][c['times'].index(g.by_id[16].start)])
    ids=np.arange(7,11);rng=np.random.default_rng(281515);checks=[];count=0;failures=[]
    singleton=None
    for radius in (0.,.0001,.001,.003,.006,.012):
        box=[ci.s(x)for x in q]
        lo=np.maximum(np.array(g.limits.lower)[ids],q[ids]-radius)
        hi=np.minimum(np.array(g.limits.upper)[ids],q[ids]+radius)
        for j,l,u in zip(ids,lo,hi):box[j]=ci.iv.mpf([l,u])
        pad=ci.pad(box,1);lb=np.array([float(x.a)for x in pad]);ub=np.array([float(x.b)for x in pad])
        sites=list(itertools.product((0.,1.),repeat=4))+[tuple(v)for v in rng.random((256,4))]
        for u in sites:
            pose=q.copy();pose[ids]=lo+(hi-lo)*u;native=g._geometry(pose)[2][1];count+=1
            if radius==0.:
                # Native binary64 is not the exact-real function: report its
                # singleton discrepancy rather than requiring false containment.
                singleton=dict(native_pad=native.tolist(),exact_interval_midpoint=((lb+ub)/2).tolist(),
                    maximum_native_minus_exact_midpoint_metres=float(max(abs(native-(lb+ub)/2))))
            elif np.any(native<lb)or np.any(native>ub):failures.append(dict(radius=radius,pad=native.tolist()))
        checks.append(dict(radius=radius,pad_box=[[float(x.a),float(x.b)]for x in pad],native_sites=len(sites)))
    # Analytic directional check at the represented onset point: centered finite
    # differences are a diagnostic only, with no promotion to rigorous derivative proof.
    tangent=np.zeros(len(q));tangent[ids]=[.2,-.3,.4,-.5]
    value,deriv=ci.pad_directional([ci.s(x)for x in q],[ci.s(x)for x in tangent],1)
    step=1e-6
    fd=(g._geometry(q+step*tangent)[2][1]-g._geometry(q-step*tangent)[2][1])/(2*step)
    mid=np.array([(float(x.a)+float(x.b))/2 for x in deriv])
    discrepancy=float(max(abs(fd-mid)))
    assert not failures,failures[:3]
    assert discrepancy<1e-8,discrepancy
    a.out.mkdir(parents=True,exist_ok=False)
    result=dict(status='reported',native_pose_evaluations=count,containment_failures=failures,
        checks=checks,singleton_native_roundoff_diagnostic=singleton,
        directional_finite_difference_discrepancy=discrepancy,
        samples_are_proof=False,experimental_classifier_audited_as_certificate=False,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    put(a.out/'AUDIT.json',result);archive(a.out,[proto,candidate,previous,Path(__file__)])
    print('CENTERED_PAD_DIAGNOSTIC',count,'failures',len(failures),'derivative_discrepancy',discrepancy)


if __name__=='__main__':main()
