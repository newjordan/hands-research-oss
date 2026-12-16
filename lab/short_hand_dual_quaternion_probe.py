"""Actual Blender preserve-volume experiment; never changes the production asset.

Run inside Blender. Export LBS and preserve-volume vertices with identical
armature pose, topology, rest shape, weights, key scene and subdivision settings.
The CPU audit maps topology using the LBS control, not proximity to the changed
candidate. This is an experimental deformation choice, not accepted playback.
"""
import json
from pathlib import Path
import runpy
import sys
import bpy
import numpy as np


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    source, output = map(lambda p: Path(p).resolve(), args[:2])
    frame_index = int(args[2]) if len(args) > 2 else 0
    if output.exists():
        raise ValueError('Fresh exclusive output required')
    animation = json.loads(source.read_text())
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    from blockout.rig.pose_io import require_current_hand_model
    from blockout.skin import Skin
    require_current_hand_model(animation)
    if animation['hand_scale'] != .7284:
        raise ValueError('Original .7284 scale required')
    if not 0 <= frame_index < len(animation['frames']):
        raise ValueError('Frame index unavailable')
    output.mkdir(parents=True, exist_ok=False)
    sys.argv = ['blender_piano.py', '--', str(source), str(output/'scene'),
                '--frames', str(frame_index), '--meshqa', str(output/'mesh.json')]
    renderer = runpy.run_path(str(root/'blockout/blender_piano.py'))
    mesh, arm, rest = renderer['MPFB_MESH'], renderer['MPFB_ARM'], renderer['MPFB_REST']
    armatures = [m for m in mesh.modifiers if m.type == 'ARMATURE']
    if len(armatures) != 1:
        raise ValueError('Exactly one armature modifier required')
    modifier = armatures[0]
    smooth = mesh.modifiers['smooth']
    smooth.show_viewport = True
    smooth.levels = 2
    frame = animation['frames'][frame_index]
    for pitch, key in renderer['keys'].items():
        key.rotation_euler = (float(frame['keys'].get(pitch, 0.))*.010/key['length'], 0., 0.)
    for side, hand in frame['hands'].items():
        renderer['pose_rig'](arm, rest, side, hand)
    values, faces = {}, {}
    for label, preserve in [('lbs', False), ('preserve_volume', True)]:
        modifier.use_deform_preserve_volume = preserve
        bpy.context.view_layer.update()
        evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        deformed = evaluated.to_mesh()
        try:
            values[label] = np.array([v.co[:] for v in deformed.vertices])
            faces[label] = np.array([p.vertices[:] for p in deformed.polygons], dtype=np.int32)
        finally:
            evaluated.to_mesh_clear()
    modifier.use_deform_preserve_volume = False
    if not np.array_equal(faces['lbs'], faces['preserve_volume']):
        raise ValueError('Deformation candidate changed topology')
    np.savez_compressed(output/'SURFACES.npz', **values, faces=faces['lbs'],
        **{side:Skin(side, scale=.7284).from_frame(frame['hands'][side]) for side in ('L','R')})
    report = dict(schema='short-hand-actual-preserve-volume/v1',status='reported',
        source=str(source),frame=frame_index,hand_model_id=animation['hand_model_id'],
        hand_scale=.7284,rest_shape_and_weights_unchanged=True,anatomical_pose_unchanged=True,
        subdivision_levels=2,limit_surface=bool(smooth.use_limit_surface),
        boundary_smooth=smooth.boundary_smooth,topology_unchanged=True,
        vertices=len(values['lbs']),candidate='actual Blender armature preserve_volume',
        cpu_candidate_parity_verified=False,performance_accepted=False,rig_promoted=False)
    (output/'EXPORT.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PRESERVE_VOLUME_SURFACES_EXPORTED; INDEPENDENT_AUDIT_PENDING',flush=True)


if __name__ == '__main__':
    main()
