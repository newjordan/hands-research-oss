"""Refine the 1ms endpoint guard with an opt-in centered pad box enclosure."""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from blockout.rig.interval_pad_mean import CenteredPadArrivalIntervals
from lab.piano_handoff_trial import archive, put
from lab.piano_pose_slack_trial import graph_from_protocol


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--previous',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284' or any(k.startswith('RIG_') or k in('HAND_MODEL','PIANO_OVR')for k in os.environ):
        raise ValueError('frozen scale and no overrides required')
    proto=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(json.loads(proto.read_text()))
    c=json.loads(a.candidate.read_text());d=g.by_id[16]
    q=np.array(c['coordinates'][c['times'].index(d.start)])
    ids=np.arange(3+g.rig.sl[1],3+g.rig.sl[2]);V=np.array(g.limits.speed)[ids]
    old=json.loads((a.previous/'LEAD_0.001.json').read_text())
    ci=CenteredPadArrivalIntervals(g.rig,g.rotation,g.keyboard)
    r=ci.terminal_velocity_forbidden(q,d.start-.001,d.start,1,71,g.limits,-V,V,
        max_cells=32767,max_depth=28)
    assert r['initial_box']==old['initial_box']
    a.out.mkdir(parents=True,exist_ok=False)
    put(a.out/'LEAD_0.001.json',r)
    put(a.out/'TARGET.json',dict(q=q.tolist(),time=d.start,source=16,finger=1,pitch=71,
        candidate_sha256=hashlib.sha256(a.candidate.read_bytes()).hexdigest()))
    put(a.out/'SUMMARY.json',dict(status='reported',classifier_status=r['status'],
        evaluated_cells=r['evaluated_cells'],excluded_leaves=r['excluded_leaves'],
        unresolved_leaves=r['unresolved_leaves'],endpoint_conditional=True,
        experimental_centered_enclosure=True,independent_audit_completed=False,
        threshold_acoustically_calibrated=False,physical_note_on_certified=False,
        performance_accepted=False))
    archive(a.out,[proto,a.candidate,a.previous/'LEAD_0.001.json',Path(__file__)])
    print('CENTERED_ENDPOINT_EARLY_GUARD',r['status'],r['evaluated_cells'],
        r['excluded_leaves'],r['unresolved_leaves'],flush=True)


if __name__=='__main__':main()
