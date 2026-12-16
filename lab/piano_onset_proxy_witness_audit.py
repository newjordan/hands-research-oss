"""Independent Bernstein/native replay of optional early half-depth witnesses.

Reported diagnostics; the saved interval guard is the continuous witness proof.
No acoustic calibration, score admission, or changes to original permission.
"""
import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from blockout import piano
from blockout.rig_qa import pad_on_key, key_surface
from lab.piano_handoff_trial import put, archive
from lab.piano_moving_arrival_audit_v3 import bezier, casteljau
from lab.piano_pose_slack_trial import graph_from_protocol


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())


def run(candidate,guard):
    c=load(candidate);r=load(guard/'RESULT.json');sources=load(guard/'SOURCES.json')
    assert r['candidate_sha256']==sha(candidate)
    assert r['proxy_grade']=='witnessed_violation' and not r['physical_note_on_certified']
    for name,digest in sources.items():
        assert sha(Path(name))==sha(guard/'sources'/digest)==digest,name
    proto=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(load(proto));ts=np.array(c['times']);q,v,a=(np.array(c[k])for k in('coordinates','velocities','accelerations'))
    witnesses=[]
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
        for row in r['checks']:
            d=g.by_id[row['source']];f=row['finger'];key=g.keyboard[d.pitch]
            assert d.pitch==row['pitch'] and d.start==row['score_onset']
            assert row['guard_end']==d.start-r['lead_guard_seconds']
            assert row['status']=='witnessed_violation'
            for piece in row['pieces']:
                i=piece['segment'];h=float(ts[i+1]-ts[i])
                B,_,_=bezier(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
                for leaf in piece['result']['cells']:
                    if leaf['status']!='witnessed_violation':continue
                    assert d.pitch in leaf['pitches']
                    t=piece['start']+(piece['end']-piece['start'])*leaf['witness_fraction']
                    assert ts[0]<=t<=ts[-1] and t<=d.start-r['lead_guard_seconds']
                    x=casteljau(B,(t-ts[i])/h);rr,rp,pads,_,_=g._geometry(x)
                    pad=pads[f];owned=bool(pad_on_key(pad,key,g.keyboard))
                    gap=float(key_surface(key,pad[1],.5)-pad[2]);assert owned and gap>0
                    xf=np.r_[x[:3],np.zeros(3),x[3:]];_,_,pts=g.rig.points(xf,g.rotation)
                    act=[None]*5;permitted=[False]*5
                    for source,digit in c['roles']:
                        duty=g.by_id[source]
                        if duty.start-g.spec.attack_lead<=t<=duty.end+g.spec.release_tail:
                            act[digit]=(duty.pitch,g.keyboard[duty.pitch]['x'],g.keyboard[duty.pitch]['top']);permitted[digit]=True
                    depths,_=piano._solved_key_depth({g.side:dict(act=[act])},0,
                        {g.side:(xf,rr,rp,pts,permitted,pads,x[:3],[0.]*5)},g.keyboard)
                    emitted=float(depths.get(d.pitch,0.));assert emitted>.5
                    witnesses.append(dict(source=d.source_id,finger=f,pitch=d.pitch,time=float(t),
                        relative_to_score_onset_seconds=float(t-d.start),qa_ownership=owned,
                        qa_half_depth_violation_metres=gap,gated_emitted_depth=emitted))
    assert {w['source']for w in witnesses}=={s for s,f in c['roles']}
    return dict(status='reported',proxy_grade='witnessed_violation',witnesses=witnesses,
        source_hashes_checked=len(sources),candidate_sha256=sha(candidate),guard_result_sha256=sha(guard/'RESULT.json'),
        guard_sources_sha256=sha(guard/'SOURCES.json'),audit_source_sha256=sha(Path(__file__)),
        physical_note_on_certified=False,threshold_acoustically_calibrated=False,performance_accepted=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--guard',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    result=run(a.candidate,a.guard);put(a.out,result)
    print('EARLY_DEPTH_NATIVE_WITNESS_REPLAY',json.dumps(result),flush=True)


if __name__=='__main__':main()
