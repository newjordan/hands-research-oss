"""Blender rest-asset edit: shorten digits, preserve palm and transverse widths.

Run from rig_realism: blender -b --factory-startup -P
blockout/hand_model/shorten_fingers.py -- SOURCE.blend OUTPUT.blend
The source is immutable; this never modifies solved animation or key geometry.
"""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

MODEL_ID = 'short-fingers-v1'
FACTORS = {1: .88, 2: .82, 3: .82, 4: .82, 5: .82}

def main():
    source, output = map(lambda p: Path(p).resolve(), sys.argv[sys.argv.index('--')+1:])
    if source == output or output.exists():
        raise ValueError('Use immutable source and new output path')
    bpy.ops.wm.open_mainfile(filepath=str(source))
    arm, mesh = bpy.data.objects['Human.rig'], bpy.data.objects['hands']
    old = {b.name: (b.head_local.copy(), b.tail_local.copy(), b.matrix_local.to_3x3().copy()) for b in arm.data.bones}
    changes = {}
    for side in 'LR':
        for digit, factor in FACTORS.items():
            # Thumb metacarpal is part of the palm; shorten only MCP/IP bones.
            first = 2 if digit == 1 else 1
            previous = None
            for segment in range(first, 4):
                name = f'finger{digit}-{segment}.{side}'
                head, tail, rotation = old[name]
                new_head = head.copy() if previous is None else previous + (head - old[f'finger{digit}-{segment-1}.{side}'][1])
                new_tail = new_head + factor * (tail-head)
                changes[name] = (new_head, new_tail, factor)
                previous = new_tail
    # Linear-blend rest-shape deformation, with unchanged weights. Shorten
    # local longitudinal coordinates only; width and thickness are not scaled.
    names = {g.index: g.name for g in mesh.vertex_groups}
    to_arm = arm.matrix_world.inverted() @ mesh.matrix_world
    to_mesh = to_arm.inverted()
    for vertex in mesh.data.vertices:
        p = to_arm @ vertex.co
        delta = Vector((0., 0., 0.))
        total = sum(g.weight for g in vertex.groups)
        if total <= 0:
            raise ValueError('Unweighted vertex')
        for group in vertex.groups:
            name = names[group.group]
            if name not in changes:
                continue
            head, tail, rotation = old[name]
            new_head, _, factor = changes[name]
            axis = (tail-head).normalized()
            mapped = p + (new_head-head) + (factor-1) * (p-head).dot(axis) * axis
            delta += group.weight / total * (mapped-p)
        vertex.co = to_mesh @ (p+delta)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name, (head, tail, _) in changes.items():
        bone = arm.data.edit_bones[name]
        bone.use_connect = False
        bone.head, bone.tail = head, tail
    bpy.ops.object.mode_set(mode='OBJECT')
    arm['hand_model_id'] = mesh['hand_model_id'] = MODEL_ID
    # Reject accidental palm edits or bone-length inconsistencies before save.
    for name, (head, tail, _) in old.items():
        bone = arm.data.bones[name]
        if name not in changes:
            assert (bone.head_local-head).length < 1e-6 and (bone.tail_local-tail).length < 1e-6
        else:
            assert abs(bone.length/(tail-head).length-changes[name][2]) < 1e-5
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    report = dict(model_id=MODEL_ID, source=str(source), output=str(output),
                  factors=FACTORS, thumb_metacarpal_unchanged=True,
                  palm_unchanged=True, topology_and_weights_unchanged=True,
                  playing_accepted=False)
    output.with_suffix('.proportions.json').write_text(json.dumps(report, indent=2)+'\n')
    print('SHORTER_FINGER_ASSET_WRITTEN', flush=True)

if __name__ == '__main__':
    main()
