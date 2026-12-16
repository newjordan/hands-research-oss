"""Export unchanged entry quintics to native renderer poses; no pose smoothing.

Review playback alone is slowed. Full-precision FK, explicit model ID, and the
strict production key emitter are used; no physical hammer or full-skin claim.
"""
import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
from blockout import piano
from blockout.performer import Body
from blockout.rig.pose_io import serialize_hand
from blockout.rig.skeleton import HAND_MODEL_ID
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff, value


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--frames',type=int,default=144)
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    cp=args.candidate/'CANDIDATE.json'
    c=json.loads(cp.read_text());proto=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(json.loads(proto.read_text()))
    q,v,a=(np.array(c[k]) for k in ('coordinates','velocities','accelerations'));ts=np.array(c['times'])
    coeff=[power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h) for i,h in enumerate(np.diff(ts))]
    body=Body([0.,-.40,-.45]);frames=[];d=g.by_id[15]
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
        for t in np.linspace(ts[0],ts[-1],args.frames):
            i=min(int(np.searchsorted(ts,t,side='right'))-1,len(ts)-2)
            pose=value(coeff[i],(t-ts[i])/(ts[i+1]-ts[i]));x=np.r_[pose[:3],np.zeros(3),pose[3:]]
            rr,rp,points=g.rig.points(x,g.rotation);pads=g.rig.effectors(points,g.rig._rots)
            permitted=bool(d.start-g.spec.attack_lead<=t<=d.end+g.spec.release_tail)
            act=[(69,g.keyboard[69]['x'],g.keyboard[69]['top']) if permitted else None]+[None]*4
            solved={g.side:(x,rr,rp,points,[permitted]+[False]*4,pads,pose[:3],[0.]*5)}
            depths,press=piano._solved_key_depth({g.side:dict(act=[act])},0,solved,g.keyboard)
            hand=serialize_hand(g.rig,x,rr,rp,points,pads,[float(permitted)]+[0.]*4,[69 if permitted else None]+[None]*4,pose[:3])
            b=body.pose(0.,0.,0.,0.,{g.side:hand['wrist']});hand['elbow']=b['elbows'][g.side]
            frames.append(dict(t=float(t-ts[0]),source_time=float(t),keys={str(p):float(z) for p,z in depths.items()},press={str(p):z for p,z in press.items()},hands={g.side:hand},body=b))
    anim=dict(fps=30,centre_x=float(g.keyboard[69]['x']),hand_model='mpfb',hand_model_id=HAND_MODEL_ID,hand_scale=float(g.rig.sk.scale),keyboard=list(g.keyboard.values()),frames=frames,
        review_only=True,slowdown=(args.frames/30)/(ts[-1]-ts[0]),geometry=dict(key_shape='rectangular'))
    (args.out/'entry.anim.json').write_text(json.dumps(anim,allow_nan=False)+'\n')
    facts=dict(schema='thumb-entry-video-export/v1',candidate=str(cp),candidate_sha256=hashlib.sha256(cp.read_bytes()).hexdigest(),protocol_sha256=hashlib.sha256(proto.read_bytes()).hexdigest(),
        source_start=float(ts[0]),source_end=float(ts[-1]),frames=len(frames),fps=30,review_slowdown=anim['slowdown'],
        production_emitter_used=True,pose_interpolation='original full-precision quintic power coefficients; no smoothing or pose scaling',
        audio='silent: physical hammer onset not validated',performance_accepted=False,full_skin_certified=False)
    (args.out/'EXPORT.json').write_text(json.dumps(facts,indent=2)+'\n');print(json.dumps(facts),flush=True)


if __name__=='__main__':main()
