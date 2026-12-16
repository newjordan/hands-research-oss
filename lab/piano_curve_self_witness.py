"""Localize detour self-crossings; confirm against actual evaluated Blender triangles."""
import argparse,json,hashlib,importlib.util
from pathlib import Path
from collections import Counter
from scipy.spatial import cKDTree
import numpy as np
from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections,self_intersections
from lab.short_hand_continuous_skin_repair import surface_geometry


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('trial',type=Path);p.add_argument('--fraction',type=float,default=.5);p.add_argument('--blender',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    raw=(a.trial/'curve.json').read_bytes();data=json.loads(raw)
    spec=importlib.util.spec_from_file_location('witness_curve',a.trial/'solver.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    curve=m.Curve(data['source'],data['first'],data['second']);frame=curve.frame(a.fraction,np.asarray(data['controls']))
    skin=Skin('R',scale=data['source']['hand_scale']);surface,_=surface_geometry(skin);vertices=surface[0]@skin.from_frame(frame['hands']['R']);weights=surface[0]@skin.weights
    ss=quad_self_intersections(vertices,surface[1]);dominant=np.argmax(weights,axis=1)
    names=skin.names if hasattr(skin,'names') else list(skin.bone_index)
    names=[k for k,v in sorted(skin.bone_index.items(),key=lambda kv:kv[1])]
    groups=[]
    for result in ss['triangulations']:
        groups.extend(result['witnesses'])
    # First namespace is enough to localize uniform diagonal-0 witnesses.
    faces=surface[1];tri=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]);loc=[];hist=Counter()
    for first,second in ss['triangulations'][0]['pairs']:
        a_ids,b_ids=tri[first],tri[second]
        labels=tuple(sorted((names[int(np.bincount(dominant[a_ids]).argmax())],names[int(np.bincount(dominant[b_ids]).argmax())])))
        hist[labels]+=1
        if len(loc)<8:loc.append(dict(triangle_indices=[first,second],bone_regions=labels,vertices_a=vertices[a_ids].tolist(),vertices_b=vertices[b_ids].tolist()))
    braw=a.blender.read_bytes();b=np.load(a.blender)
    actual=self_intersections(b['blender'],b['blender_triangles'])
    distance,mapping=cKDTree(b['blender']).query(vertices)
    if distance.max()>.00001 or len(np.unique(mapping))!=len(vertices):
        raise ValueError('Right-hand CPU/Blender mapping not bijective within 0.01 mm')
    reverse=np.full(len(b['blender']),-1,dtype=int);reverse[mapping]=np.arange(len(vertices))
    actual_tri=reverse[b['blender_triangles']]
    actual_tri=actual_tri[np.all(actual_tri>=0,axis=1)]
    right_actual=self_intersections(b['blender'][mapping],actual_tri)
    report=dict(status='reported',fraction=a.fraction,curve_sha256=hashlib.sha256(raw).hexdigest(),blender_sha256=hashlib.sha256(braw).hexdigest(),
        cpu_full_quad=ss,diagonal0_bone_pair_histogram=[dict(regions=k,pairs=v) for k,v in hist.items()],localization=loc,
        actual_blender_triangle_check=actual,right_actual_blender_triangle_check=right_actual,
        right_mapping_max_error_mm=float(distance.max()*1000),accepted=False)
    with a.out.open('x') as f:json.dump(report,f,indent=2)
    print('SELF_WITNESS_REPORTED',json.dumps(dict(cpu_crossings=ss['unexpected_surface_intersections'],bone_pairs=report['diagonal0_bone_pair_histogram'],actual_blender_crossings=actual['unexpected_surface_intersections'],actual_blender_kinds=actual['kinds'])),flush=True)


if __name__=='__main__':main()
