"""Lab bounded blend-profile sweep, exact folds/distal/neutral area diagnostics."""
import argparse,copy,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import numpy as np
from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.piano_joint_axial_reblend import axial_reblend
from lab.piano_joint_sections import section_loops


def measure(job):
    source,index,width,center,mix,out=job
    anim=json.loads(Path(source).read_bytes());sk=Skin('R',scale=anim['hand_scale']);h=anim['frames'][18]['hands']['R'];(op,faces),distal=surface_geometry(sk)
    contact=np.unique(np.concatenate([x[0] for x in distal.values()]));protected=np.unique(op[contact].indices)
    original=sk.from_frame(h);x=original.copy()
    for digit in (3,4):x=axial_reblend(sk,h,x,digit,protected,width,center,mix)
    if not np.array_equal((op@x)[contact],(op@original)[contact]):raise ValueError('Distal geometry changed')
    v=op@x;ss=quad_self_intersections(v,faces);sections=[];tri=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]])
    for digit in (3,4):
        b=f'finger{digit}-2';angles=copy.deepcopy(h['angles']);angles[b]['flex']*=.5
        rr,hh,_=sk.sk.fk(h['root']['rot'],h['root']['pos'],angles);normal=rr[b][:,1];axis=rr[b]@sk.sk.axes[b]['flex']
        sections.append(dict(digit=digit,**section_loops(v,tri,hh[b]+normal*.000017,normal,axis,select_origin=True)))
    row=dict(index=index,width_mm=1000*width,center_mm=1000*center,mix=mix,crossings=ss['unexpected_surface_intersections'],clear=ss['surface_intersection_clear'],degenerate=ss['degenerate_triangles'],sections=sections,distal_exactly_unchanged=True)
    Path(out,f'ROW_{index}.json').write_text(json.dumps(row,indent=2));np.savez_compressed(Path(out,f'BASE_{index}.npz'),corrected=x)
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    cases=[(w,c,1.) for w in (.004,.008,.012) for c in (-.003,0.,.003)]
    jobs=[(str(a.source.resolve()),i,w,c,m,str(a.out.resolve())) for i,(w,c,m) in enumerate(cases)]
    with ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('spawn')) as pool:
        rows=list(pool.map(measure,jobs))
    for row in rows:print('AXIAL_PROBE',json.dumps(row),flush=True)
    (a.out/'RESULT.json').write_text(json.dumps(dict(status='reported',rows=rows,promoted=False),indent=2))

if __name__=='__main__':main()
