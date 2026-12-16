"""Diagnostic proxy threshold crossing of actual gated emitted key depths.

A key-depth threshold is NOT a calibrated acoustic note-on; crossings are sampled
brackets, not interval certificates. Report anticipation rather than silently
calling an early permitted depression a correctly timed note.
"""
import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from blockout import piano
from lab.piano_handoff_trial import put
from lab.piano_moving_arrival_audit_v3 import bezier, casteljau
from lab.piano_pose_slack_trial import graph_from_protocol


def diagnostic(g,c,threshold=.5,samples=2049):
    if not np.isfinite(threshold) or not 0<threshold<1 or not 17<=samples<=10001:
        raise ValueError('finite interior depth threshold and bounded samples required')
    ts=np.asarray(c['times']);q,v,a=(np.asarray(c[k])for k in('coordinates','velocities','accelerations'))
    roles=tuple(map(tuple,c['roles']));rows={s:[]for s,f in roles}
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
      for i,h in enumerate(np.diff(ts)):
          B,_,_=bezier(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
          for t in np.linspace(ts[i],ts[i+1],samples):
              x=casteljau(B,(t-ts[i])/h);rr,rp,pads,ss,_=g._geometry(x)
              act=[None]*5;permitted=[False]*5
              for source,f in roles:
                  d=g.by_id[source]
                  if d.start-g.spec.attack_lead<=t<=d.end+g.spec.release_tail:
                      act[f]=(d.pitch,g.keyboard[d.pitch]['x'],g.keyboard[d.pitch]['top']);permitted[f]=True
              xfull=np.r_[x[:3],np.zeros(3),x[3:]]
              _,_,points=g.rig.points(xfull,g.rotation)
              emitted,_=piano._solved_key_depth({g.side:dict(act=[act])},0,
                  {g.side:(xfull,rr,rp,points,permitted,pads,x[:3],[0.]*5)},g.keyboard)
              for s,f in roles:rows[s].append((float(t),float(emitted.get(g.by_id[s].pitch,0.))))
    results=[]
    for s,f in roles:
        # Remove duplicate polynomial join times without inventing another gate.
        vals=sorted(dict(rows[s]).items());brackets=[]
        for (ta,da),(tb,db)in zip(vals,vals[1:]):
            if da<threshold<=db:
                brackets.append(dict(sampled_bracket=[ta,tb],depth_bracket=[da,db],
                    relative_to_score_onset_seconds=[ta-g.by_id[s].start,tb-g.by_id[s].start]))
        results.append(dict(source=s,pitch=g.by_id[s].pitch,finger=f,score_onset=g.by_id[s].start,
            sampled_upward_crossings=brackets,already_above_at_horizon_start=vals[0][1]>=threshold,
            sampled_peak_pre_score_onset=max((d for t,d in vals if t<g.by_id[s].start),default=None)))
    return dict(schema='gated-emitter-threshold-event-diagnostic/v1',status='reported',threshold=threshold,
        events=results,samples_per_segment=samples,threshold_acoustically_calibrated=False,
        brackets_continuously_certified=False,physical_note_on_certified=False,performance_accepted=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--samples',type=int,default=2049)
    a=p.parse_args();proto=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(json.loads(proto.read_text()));c=json.loads(a.candidate.read_text());r=diagnostic(g,c,samples=a.samples)
    r['candidate_sha256']=hashlib.sha256(a.candidate.read_bytes()).hexdigest()
    r['source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    put(a.out,r);print('EMITTER_EVENT_DIAGNOSTIC',json.dumps(r),flush=True)


if __name__=='__main__':main()
