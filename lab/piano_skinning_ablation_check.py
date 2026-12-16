"""Audit actual Blender skinning ablation exports with existing geometry predicates.

python -m lab.piano_skinning_ablation_check EXPORT.json --out CHECK.json
This is an experiment, not a promotion gate. Volume skinning changes contact skin;
CPU LBS is used ONLY to map vertex identities in the LBS baseline, never to stand
in for the changed surface. Actual Blender triangles are audited for each mode.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from blockout.mesh_self import self_intersections, quad_self_intersections
from blockout.skin import Skin
from blockout.skin_action import skin_key_action
from blockout.skin_contacts import triangle_key_support
from blockout.piano_geometry import scene_from_animation
from blockout.rig.pose_io import animation_hand_scale, require_current_hand_model
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.piano_phase_skin_refit import duties


def audit(export, row, animation, skin, surface, distal):
    frame = animation['frames'][row['frame']]
    cpu = surface[0]@skin.from_frame(frame['hands']['R'])
    op, cpu_faces = surface
    weights = op@skin.weights
    dominant = np.argmax(weights, axis=1)
    arrays = {}
    for mode, data in row['variants'].items():
        path = Path(data['path'])
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != data['sha256']:
            raise ValueError('Actual geometry changed: '+str(path))
        with np.load(path, allow_pickle=False) as f:
            arrays[mode] = {k: f[k] for k in ('vertices', 'triangles', 'faces')}
    base = arrays['lbs']
    distances, mapping = cKDTree(base['vertices']).query(cpu)
    if distances.max() > .00001 or len(np.unique(mapping)) != len(cpu):
        raise ValueError('LBS identity mapping is not bijective within .01 mm')
    reverse = np.full(len(base['vertices']), -1)
    reverse[mapping] = np.arange(len(mapping))
    required = duties(animation, animation['start']+frame['t'], 'R')
    expected = {p for _, p in required}
    results = {}
    for mode, data in arrays.items():
        if not np.array_equal(base['faces'], data['faces']):
            raise ValueError('Modes have different face identities')
        vertices = data['vertices'][mapping]
        triangles = reverse[data['triangles']]
        triangles = triangles[np.all(triangles >= 0, axis=1)]
        faces = reverse[data['faces']]
        faces = faces[np.all(faces >= 0, axis=1)]
        if set(map(tuple, np.sort(faces, axis=1))) != set(map(tuple, np.sort(cpu_faces, axis=1))):
            raise ValueError('Right-hand surface topology mapping differs')
        actual_self = self_intersections(vertices, triangles)
        quad_self = quad_self_intersections(vertices, faces)
        histogram = Counter()
        for a, b in actual_self['pairs']:
            names = tuple(sorted(skin.names[int(np.bincount(dominant[triangles[t]]).argmax())] for t in (a,b)))
            histogram[names] += 1
        actions, action_details = {}, []
        distal_triangles = {}
        for digit, (ids, _) in distal.items():
            local = np.full(len(vertices), -1)
            local[ids] = np.arange(len(ids))
            tri = local[triangles[np.isin(triangles, ids).all(1)]]
            distal_triangles[digit] = tri
            v = vertices[ids]
            for key in animation['keyboard']:
                pitch, half = int(key['pitch']), float(key['w'])/2
                if v[:,0].max()<key['x']-half or v[:,0].min()>key['x']+half:
                    continue
                if v[:,1].max()<key['y0'] or v[:,1].min()>.150:
                    continue
                action = skin_key_action(v, lambda d,p=pitch: scene_from_animation(animation,
                    dict(frame,keys={**frame['keys'],str(p):d}), music_desk=True), pitch, triangles=tri)
                if action.depth>0:
                    actions[str(pitch)] = max(actions.get(str(pitch),0.), action.depth)
                    action_details.append(dict(digit=digit,pitch=pitch,depth=action.depth,
                        supported=action.supported,reason=action.reason))
        scene = scene_from_animation(animation, dict(frame,keys=actions))
        hits = scene.triangle_contacts(vertices, triangles, tolerance=1e-5)
        ds, _ = scene.closest(vertices, scene.candidates(vertices))
        support=[]
        for digit,pitch in required:
            ids,_ = distal[digit+1]
            witness=triangle_key_support(vertices[ids],distal_triangles[digit+1],np.arange(len(ids)),pitch,scene)
            support.append(dict(digit=digit+1,pitch=pitch,depth=actions.get(str(pitch),0.),**witness))
        wrong={p:d for p,d in actions.items() if int(p) not in expected and d>=.5}
        delta=np.linalg.norm(vertices-base['vertices'][mapping],axis=1)*1000
        result=dict(actual_self_crossings=actual_self['unexpected_surface_intersections'],
            quad_self_crossings=quad_self['unexpected_surface_intersections'],
            crossing_regions=[dict(regions=k,pairs=v) for k,v in histogram.items()],
            achieved_actions=actions,action_details=action_details,required_support=support,
            held=all(r['supported'] and r['depth']>=.8 for r in support),
            unintended_half_travel=wrong,key_triangle_pairs=sum(len(h) for _,h in hits),
            max_vertex_penetration_mm=float(max(0.,-ds.min())*1000),
            changed_skin_max_mm=float(delta.max()),changed_skin_rms_mm=float(np.sqrt(np.mean(delta**2))),
            actual_self=actual_self,quad_self=quad_self)
        results[mode]=result
        print('SKINNING_ABLATION_MEASURED',json.dumps(dict(frame=row['frame'],mode=mode,
            **{k:v for k,v in result.items() if k not in ('actual_self','quad_self','action_details','required_support')})),flush=True)
    return dict(frame=row['frame'],score_time=row['score_time'],lbs_mapping_max_mm=float(distances.max()*1000),results=results)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('export',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--frame',type=int)
    a=p.parse_args()
    if a.out.exists():raise ValueError('Fresh output required')
    raw=a.export.read_bytes();export=json.loads(raw)
    source=Path(export['source']);source_raw=source.read_bytes()
    if hashlib.sha256(source_raw).hexdigest()!=export['source_sha256']:raise ValueError('Source changed')
    animation=json.loads(source_raw);require_current_hand_model(animation)
    skin=Skin('R',scale=animation_hand_scale(animation));surface,distal=surface_geometry(skin)
    records=[r for r in export['records'] if a.frame is None or a.frame==r['frame']]
    if not records:raise ValueError('No selected records')
    rows=[audit(export,r,animation,skin,surface,distal) for r in records]
    report=dict(status='reported',export_sha256=hashlib.sha256(raw).hexdigest(),source_sha256=export['source_sha256'],
        records=rows,continuous_time_checked=False,interhand_checked=False,naturalness_accepted=False,promoted=False)
    if a.export.read_bytes()!=raw or source.read_bytes()!=source_raw:raise ValueError('Input changed')
    with a.out.open('x') as f:json.dump(report,f,indent=2)
    print('SKINNING_ABLATION_CHECK_REPORTED',str(a.out),flush=True)


if __name__=='__main__':main()
