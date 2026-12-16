import bpy, sys
from mathutils import Vector
for o in bpy.data.objects:
    print("OBJ", o.name, o.type, "scale", tuple(round(v, 3) for v in o.scale), "dims", tuple(round(v, 3) for v in o.dimensions),
          "parent", o.parent.name if o.parent else None, "mods", [m.type for m in o.modifiers] if hasattr(o, "modifiers") else "")
    if o.type == "MESH":
        print("  verts", len(o.data.vertices), "polys", len(o.data.polygons), "groups", [g.name for g in o.vertex_groups][:30], "shapekeys", bool(o.data.shape_keys))
    if o.type == "ARMATURE":
        for b in o.data.bones:
            h = o.matrix_world @ b.head_local; t = o.matrix_world @ b.tail_local
            print("  BONE %-18s parent %-18s len %.4f head %s tail %s" % (b.name, b.parent.name if b.parent else "-", (t - h).length, tuple(round(v, 4) for v in h), tuple(round(v, 4) for v in t)))
