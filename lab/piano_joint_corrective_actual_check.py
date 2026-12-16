"""Check independently exported Blender subdivision against protected CPU collar.

Reports sampled actual right-hand surface geometry, not whole-performance approval.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections
from lab.short_hand_continuous_skin_repair import surface_geometry


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('checks',type=Path)
    p.add_argument('original',type=Path);p.add_argument('corrected',type=Path)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--iterations',type=int,default=24)
    a=p.parse_args();source=json.loads(a.source.read_bytes());checks=json.loads((a.checks/'RESULT.json').read_bytes())
    sha=hashlib.sha256(a.source.read_bytes()).hexdigest()
    if sha!=checks['source_sha256']:raise ValueError('Source changed')
    skins={s:Skin(s,scale=source['hand_scale']) for s in 'LR'}
    surfaces={s:surface_geometry(sk)[0] for s,sk in skins.items()}
    reports={k:json.loads((d/'ACTUAL.json').read_bytes()) for k,d in [('original',a.original),('corrected',a.corrected)]}
    rows=[]
    expected_frames=sorted(r['frame'] for r in checks['rows'] if (r.get('iterations')==a.iterations or a.iterations==-1) and r['frame'] in (16,17,18))
    for variant,directory in [('original',a.original),('corrected',a.corrected)]:
        if reports[variant]['source_sha256']!=sha:raise ValueError('Actual export is not same source')
        if not expected_frames or sorted(r['frame'] for r in reports[variant]['records'])!=expected_frames:
            raise ValueError('Missing, empty or mismatched actual Blender exports')
        for record in reports[variant]['records']:
            i=record['frame']
            basefile=a.checks/(f'BASE_f{i}.npz' if a.iterations==-1 else f'BASE_f{i}_n{a.iterations}.npz')
            with np.load(basefile,allow_pickle=False) as d:base=d[variant]
            predicted=np.concatenate([surfaces[s][0]@base[skins[s].vertex_ids] for s in 'LR'])
            actualfile=directory/f'ACTUAL_f{i}.npz'
            with np.load(actualfile,allow_pickle=False) as d:actual=d['vertices'];faces=d['faces'];tri=d['triangles']
            errors,mapping=cKDTree(predicted).query(actual)
            errors=np.r_[errors,cKDTree(actual).query(predicted)[0]]
            if errors.max()>.00001 or len(np.unique(mapping))!=len(predicted):raise ValueError('Subdivision parity mismatch')
            # Map *actual* vertices into CPU indices; never replace with expected positions.
            remapped=np.empty_like(actual);remapped[mapping]=actual
            leftn=surfaces['L'][0].shape[0];rv=remapped[leftn:]
            mappedfaces=mapping[faces];rightfaces=mappedfaces[np.all(mappedfaces>=leftn,axis=1)]-leftn
            def ordered(polygons):
                q=np.sort(polygons,axis=1)
                return q[np.lexsort(q.T[::-1])]
            expected_faces=np.concatenate([surfaces['L'][1],surfaces['R'][1]+leftn])
            if not np.array_equal(ordered(expected_faces),ordered(mappedfaces)):
                raise ValueError('Actual evaluated quad topology differs')
            ss=quad_self_intersections(rv,rightfaces)
            rows.append(dict(variant=variant,frame=i,maximum_error_mm=float(errors.max()*1000),
                bijective_mapping=True,actual_face_topology_matches=True,actual_right_self_crossings=ss['unexpected_surface_intersections'],
                actual_right_self_clear=ss['surface_intersection_clear'],actual_right_degenerate=ss['degenerate_triangles'],
                actual_sha256=hashlib.sha256(actualfile.read_bytes()).hexdigest(),
                base_sha256=hashlib.sha256(basefile.read_bytes()).hexdigest()))
            print('ACTUAL_COLLAR_CHECK',json.dumps(rows[-1]),flush=True)
    result=dict(status='reported',source_sha256=sha,rows=rows,
        actual_corrected_three_sites_clear=len(rows)==2*len(expected_frames) and all(r['actual_right_self_clear'] for r in rows if r['variant']=='corrected'),
        scope='Actual Blender subdivision, both diagonals, right hand at listed sites only.',
        naturalness_accepted=False,continuous_motion_checked=False,promoted=False)
    with a.out.open('x') as f:json.dump(result,f,indent=2)

if __name__=='__main__':main()
