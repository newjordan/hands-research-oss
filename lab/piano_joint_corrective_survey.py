"""Static actual-geometry survey of an opt-in lab middle-PIP corrective.

Never changes an asset or source pose. Candidate cannot be promoted from here.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib,json,multiprocessing
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.piano_joint_corrective import BendCollar,corrected_skin


def measure(job):
    source,frame_id,iterations,strength,radius,index,output,protect=job
    animation=json.loads(Path(source).read_bytes());hand=animation['frames'][frame_id]['hands']['R']
    skin=Skin('R',scale=animation['hand_scale']);surface,distal=surface_geometry(skin)
    contact_ids=np.unique(np.concatenate([x[0] for x in distal.values()]))
    protected=np.unique(surface[0][contact_ids].indices) if protect else None
    correction=BendCollar(skin,radius=radius,protected_indices=protected);base=skin.from_frame(hand)
    posed=corrected_skin(skin,hand,correction,iterations,strength)
    before=surface[0]@base;after=surface[0]@posed;self_result=quad_self_intersections(after,surface[1])
    distal_error=max(float(np.max(np.linalg.norm(after[ids]-before[ids],axis=1))) for ids,_ in distal.values())
    faces=surface[1];triangles=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]])
    def volume(v):
        t=v[triangles];return abs(float(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6))
    v0,v1=volume(before),volume(after)
    row=dict(index=index,frame=frame_id,iterations=iterations,strength=strength,radius_mm=1000*radius,
        self_clear=self_result['surface_intersection_clear'],self_crossings=self_result['unexpected_surface_intersections'],
        degenerate=self_result['degenerate_triangles'],distal_max_change_mm=1000*distal_error,
        base_changed_vertices=len(correction.indices),
        max_displacement_mm=1000*float(np.linalg.norm(after-before,axis=1).max()),
        signed_mesh_volume_change_fraction=v1/v0-1.,
        original_pip_deg=float(np.rad2deg(hand['angles']['finger3-2']['flex'])),
        distal_stencil_protected=protect,
        source_pose_unchanged=True)
    (Path(output)/f'row_{index:02d}.json').write_text(json.dumps(row,indent=2))
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--frame',type=int,default=17)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=4)
    p.add_argument('--protect-distal',action='store_true')
    a=p.parse_args();raw=a.source.read_bytes();a.out.mkdir(parents=True,exist_ok=False)
    cases=[(0,.5,.009),(4,.5,.009),(8,.5,.009),(12,.5,.009),(20,.5,.009),(32,.5,.009),
           (16,.8,.009),(32,.8,.009),(12,.5,.012),(24,.5,.012)]
    jobs=[(str(a.source.resolve()),a.frame,n,s,r,i,str(a.out.resolve()),a.protect_distal) for i,(n,s,r) in enumerate(cases)]
    rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=multiprocessing.get_context('spawn')) as pool:
        for row in pool.map(measure,jobs):rows.append(row);print('COLLAR_CORRECTIVE_SITE',json.dumps(row),flush=True)
    if a.source.read_bytes()!=raw:raise ValueError('Source changed')
    result=dict(status='reported',source=str(a.source.resolve()),source_sha256=hashlib.sha256(raw).hexdigest(),
        rows=rows,promoted=False,naturalness_accepted=False,
        scope='Static experimental skin geometry only; no production enablement or trajectory acceptance')
    (a.out/'RESULT.json').write_text(json.dumps(result,indent=2))


if __name__=='__main__':main()
