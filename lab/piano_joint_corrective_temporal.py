"""Seventeen sampled original-clock poses: skin correction, not motion repair."""
import argparse,hashlib,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import numpy as np
from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections
from lab.piano_random_probe import piano
from lab.piano_joint_corrective import BendCollar
from lab.short_hand_continuous_skin_repair import surface_geometry
from blockout.rig.motion import interpolate_complete_frame

def site(job):
    source,u,out=job
    anim=json.loads(Path(source).read_bytes());rigs={s:piano._rig(s) for s in 'LR'}
    position=16+2*u;i=min(int(position),17);fraction=position-i
    f=interpolate_complete_frame(anim['frames'][i],anim['frames'][i+1],fraction,rigs)
    sk=Skin('R',scale=anim['hand_scale']);(op,faces),distal=surface_geometry(sk)
    ids=np.unique(np.concatenate([v[0] for v in distal.values()]));protected=np.unique(op[ids].indices)
    base=sk.from_frame(f['hands']['R']);changed=base.copy()
    for digit in (3,4):
        c=BendCollar(sk,digit=digit,protected_indices=protected)
        changed=c.apply(changed,f['hands']['R']['angles'][f'finger{digit}-2']['flex'],24,.5)
    before=op@base;after=op@changed
    if not np.array_equal(before[ids],after[ids]):raise ValueError('Distal patch changed')
    ss=quad_self_intersections(after,faces)
    index=round(u*16);np.savez_compressed(Path(out)/f'SITE_{index:02d}.npz',before=before,after=after)
    return dict(fraction=u,score_time=anim['start']+f['t'],crossings=ss['unexpected_surface_intersections'],degenerate=ss['degenerate_triangles'],clear=ss['surface_intersection_clear'],distal_exactly_unchanged=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False);raw=a.source.read_bytes();rows=[]
    with ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('spawn')) as pool:
        for r in pool.map(site,[(str(a.source.resolve()),float(u),str(a.out.resolve())) for u in np.linspace(0,1,17)]):rows.append(r);print('COLLAR_TEMPORAL_SITE',json.dumps(r),flush=True)
    arrays=[np.load(a.out/f'SITE_{i:02d}.npz') for i in range(17)];dt=2/anim_fps(raw)/16
    motion={}
    for name in ('before','after'):
        positions=np.asarray([v[name] for v in arrays]);motion[name]={}
        for order,label in ((1,'speed_m_s'),(2,'acceleration_m_s2'),(3,'jerk_m_s3')):
            values=np.linalg.norm(np.diff(positions,n=order,axis=0),axis=2)/dt**order
            motion[name][label]=dict(max=float(values.max()),p99=float(np.quantile(values,.99)))
    for v in arrays:v.close()
    report=dict(status='reported',source_sha256=hashlib.sha256(raw).hexdigest(),rows=rows,surface_finite_differences=motion,sampled_skin_clear=all(r['clear'] for r in rows),continuous_proof=False,contact_motion_accepted=False,promoted=False)
    (a.out/'RESULT.json').write_text(json.dumps(report,indent=2))

def anim_fps(raw):return json.loads(raw)['fps']
if __name__=='__main__':main()
