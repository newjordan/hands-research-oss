import bpy
arm = bpy.data.objects["Armature"]; me = bpy.data.objects["hand_mesh"]
b = arm.data.bones["metacarpals"]
print("DBG before", [round(v,3) for v in arm.matrix_world.translation], [round(v,3) for v in b.head_local], [round(v,3) for v in arm.matrix_world @ b.head_local])
bpy.context.view_layer.update()
print("DBG after ", [round(v,3) for v in arm.matrix_world.translation], [round(v,3) for v in arm.matrix_world @ b.head_local], "pose head", [round(v,3) for v in arm.pose.bones["metacarpals"].head], "loc", tuple(arm.location), "rot", tuple(arm.rotation_euler), "scale", tuple(arm.scale), "mesh parent", me.parent.name, me.parent_type, [round(v,3) for v in me.matrix_world.translation])
import numpy as np
print("DBG lib", bpy.data.filepath, "pose bone rot", tuple(arm.pose.bones["metacarpals"].rotation_quaternion), arm.pose.bones["metacarpals"].rotation_mode, tuple(arm.pose.bones["carpals"].rotation_euler), "action", arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else None)
