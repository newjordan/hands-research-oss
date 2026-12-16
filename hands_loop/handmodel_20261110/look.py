import bpy, math, sys
import numpy as np
from mathutils import Vector
out = sys.argv[sys.argv.index("--") + 1]
arm = bpy.data.objects["Armature"]; me = bpy.data.objects["hand_mesh"]
V = np.array([me.matrix_world @ v.co for v in me.data.vertices])
gi = {g.name: g.index for g in me.vertex_groups}
dom = np.array([max(v.groups, key=lambda g: g.weight).group if v.groups else -1 for v in me.data.vertices])
B = {b.name: (np.array(arm.matrix_world @ b.head_local), np.array(arm.matrix_world @ b.tail_local)) for b in arm.data.bones}
print("mesh bbox", np.round(np.ptp(V, 0), 3))
for f in "12345":
    tot = 0; row = []
    for j in "123":
        n = f"finger{f}joint{j}"; h, t = B[n]; ax = (t - h) / np.linalg.norm(t - h)
        m = dom == gi[n]; pr = (V[m] - h) @ ax
        L = np.linalg.norm(t - h) if j != "3" else pr.max()      # last segment: to the skin's tip
        w = 2 * np.percentile(np.linalg.norm((V[m] - h) - np.outer(pr, ax), axis=1), 90)
        tot += L; row.append("%.3f (w %.2f)" % (L, w))
    print("finger", f, "joint1 head", np.round(B[f"finger{f}joint1"][0], 2), "segments", row, "total %.3f" % tot)
print("wrist: carpals head", np.round(B["carpals"][0], 2), "metacarpals head", np.round(B["metacarpals"][0], 2))
m = np.isin(dom, [gi[k] for k in ("carpals", "metacarpals", "Bone", "Bone.001", "Bone.002", "Bone.003") if k in gi]); print("palm verts bbox", np.round(V[m].min(0), 2), np.round(V[m].max(0), 2))
scn = bpy.context.scene; scn.render.engine = "BLENDER_WORKBENCH"; scn.render.resolution_x, scn.render.resolution_y = 960, 540
c = V.mean(0)
for k, d in enumerate(((0, 0, 1), (0, -1, 0.3), (-1, 0, 0.3))):
    cam = bpy.data.objects["Camera"]; cam.location = Vector(c) + Vector(d).normalized() * 9
    cam.rotation_euler = (Vector(c) - cam.location).to_track_quat("-Z", "Y").to_euler(); scn.camera = cam
    scn.render.filepath = f"{out}_{k}.png"; bpy.ops.render.render(write_still=True)
