"""Lab-only full surface check of protected middle/ring skin collars.

No source pose, clock, asset, key width or collision exclusion is changed.
Saves posed BASE meshes for a separate Blender renderer to subdivide and audit.
"""
import argparse,hashlib,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import numpy as np
from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections

from blockout.piano_geometry import scene_from_animation
from blockout.skin_action import skin_key_action
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.piano_joint_corrective import BendCollar,corrected_skin


def actions(animation,frame,vertices,distal,triangles):
    result={}
    for digit,(ids,_tris) in distal.items():
        v=vertices[ids]
        for key in animation['keyboard']:
            half=key['w']/2
            if v[:,0].max()<key['x']-half or v[:,0].min()>key['x']+half or v[:,1].max()<key['y0'] or v[:,1].min()>.150:continue
            p=int(key['pitch'])
            row=skin_key_action(v,lambda d,p=p:scene_from_animation(animation,dict(frame,keys={**frame['keys'],str(p):d})),p,triangles=_tris)
            if row.depth>1e-5:
                result[str(p)]=max(result.get(str(p),0.),float(row.depth))
    return result


def measure(job):
    source,frame_id,iterations,out=job
    anim=json.loads(Path(source).read_bytes());frame=anim['frames'][frame_id]
    skins={s:Skin(s,scale=anim['hand_scale']) for s in 'LR'}
    skin=skins['R'];surface,distal=surface_geometry(skin);op,faces=surface
    contact_ids=np.unique(np.concatenate([x[0] for x in distal.values()]));protected=np.unique(op[contact_ids].indices)
    original=skin.from_frame(frame['hands']['R']);corrected=original.copy()
    for digit in (3,4):
        collar=BendCollar(skin,digit=digit,protected_indices=protected)
        angle=frame['hands']['R']['angles'][f'finger{digit}-2']['flex']
        corrected=collar.apply(corrected,angle,iterations,.5)
    before=op@original;after=op@corrected
    if not np.array_equal(before[contact_ids],after[contact_ids]):raise ValueError('Distal skin changed')
    self_rows={n:quad_self_intersections(v,faces) for n,v in [('original',before),('corrected',after)]}
    triangles=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]],faces[:,[0,1,3]],faces[:,[1,2,3]]])
    achieved=actions(anim,frame,before,distal,triangles)
    scene=scene_from_animation(anim,dict(frame,keys=achieved));depth,_=scene.closest(after,scene.candidates(after))
    hits=scene.triangle_contacts(after,triangles,tolerance=1e-5)
    row=dict(frame=frame_id,iterations=iterations,original_crossings=self_rows['original']['unexpected_surface_intersections'],
        corrected_crossings=self_rows['corrected']['unexpected_surface_intersections'],
        self_clear=self_rows['corrected']['surface_intersection_clear'],degenerate=self_rows['corrected']['degenerate_triangles'],
        distal_exactly_unchanged=True,achieved_actions=achieved,achieved_actions_exactly_unchanged=True,
        instrument_vertices=int(np.count_nonzero(depth< -1e-5)),instrument_triangle_pairs=sum(len(t) for _,t in hits),
        max_penetration_mm=1000*float(max(0.,-depth.min())),max_surface_displacement_mm=1000*float(np.linalg.norm(after-before,axis=1).max()),
        scope='Right-hand geometry only. No change to skeleton/pose/time. Other inherited contacts are not repaired.')
    # Global original mesh order, world coordinates; renderer uses original topology.
    total=len(skins['L'].vertex_ids)+len(skins['R'].vertex_ids)
    base=np.empty((total,3));base[skins['L'].vertex_ids]=skins['L'].from_frame(frame['hands']['L']);base[skin.vertex_ids]=original
    changed=base.copy();changed[skin.vertex_ids]=corrected
    np.savez_compressed(Path(out)/f'BASE_f{frame_id}_n{iterations}.npz',original=base,corrected=changed)
    (Path(out)/f'CHECK_f{frame_id}_n{iterations}.json').write_text(json.dumps(row,indent=2))
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--frames',default='14,16,17,18');p.add_argument('--iterations',default='4,8,12');p.add_argument('--workers',type=int,default=4)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);raw=a.source.read_bytes()
    jobs=[(str(a.source.resolve()),f,n,str(a.out.resolve())) for f in map(int,a.frames.split(',')) for n in map(int,a.iterations.split(','))]
    rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=multiprocessing.get_context('spawn')) as pool:
        for row in pool.map(measure,jobs):rows.append(row);print('PROTECTED_CORRECTIVE_CHECK',json.dumps(row),flush=True)
    if raw!=a.source.read_bytes():raise ValueError('Source changed')
    result=dict(status='reported',source=str(a.source.resolve()),source_sha256=hashlib.sha256(raw).hexdigest(),rows=rows,
        promoted=False,naturalness_accepted=False)
    (a.out/'RESULT.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':main()
