"""Two-hand BOTH/mixed surface context at frozen Blender samples.

Adapter around pre-existing quad_self_intersections, not a new acceptance gate.
Maps side labels bijectively from the unchanged analytic LBS correspondence and
counts ALL pair buckets. Whole self collision, not just fingers, is included.
Body/costume, volume containment, positive clearance and continuous time excluded.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from scipy.spatial import cKDTree
from blockout.mesh_self import quad_self_intersections
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.native_joint_path_trial import publish,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('experiment',type=Path)
    p.add_argument('--frames',default='2,5',help='Selected clipped native42 and unseen .431, not whole performance')
    p.add_argument('--output',default='TWO_HAND_CONTEXT.json')
    p.add_argument('--parity',default='blender_display.json',help='Fresh externally checked actual-mesh report')
    args=p.parse_args();folder=args.experiment.resolve();folder.relative_to(ROOT)
    parity_path=folder/args.parity
    parity_path.resolve().relative_to(ROOT)
    parity=json.loads(parity_path.read_text())
    if parity['passed'] is not True or parity['hand_scale']!=.7284:
        raise ValueError('Externally checked normal-scale actual mesh required')
    selected=[int(i) for i in args.frames.split(',')]
    records=[]
    for index in selected:
        record=next(r for r in parity['records'] if r['frame']==index)
        mesh=Path(record['data_file']);mesh.relative_to(ROOT)
        with np.load(mesh,allow_pickle=False) as data:
            vertices,faces=data['blender'].copy(),data['blender_faces'].copy()
            points=[];labels=[]
            for side in ('L','R'):
                skin=Skin(side,scale=.7284)
                operator,_=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
                points.append(np.asarray(operator@data[side]));labels.extend([side]*operator.shape[0])
        expected=np.concatenate(points);labels=np.asarray(labels)
        error,mapping=cKDTree(expected).query(vertices)
        if not np.array_equal(np.sort(mapping),np.arange(len(expected))) or error.max()*1000.>.01:
            raise ValueError('Actual mesh side mapping is not a .01mm-gated bijection')
        labels=labels[mapping]
        if not np.all(labels[faces]==labels[faces][:,:1]):
            raise ValueError('A quad spans independently driven hands')
        audit=quad_self_intersections(vertices,faces)
        alternatives=[np.r_[faces[:,[0,1,2]],faces[:,[0,2,3]]],
                      np.r_[faces[:,[1,2,3]],faces[:,[1,3,0]]]]
        buckets=[]
        for part,triangles in zip(audit['triangulations']+[audit['cross_diagonal']],alternatives+[np.concatenate(alternatives)]):
            counts=Counter()
            for first,second in part['pairs']:
                a=set(labels[triangles[first]]);b=set(labels[triangles[second]])
                if len(a)!=1 or len(b)!=1:raise ValueError('Mixed-side triangle')
                counts['interhand' if a!=b else next(iter(a))+'_self']+=1
            if sum(counts.values())!=part['unexpected_surface_intersections']:
                raise ValueError('Scope buckets do not reconcile whole-surface count')
            buckets.append(dict(counts))
        row=dict(frame=index,mesh=mesh.relative_to(ROOT).as_posix(),mesh_sha256=sha(mesh),
            mapping_maximum_delta_mm=float(error.max()*1000.),scope_counts=buckets,
            maximum_interhand_intersections=max(b.get('interhand',0) for b in buckets),
            maximum_left_self_intersections=max(b.get('L_self',0) for b in buckets),
            maximum_right_self_intersections=max(b.get('R_self',0) for b in buckets),audit=audit)
        records.append(row);print(json.dumps({k:v for k,v in row.items() if k!='audit'}),flush=True)
    payload=dict(schema='surface-contact-two-hand-context/v1',status='reported',records=records,
        parity_path=parity_path.relative_to(ROOT).as_posix(),parity_sha256=sha(parity_path),
        input_sha256={row['mesh']:row['mesh_sha256'] for row in records},
        code_sha256={q.relative_to(ROOT).as_posix():sha(q) for q in [Path(__file__),ROOT/'blockout/mesh_self.py',ROOT/'blockout/triangle_contact.py']},
        scope='Selected actual Blender two-hand skin surface only, both/mixed diagonals; no volume/body/costume/distance or continuous certificate',rig_promoted=False)
    publish(folder/args.output,payload)
    print('SELECTED_TWO_HAND_CONTEXT_REPORTED; NOT_PLAYING_ACCEPTANCE')


if __name__=='__main__':main()
