"""Independent threshold evidence replay; sampling is NOT a continuous proof.

Rehashes archived inputs, checks exact saved partitions, evaluates native FK and
production strict/posture-gated emitter using an independent polynomial solve.
The replay does not call interval FK or interval classification.
"""
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from blockout import piano
from blockout.contact import key_depth, on_key
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff, value
from lab.piano_key_threshold_trial import put


def main():
    b=Path('artifacts/realism/piano_key_threshold_20261015_iteration25_v2')
    load=lambda p:json.loads(p.read_text())
    summary=load(b/'SUMMARY.json')
    hashes=load(b/'SOURCES.json')
    for name,digest in hashes.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest,name
        assert hashlib.sha256((b/'sources'/digest).read_bytes()).hexdigest()==digest,name
    cpath=Path('artifacts/realism/piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json')
    c=load(cpath)
    g=graph_from_protocol(load(Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')))
    ts=c['times']
    q,v,a=[np.array(c[k]) for k in ('coordinates','velocities','accelerations')]
    powers=[power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],ts[i+1]-ts[i]) for i in range(len(ts)-1)]
    def pose_at(t):
        i=min(len(powers)-1,max(0,int(np.searchsorted(ts,t,side='right')-1)))
        return value(powers[i],(t-ts[i])/(ts[i+1]-ts[i]))
    def emitted(t):
        pose=pose_at(t)
        x=np.r_[pose[:3],np.zeros(3),pose[3:]]
        rr,rp,pts=g.rig.points(x,g.rotation)
        pads=g.rig.effectors(pts,g.rig._rots)
        permitted=g.by_id[15].start-g.spec.attack_lead <= t <= g.by_id[15].end+g.spec.release_tail
        act=[(69,g.keyboard[69]['x'],g.keyboard[69]['top']) if permitted else None]+[None]*4
        hands={g.side:dict(act=[act])}
        solved={g.side:(x,rr,rp,pts,[permitted]+[False]*4,pads,pose[:3],[0.]*5)}
        d,press=piano._solved_key_depth(hands,0,solved,g.keyboard)
        assert set(d)<={69}
        native=key_depth(69,pads[0],g.keyboard,.010)
        # Production omits depths <= .01; all proposed diagnostic thresholds >.01.
        expected=native if permitted and native>.01 else 0.
        assert d.get(69,0.)==expected,(t,d,expected)
        assert on_key(69,pads[0],g.keyboard),(t,pads[0])
        assert g.rig.chains[0].pad_down_margin(g.rig._rots[0])>=-1e-9
        return d.get(69,0.),pads[0]
    partition_count=leaf_count=checked_poses=0
    diagnostics=[]
    with patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True),patch.object(piano,'_rig',lambda side:g.rig):
        # Dense replay of only the threshold/actuation contract; not new safety proof.
        dense=[]
        for i in range(len(ts)-1):
            for u in np.linspace(0.,1.,1025):
                t=ts[i] if u==0 else ts[i+1] if u==1 else ts[i]+(ts[i+1]-ts[i])*u
                d,_=emitted(t)
                dense.append((t,d))
        checked_poses+=len(dense)
        for e in summary['events']:
            theta=e['threshold']
            r=load(b/('EVENT_'+str(theta)+'.json'))
            assert r['status']=='certified' and not r['root_uniqueness_certified']
            assert r['bracket']==e['bracket']
            parts=r['parts']
            assert parts[0]['start']==ts[0] and parts[-1]['end']==ts[-1]
            assert all(left['end']==right['start'] for left,right in zip(parts,parts[1:]))
            for part in parts:
                partition_count+=1
                cells=part['cells'];leaf_count+=len(cells)
                assert cells[0]['start']==0. and cells[-1]['end']==1.
                assert all(x['end']==y['start'] for x,y in zip(cells,cells[1:]))
                for cell in cells:
                    assert cell['status']=='certified' and cell['start']<cell['end']
            lo,hi=e['bracket']
            dlo,_=emitted(lo);dhi,_=emitted(hi);checked_poses+=2
            assert dlo<theta<dhi,(theta,dlo,dhi)
            for t,d in dense:
                if t<=lo:
                    assert d<theta,(t,d,theta)
                elif t>=hi:
                    assert d>theta,(t,d,theta)
            # Independent replay bisection of actual gated emitter, NOT a proof.
            l,h=lo,hi
            for _ in range(45):
                m=(l+h)/2
                d,_=emitted(m);checked_poses+=1
                if d<theta:l=m
                else:h=m
            native=(l+h)/2
            diagnostics.append(dict(threshold=theta,native_emitter_crossing=native,
                                    left_depth=dlo,right_depth=dhi))
        noearly=load(b/'NO_EARLY_HALF.json')
        assert noearly['status']=='witnessed_violation'
        witness=next(x for x in noearly['cells'] if x['status']=='witnessed_violation')
        t=ts[1]+(ts[2]-ts[1])*witness['witness_fraction']
        d,_=emitted(t);checked_poses+=1
        assert t<g.by_id[15].start and d>.5
        assert load(b/'MISPLACED.json')['status']=='witnessed_violation'
        assert load(b/'BUDGET.json')['status']=='unresolved'
        onset_depth,pad=emitted(g.by_id[15].start);checked_poses+=1
    key=g.keyboard[69]
    lever=(key['y0']+key['l']-pad[1])/key['l']
    # Existing hold gate allows 1nm pad-height slack. It still forces >half here.
    minimum_depth_with_height_allowance=g.spec.minimum_hold_depth-1e-9/(.010*lever)
    assert minimum_depth_with_height_allowance>.5
    result=dict(schema='key-threshold-independent-replay/v1',archived_hashes_checked=len(hashes),
        current_hashes_checked=len(hashes),parts_checked=partition_count,certified_leaves_checked=leaf_count,
        native_emitter_pose_evaluations=checked_poses,native_emitter_failures=0,
        diagnostics=diagnostics,noearly_witness=dict(time=t,depth=d,early_ms=1000*(g.by_id[15].start-t)),
        onset_depth=onset_depth,onset_lever=lever,
        hold_gate_depth_lower_with_1nm_allowance=minimum_depth_with_height_allowance,
        contradiction_scope='continuously engaged pad with positive lever at onset; half-depth is not hammer',
        continuous_soundness_proved_by_replay=False,physical_note_on_certified=False,
        performance_accepted=False)
    put(b/'INDEPENDENT.json',result)
    put(b/'INDEPENDENT_SOURCE.json',dict(path=__file__,sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    print('KEY_THRESHOLD_INDEPENDENT_REPLAY_OK',json.dumps(result),flush=True)


if __name__=='__main__':
    main()
