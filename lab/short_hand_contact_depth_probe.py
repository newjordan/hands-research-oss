"""Diagnostic native reach on the shortened hand, no pose/asset rescaling.
Compare finite contact depth alternatives with locked palm roll and thumb-pad
orientation. Point reach is not skin/key/naturalness acceptance.
"""
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ['HAND_SCALE']='.7284'
from blockout import midi,piano
from blockout.rig.composure import quiet_pad_targets
import numpy as np


def main():
    source=ROOT/'artifacts/realism/short_hand_playing_pedal_v2'
    notes=[midi.Note(*n) for n in json.loads((source/'notes.json').read_text())]
    key_plan=json.loads((source/'KEY_PLAN.json').read_text())
    piano.FINGER_CONTINUITY=True
    piano.WRIST_CARRY=True
    piano.FREE_CONTROL=True
    score=piano.compile_score(notes,key_action_plan=key_plan,preserve_source_holds=True)
    plan=piano.prepare_plan(compiled_score=score,fps=24,start=280,dur=4,physical_warmup=True)
    results=[]
    for requested_time,side in [(281.083,'R'),(282.792,'L')]:
        j=int(np.argmin(abs(plan.times-requested_time)))
        h=plan.hands[side]
        targets,depth=piano._frame_targets(plan.hands,j)
        rig=piano._rig(side)
        rotation,position=piano._plan_root(h,side,j)
        pressing=[a is not None for a in h['act'][j]]
        base=quiet_pad_targets(rig,rotation,position,targets[side],pressing,h['WF'][j],
            lambda x,y,f:piano.surface_under(x,y,piano.TIP_R[f],depth))
        weights=[np.asarray(piano.PRESS_AXES_BLACK if piano.is_black(h['act'][j][f][0])
            else piano.PRESS_AXES) if pressing[f] else .02 for f in range(5)]
        for white_depth in (None,.055,.075,.095):
            tg=base.copy()
            for f,a in enumerate(h['act'][j]):
                if a is not None and not piano.is_black(a[0]) and white_depth is not None:
                    tg[f,1]=white_depth
                    tg[f,2]=piano.surface(tg[f,0],white_depth,{a[0]:1.})
            W={k:v for k,v in piano.RIG_W.items() if k not in ('press','free')}
            W.update(iters=50,couple=5e-5,thumb_contact_weight=.5,root_rotation_bounds=np.zeros((2,3)),
                activation=h['activation'][j],root_pos=.02)
            env=piano._key_env(depth,pressing,None,rig,
                [None if a is None else a[0] for a in h['act'][j]])
            candidates=[]
            for flex in (None,20.,50.,75.):
                seed=None
                if flex is not None:
                    q=rig.q_rest.copy()
                    for f,ch in enumerate(rig.chains):
                        for k,(bone,name,*_) in enumerate(ch.dofs):
                            if f and name=='flex':
                                q[rig.sl[f]+k]=np.clip(np.radians(flex),ch.lo[k],ch.hi[k])
                    seed=np.r_[position,np.zeros(3),q]
                begin=time.monotonic()
                x,pose,miss=rig.solve(rotation,position,tg,weights,prev=seed,env=env,W=W)
                residual=rig.residuals(x,rotation,position,tg,weights,env,None,W)[0]
                candidates.append((float(residual@residual),x,miss,time.monotonic()-begin,flex))
            cost,x,miss,elapsed,seed=min(candidates,key=lambda r:r[0])
            row=dict(time=float(plan.times[j]),side=side,white_depth=white_depth,cost=cost,
                seed=seed,active=[dict(finger=f,pitch=h['act'][j][f][0],error_mm=miss[f]*1000)
                    for f in range(5) if pressing[f]],root=x[:3].tolist(),elapsed_seconds=elapsed,
                targets=tg.tolist(),performance_accepted=False)
            results.append(row)
            print(json.dumps(row),flush=True)
    (source/'DEPTH_PROBE.json').write_text(json.dumps(results,indent=2)+'\n')


if __name__=='__main__':main()
