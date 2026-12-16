"""Lab-only middle-finger fold sensitivity at an unchanged source frame.

Separates MCP/PIP coupling from the earlier blanket PIP clamp. Static sensitivity
is not a valid transition. Actual score, source, bones, keyboard and clock immutable.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import os

import numpy as np
from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections
from blockout.rig.skin_contact import pose_vector
from lab.piano_phase_skin_refit import export_hand, evaluate, duties
from lab.piano_random_probe import piano
from lab.short_hand_continuous_skin_repair import surface_geometry


def measure(job):
    source, frame_id, mcp, pip, output, index = job
    animation=json.loads(Path(source).read_bytes());frame=copy.deepcopy(animation['frames'][frame_id])
    skin=Skin('R',scale=animation['hand_scale']);surface,distal=surface_geometry(skin);rig=piano._rig('R')
    hand=frame['hands']['R'];x=pose_vector(rig,hand);x[6+9]=np.deg2rad(mcp);x[6+10]=np.deg2rad(pip)
    frame['hands']['R']=export_hand(rig,hand,x,np.asarray(hand['root']['rot']),frame['body']['shoulders']['R'])
    v=surface[0]@skin.from_frame(frame['hands']['R']);ss=quad_self_intersections(v,surface[1])
    row=dict(index=index,mcp_deg=mcp,pip_deg=pip,self_clear=ss['surface_intersection_clear'],
        self_crossings=ss['unexpected_surface_intersections'],degenerate=ss['degenerate_triangles'])
    if row['self_clear']:
        action=evaluate(animation,frame,'R',frame['hands']['R'],skin,surface,distal)
        expected={p for _,p in duties(animation,animation['start']+frame['t'],'R')}
        row.update(achieved_actions=action['actions'],
            wrong_half_travel={p:d for p,d in action['actions'].items() if int(p) not in expected and d>=.5},
            triangle_box_pairs=action['achieved_scene']['triangle_box_pairs'],
            max_penetration_mm=action['achieved_scene']['max_penetration_mm'])
        candidate=copy.deepcopy(animation);candidate['frames'][frame_id]=frame
        target=Path(output)/f'candidate_{index:02d}.anim.json'
        target.write_text(json.dumps(candidate))
        row['candidate']=str(target)
    (Path(output)/f'row_{index:02d}.json').write_text(json.dumps(row,indent=2))
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--frame',type=int,default=16)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=4)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    raw=a.source.read_bytes();source=json.loads(raw);rig=piano._rig('R');q=pose_vector(rig,source['frames'][a.frame]['hands']['R'])[6:]
    mc,pi=np.rad2deg(q[[9,10]])
    cases=[(float(mc),float(pi)),(0.,float(pi)),(10.,float(pi)),(20.,float(pi)),(float(mc),30.),
           (0.,40.),(10.,40.),(20.,40.),(0.,60.),(10.,60.),(20.,60.),(30.,60.),(20.,70.),(30.,70.)]
    jobs=[(str(a.source.resolve()),a.frame,m,p,str(a.out.resolve()),i) for i,(m,p) in enumerate(cases)]
    rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=multiprocessing.get_context('spawn')) as pool:
        for row in pool.map(measure,jobs):
            rows.append(row);print('MIDDLE_FOLD_SITE',json.dumps(row),flush=True)
    if a.source.read_bytes()!=raw:raise ValueError('Source changed')
    report=dict(status='reported',source=str(a.source.resolve()),source_sha256=hashlib.sha256(raw).hexdigest(),
        source_frame=a.frame,base_mcp_deg=float(mc),base_pip_deg=float(pi),rows=rows,
        scope='Right-hand static shape sensitivity; full held duties, motion joins and naturalness NOT certified',promoted=False)
    (a.out/'RESULT.json').write_text(json.dumps(report,indent=2))
    print('MIDDLE_FOLD_SURVEY_REPORTED',flush=True)


if __name__=='__main__':main()
