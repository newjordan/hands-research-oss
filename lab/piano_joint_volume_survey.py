"""Measure local knuckle shrink and test radial volume restoration, not approval."""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.piano_joint_corrective import BendCollar,inflate_collar


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('checks',type=Path)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    source=json.loads(a.source.read_bytes());skin=Skin('R',scale=source['hand_scale']);(op,faces),distal=surface_geometry(skin)
    triangles=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]])
    ids=np.unique(np.concatenate([x[0] for x in distal.values()]));protected=np.unique(op[ids].indices)
    collars={d:BendCollar(skin,digit=d,protected_indices=protected) for d in (3,4)};rows=[]
    weights=op@skin.weights
    for i in (16,17,18):
        hand=source['frames'][i]['hands']['R'];matrices=skin.transforms(hand['root']['rot'],hand['root']['pos'],hand['angles'],hand['elbow'])
        with np.load(a.checks/f'BASE_f{i}_n24.npz',allow_pickle=False) as data:
            original=data['original'][skin.vertex_ids];corrected=data['corrected'][skin.vertex_ids]
        base=op@original
        def profiles(vertices):
            result={}
            for d in (3,4):
                m=matrices[skin.bone_index[f'finger{d}-2']];local=(vertices-m[:3,3])@m[:3,:3]
                own=weights[:,[j for j,n in enumerate(skin.names) if n.startswith(f'finger{d}-')]].sum(1)>.99
                q=local[own&(abs(local[:,1])<.002)][:,[0,2]]
                result[d]=float(ConvexHull(q).volume*1e6)
            return result
        def plane_sections(vertices):
            result={}
            for d in (3,4):
                m=matrices[skin.bone_index[f'finger{d}-2']];local=(vertices-m[:3,3])@m[:3,:3]
                own=weights[:,[j for j,n in enumerate(skin.names) if n.startswith(f'finger{d}-')]].sum(1)>.99
                t=triangles[np.all(own[triangles],axis=1)]
                edges=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);aa,bb=local[edges[:,0]],local[edges[:,1]]
                select=(aa[:,1]*bb[:,1]<=0)&(abs(aa[:,1]-bb[:,1])>1e-12)
                aa,bb=aa[select],bb[select];u=-aa[:,1]/(bb[:,1]-aa[:,1])
                points=aa+u[:,None]*(bb-aa)
                result[d]=float(ConvexHull(points[:,[0,2]]).volume*1e6)
            return result
        before=profiles(base)
        before_sections=plane_sections(base)
        for factor in (1.,1.15,1.3,1.45):
            v=corrected.copy()
            for d,c in collars.items():v=inflate_collar(skin,hand,v,c,factor)
            surface=op@v;after=profiles(surface);ss=quad_self_intersections(surface,faces)
            if not np.array_equal(base[ids],surface[ids]):raise ValueError('Distal contact changed')
            row=dict(frame=i,factor=factor,profile_hull_area_mm2_before=before,profile_hull_area_mm2_after=after,
                profile_ratios={d:after[d]/before[d] for d in before},crossings=ss['unexpected_surface_intersections'],
                plane_section_hull_mm2_before=before_sections,plane_section_hull_mm2_after=plane_sections(surface),
                self_clear=ss['surface_intersection_clear'],degenerate=ss['degenerate_triangles'],distal_exactly_unchanged=True)
            rows.append(row);print('VOLUME_PROBE',json.dumps(row),flush=True)
            (a.out/f'f{i}_factor{factor}.json').write_text(json.dumps(row,indent=2))
    (a.out/'RESULT.json').write_text(json.dumps(dict(status='reported',rows=rows,
        limitation='Hull-area is a profile proxy, not anatomical tissue volume. Original self-crossed mesh is not a valid volume reference.',promoted=False),indent=2))

if __name__=='__main__':main()
