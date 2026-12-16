"""Sampled level-2 limit-surface audit for idle-coordinate experiments.

CPU linear blend skin followed by the same level-2 limit subdivision. Reports
all key/case intersections, not just pads or successful notes; no acceptance.
Use actual Blender parity separately to validate this reconstruction.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from lab.piano_random_probe import ROOT
from blockout.skin import Skin
from blockout.piano_geometry import scene_from_animation
from lab.short_hand_continuous_skin_repair import surface_geometry


def inspect(path, indices):
    animation = json.loads(path.read_text())
    skins = {s: Skin(s, scale=animation['hand_scale']) for s in 'LR'}
    surfaces = {s: surface_geometry(skins[s])[0] for s in 'LR'}
    rows = []
    for i in indices:
        frame = animation['frames'][i]
        scene = scene_from_animation(animation, frame)
        for side, skin in skins.items():
            operator, quads = surfaces[side]
            vertices = operator @ skin.from_frame(frame['hands'][side])
            triangles = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]],
                                        quads[:, [0, 1, 3]], quads[:, [1, 2, 3]]])
            boxes = scene.candidates(vertices)
            distances, _ = scene.closest(vertices, boxes)
            contacts = scene.triangle_contacts(vertices, triangles, tolerance=1e-5)
            weights = np.asarray(operator @ skin.weights)
            digits = np.array([sum(weights[:, skin.bone_index[b]] for b in skin.names
                                    if b.startswith(f'finger{digit}-')) for digit in range(1, 6)]).T
            dominant = digits.argmax(1)
            finger_region = digits.max(1) > .5
            idle = np.array([p is None for p in frame['hands'][side]['assigned_keys']])
            idle_region = finger_region & idle[dominant]
            rows.append(dict(frame=i, side=side, vertices=len(vertices),
                penetrating_vertices_over_1mm=int((distances < -.001).sum()),
                idle_penetrating_vertices_over_1mm=int(((distances < -.001)&idle_region).sum()),
                max_vertex_penetration_mm=float(max(0., -distances.min())*1000),
                triangle_box_pairs=sum(len(ids) for _, ids in contacts),
                intersecting_quads=len(set(int(t)%len(quads) for _, ids in contacts for t in ids)),
                boxes=[dict(name=scene.specs[b].name, triangle_pairs=len(ids)) for b, ids in contacts]))
        print('SKIN_SITE', path.name, i, flush=True)
    return dict(source=str(path), source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        surface='CPU skin then level-2 Catmull-Clark limit; both quad diagonals',
        scope='declared frame samples; complete both-hand surface vs key/case solids',
        self_intersections_audited=False, interframe_clearance=False, naturalness_validated=False,
        performance_accepted=False, rig_promoted=False, records=rows,
        summary=dict(sampled_hand_frames=len(rows),
            hand_frames_with_vertex_penetration_over_1mm=sum(r['penetrating_vertices_over_1mm']>0 for r in rows),
            penetrating_vertices_over_1mm=sum(r['penetrating_vertices_over_1mm'] for r in rows),
            idle_penetrating_vertices_over_1mm=sum(r['idle_penetrating_vertices_over_1mm'] for r in rows),
            triangle_box_pairs=sum(r['triangle_box_pairs'] for r in rows),
            max_vertex_penetration_mm=max(r['max_vertex_penetration_mm'] for r in rows)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--frames', default='0,8,16,24,32,40,47')
    a = p.parse_args()
    indices = [int(i) for i in a.frames.split(',')]
    report = dict(status='reported', frames=indices, **{name: inspect(path, indices) for name, path in
        [('baseline', a.baseline), ('candidate', a.candidate)]})
    with a.out.open('x') as f:
        json.dump(report, f, indent=2); f.write('\n')
    print('SAMPLED_SKIN_MEASURED', json.dumps({k: report[k]['summary'] for k in ('baseline','candidate')}), flush=True)


if __name__ == '__main__':
    main()
