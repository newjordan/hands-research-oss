"""Evaluate analytic centerline-volume compensation on the axial winner."""
import argparse,json,multiprocessing
import copy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.piano_joint_axial_volume import compensated_reblend
from lab.piano_joint_sections import section_loops


def measure(job):
    source,index,gain,out=job;s=json.loads(Path(source).read_bytes());skin=Skin('R',scale=s['hand_scale']);(op,faces),dist=surface_geometry(skin)
    ids=np.unique(np.concatenate([x[0] for x in dist.values()]));protected=np.unique(op[ids].indices);h=s['frames'][18]['hands']['R']
    x=compensated_reblend(skin,h,protected,gain=gain);v=op@x;ss=quad_self_intersections(v,faces)
    t=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]);m=skin.transforms(h['root']['rot'],h['root']['pos'],h['angles'],h['elbow'])
    sections=[]
    for d in (3,4):
        bone=f'finger{d}-2';angles=copy.deepcopy(h['angles']);angles[bone]['flex']*=.5
        rr,hh,_=skin.sk.fk(h['root']['rot'],h['root']['pos'],angles)
        cut=section_loops(v,t,hh[bone]+rr[bone][:,1]*.000017,rr[bone][:,1],rr[bone]@skin.sk.axes[bone]['flex'],select_origin=True)
        sections.append(dict(digit=d,**cut))
    row=dict(index=index,gain=gain,crossings=ss['unexpected_surface_intersections'],clear=ss['surface_intersection_clear'],sections=sections)
    Path(out,f'ROW_{index}.json').write_text(json.dumps(row,indent=2));np.savez_compressed(Path(out,f'BASE_{index}.npz'),corrected=x)
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    jobs=[(str(a.source.resolve()),i,g,str(a.out.resolve())) for i,g in enumerate((0.,.5,1.,1.5))]
    with ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('spawn')) as pool:rows=list(pool.map(measure,jobs))
    for r in rows:print('AXIAL_VOLUME',r['gain'],r['crossings'],[(s['digit'],s['valid'],s.get('area_mm2')) for s in r['sections']],flush=True)
    (a.out/'RESULT.json').write_text(json.dumps(dict(status='reported',rows=rows,promoted=False),indent=2))

if __name__=='__main__':main()
