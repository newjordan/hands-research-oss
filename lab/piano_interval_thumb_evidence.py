"""Independent inventory/native-emitter replay of thumb evidence; not acceptance.

No interval evaluator or trial trajectory helpers are called. Power coefficients
are fit directly from the saved zero-end-derivative constraints. The production
key emitter is also queried with posture gate enabled/disabled for saved poses.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from blockout import piano
from lab.piano_pose_slack_trial import graph_from_protocol


def audit(result_path, out):
    out.mkdir(parents=True, exist_ok=False)
    result_bytes = result_path.read_bytes()
    r = json.loads(result_bytes)
    checks = 0
    def require(condition):
        nonlocal checks
        if not condition:
            raise AssertionError(f'local evidence assertion {checks+1}')
        checks += 1
    digest = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    require(r['performance_accepted'] is False)
    require(r['saved_candidate_coordinates_times_roles_changed'] is False)
    for source, sha in r['input_hashes'].items():
        require(digest(source) == sha)
        require(digest(result_path.parent/'sources'/source) == sha)
    root = Path(r['root'])
    proto = json.loads((root/'PROTOCOL.json').read_text())
    layers = json.loads((root/'candidates.json').read_text())
    records = {s['source_id']: s for s in proto['source_records']}
    g = graph_from_protocol(proto)
    bank = {}
    for i, l in enumerate(layers):
        for j, s in enumerate(l['states']):
            active = [sid for sid, f in s['assignments'] if f == 0 and
                      records[sid]['start'] <= l['time'] < records[sid]['end']]
            if active:
                require(len(active) == 1)
                bank[i,j] = active[0]
    require({(p['layer'],p['state']) for p in r['points']} == set(bank))
    require(len(r['points']) == len(bank))
    blocked, emitted, contact_missing = [], 0, 0
    # Query the actual emitter, not just its normal helper. Strict spatial contact
    # is explicitly on; this is a local counterfactual, never a production edit.
    with patch.object(piano, '_rig', return_value=g.rig), patch.object(piano, 'STRICT_KEY_CONTACT', True):
        for p in r['points']:
            i,j = p['layer'],p['state']
            state = layers[i]['states'][j]
            q = np.asarray(state['q'])
            sid = bank[i,j]
            pitch = records[sid]['pitch']
            x = np.r_[q[:3], np.zeros(3), q[3:]]
            rr, rp, pts = g.rig.points(x, g.rotation)
            pads = g.rig.effectors(pts, g.rig._rots)
            raw = g.rig.chains[0].pad_down_margin(g.rig._rots[0])
            valid = raw >= -1e-9
            require(valid == (p['interval_result']['status'] == 'certified'))
            require(abs(raw+1e-9-p['native_margin']) < 1e-14)
            require(p['source_id'] == sid)
            act = [(pitch, g.keyboard[pitch]['x'], g.keyboard[pitch]['top'])]+[None]*4
            hands = {g.side: dict(act=[act])}
            solved = {g.side: (x,rr,rp,pts,[True]+[False]*4,pads,q[:3],[0.]*5)}
            with patch.object(piano, 'PLAYING_POSTURE', False):
                no_gate, _ = piano._solved_key_depth(hands,0,solved,g.keyboard)
            with patch.object(piano, 'PLAYING_POSTURE', True):
                gated, _ = piano._solved_key_depth(hands,0,solved,g.keyboard)
            if not valid:
                require(pitch not in gated)
                if no_gate.get(pitch,0.) > .01:
                    blocked.append(dict(layer=i,state=j,source_id=sid,pitch=pitch,
                        physical_time=layers[i]['time'],raw_facing_margin=raw,
                        ungated_pad_depth=no_gate[pitch],posture_gated_depth=0.,
                        existing_geometry_reasons=p['existing_geometry_reasons']))
            else:
                require(no_gate == gated)
                emitted += pitch in gated
            contact_missing += pitch not in no_gate
    statuses = Counter()
    poses = safe_sites = failure_sites = reproduced_witnesses = 0
    edge_reports = []
    for edge in r['edges']:
        i,j,k = edge['layer'],edge['before_state'],edge['after_state']
        require(bank[i,j] == bank[i+1,k] == edge['source_id'])
        sid = edge['source_id']
        t0,t1 = layers[i]['time'],layers[i+1]['time']
        require(records[sid]['start'] <= t0 < t1 <= records[sid]['end'])
        qa = np.asarray(layers[i]['states'][j]['q'])
        qb = np.asarray(layers[i+1]['states'][k]['q'])
        n = len(qa)
        c = np.zeros((6,n))
        c[0] = qa
        c[3:] = np.linalg.solve(np.array([[1.,1.,1.],[3.,4.,5.],[6.,12.,20.]]),
                                     np.array([qb-qa,np.zeros(n),np.zeros(n)]))
        grade = edge['refined']
        cells = grade['cells']
        require(cells[0]['start']==0 and cells[-1]['end']==1)
        require(all(a['end']==b['start'] for a,b in zip(cells,cells[1:])))
        require(sum(grade['partition_fraction'].values())==1)
        require((grade['status']=='certified')==all(z['status']=='certified' for z in cells))
        times = sorted(set(np.linspace(0.,1.,513).tolist()) |
            {u for z in cells for u in (z['start'], (z['start']+z['end'])/2, z['end'])})
        margins = {}
        for u in times:
            q = c[-1].copy()
            for row in c[-2::-1]:
                q = q*u+row
            x = np.r_[q[:3], np.zeros(3), q[3:]]
            _,_,points = g.rig.points(x,g.rotation)
            raw = g.rig.chains[0].pad_down_margin(g.rig._rots[0])
            margins[u] = raw
            poses += 1
            safe_sites += raw >= -1e-9
            failure_sites += raw < -1e-9
        for z in cells:
            mid = (z['start']+z['end'])/2
            require(z['start'] < z['end'])
            if z['status']=='certified':
                require(all(margins[u]>=-1e-9 for u in (z['start'],mid,z['end'])))
            if z['status']=='witnessed_violation':
                require(margins[mid] < -1e-9)
                reproduced_witnesses += 1
        if grade['status']=='certified':
            require(min(margins.values())>=-1e-9)
        statuses[grade['status']] += 1
        edge_reports.append(dict(layer=i,before_state=j,after_state=k,sites=len(times),
            native_failure_sites=sum(v < -1e-9 for v in margins.values()),
            native_minimum_margin=min(margins.values())+1e-9))
    require(dict(statuses)==r['summary']['refined_statuses'])
    require(reproduced_witnesses>0)
    require(blocked)
    report = dict(schema='piano-thumb-independent-local-evidence/v1', status='reported',
        result=str(result_path),result_sha256=hashlib.sha256(result_bytes).hexdigest(),
        assertions_satisfied=checks,sources_hash_checked=len(r['input_hashes']),
        independently_inventoried_thumb_states=len(bank),summary=dict(statuses),
        native_replay_poses=poses,native_safe_sites=safe_sites,native_failure_sites=failure_sites,
        reproduced_violation_witnesses=reproduced_witnesses,
        production_emitter_poses_suppressed_by_facing_gate=blocked,
        valid_facing_poses_with_emitted_depth=emitted,ungated_poses_without_emitted_depth=contact_missing,
        edges=edge_reports,interval_soundness_proved_by_tests=False,
        performance_accepted=False,host_checkpoint=False)
    (out/'AUDIT.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    (out/'audit_source.py').write_bytes(Path(__file__).read_bytes())
    print('AUDIT',json.dumps({k:v for k,v in report.items() if k not in (
        'edges','production_emitter_poses_suppressed_by_facing_gate')}),flush=True)
    print('EMITTER_BLOCKED',len(blocked),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('result',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    audit(a.result,a.out)
