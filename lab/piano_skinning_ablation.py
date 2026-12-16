"""Actual Blender LBS vs preserve-volume skinning at identical musical poses.

blender -b --factory-startup -P lab/piano_skinning_ablation.py -- ANIM OUT --frames 12,14,16
Lab only: does not change renderer, CPU evaluator, timing, targets, weights or bones.
Exports both variants with shared actual evaluated vertex/triangle indices.
"""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import bpy
import numpy as np


def main():
    argv = sys.argv[sys.argv.index('--')+1:]
    source, out = Path(argv[0]).resolve(), Path(argv[1]).resolve()
    opts = dict(zip(argv[2::2], argv[3::2]))
    ids = [int(i) for i in opts.get('--frames', '12,14,16').split(',')]
    if len(ids) != len(set(ids)) or not ids:
        raise ValueError('Unique nonempty frame indices required')
    out.mkdir(parents=True, exist_ok=False)
    raw = source.read_bytes()
    anim = json.loads(raw)
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    from blockout.rig.pose_io import require_current_hand_model
    require_current_hand_model(anim)
    sys.argv = ['blender_piano.py', '--', str(source), str(out/'scene'),
                '--frames', '0:0', '--view', 'handcam', '--hand', 'R',
                '--angle', 'front3q', '--dist', '.28', '--res', '960x704', '--hide', 'body']
    render = runpy.run_path(str(root/'blockout/blender_piano.py'))
    mesh, arm, rest = (render[k] for k in ('MPFB_MESH', 'MPFB_ARM', 'MPFB_REST'))
    arm_mods = [m for m in mesh.modifiers if m.type == 'ARMATURE']
    if len(arm_mods) != 1:
        raise ValueError('One armature modifier required')
    modifier = arm_mods[0]
    original = bool(modifier.use_deform_preserve_volume)
    smooth = mesh.modifiers['smooth']
    smooth.show_viewport = True
    smooth.levels = 2
    rows = []
    for index in ids:
        frame = anim['frames'][index]
        for pitch, key in render['keys'].items():
            key.rotation_euler = (float(frame['keys'].get(pitch, 0.))*.010/key['length'], 0., 0.)
        for side, hand in frame['hands'].items():
            render['pose_rig'](arm, rest, side, hand)
        variants = {}
        reference_faces = None
        for mode, preserve in (('lbs', False), ('volume', True)):
            modifier.use_deform_preserve_volume = preserve
            bpy.context.view_layer.update()
            evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
            surface = evaluated.to_mesh()
            vertices = np.array([v.co for v in surface.vertices])
            surface.calc_loop_triangles()
            triangles = np.array([t.vertices for t in surface.loop_triangles], np.int32)
            faces = np.array([p.vertices[:] for p in surface.polygons], np.int32)
            evaluated.to_mesh_clear()
            # Blender may select a different diagonal for a deformed quad.
            # Compare the actual quad topology, audit each variant's actual triangles.
            if reference_faces is not None and not np.array_equal(reference_faces, faces):
                raise ValueError('Evaluated face topology changed between skinning methods')
            reference_faces = faces
            target = out/f'{mode}_{index:03d}.npz'
            np.savez_compressed(target, vertices=vertices, triangles=triangles, faces=faces)
            variants[mode] = dict(path=str(target), sha256=hashlib.sha256(target.read_bytes()).hexdigest())
        rows.append(dict(frame=index, score_time=anim['start']+frame['t'], variants=variants))
        print('SKINNING_PAIR_EXPORTED', index, flush=True)
    modifier.use_deform_preserve_volume = original
    if source.read_bytes() != raw:
        raise ValueError('Source changed during export')
    report = dict(status='reported', source=str(source), source_sha256=hashlib.sha256(raw).hexdigest(),
        original_preserve_volume=original, subdivision_levels=2,
        limit_surface=bool(smooth.use_limit_surface), boundary_smooth=smooth.boundary_smooth,
        blender_version=bpy.app.version_string, records=rows, promoted=False,
        note='Bone transforms, weights, source contacts and musical clock are identical; CPU LBS is NOT a volume-skinning evaluator.')
    (out/'EXPORT.json').write_text(json.dumps(report, indent=2)+'\n')
    print('SKINNING_ABLATION_EXPORTED', flush=True)


if __name__ == '__main__':
    main()
