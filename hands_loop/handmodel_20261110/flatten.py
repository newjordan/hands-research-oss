"""flatten.py -- OUT_PREFIX: LibHand hand.blend -> the hand flattened with its own rig (fingers straight in the palm
plane, thumb straight along its first segment), saved as OUT.npz (verts, faces, old joints flattened, frame) + 3 views."""
import bpy, sys
import numpy as np
from mathutils import Vector, Matrix
out = sys.argv[sys.argv.index("--") + 1]
arm = bpy.data.objects["Armature"]; me = bpy.data.objects["hand_mesh"]
bpy.context.view_layer.update()                      # the armature's world matrix is only valid after this
B = arm.data.bones
head = lambda n: np.array(arm.matrix_world @ B[n].head_local); tail = lambda n: np.array(arm.matrix_world @ B[n].tail_local)
Winv = arm.matrix_world.to_3x3().inverted()       # world direction -> armature space (pose matrices live there)
# which finger is which: the thumb chain hangs off "metacarpals" directly; the rest ordered across from the thumb side
chains = {f: [f"finger{f}joint{j}" for j in "123"] for f in "12345"}
thumb = next(f for f, c in chains.items() if B[c[0]].parent.name == "metacarpals")
wr = head("metacarpals")
mcp = {f: head(c[0]) for f, c in chains.items() if f != thumb}
P = np.array(list(mcp.values()) + [wr]); c0 = P.mean(0); n = np.linalg.svd(P - c0)[2][2]          # palm plane normal
curl = np.mean([tail(chains[f][2]) - head(chains[f][0]) for f in mcp], 0)
if n @ curl > 0: n = -n                                   # n = dorsal (fingers curl away from it)
fwd = np.mean(list(mcp.values()), 0) - wr; fwd -= n * (fwd @ n); fwd /= np.linalg.norm(fwd)
tdir = head(chains[thumb][0]) - np.mean(list(mcp.values()), 0); tdir -= n * (tdir @ n) + fwd * (tdir @ fwd); tdir /= np.linalg.norm(tdir)
right = float(np.cross(fwd, tdir) @ n) > 0
order = sorted(mcp, key=lambda f: -(mcp[f] @ tdir))       # index (nearest the thumb) .. pinky
print("thumb chain finger%s; index..pinky = %s; %s hand" % (thumb, order, "RIGHT" if right else "LEFT"))
ORIG = {b.name: (head(b.name), tail(b.name)) for b in B}
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="POSE")
def aim(name, target):
    pb = arm.pose.bones[name]; bpy.context.view_layer.update()
    M = pb.matrix.copy(); d = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
    R = d.rotation_difference((Winv @ Vector(target)).normalized()).to_matrix().to_4x4()
    h = M.translation.copy()
    pb.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ M
    bpy.context.view_layer.update()
for f in order:
    t = mcp[f] - wr; t -= n * (t @ n); t /= np.linalg.norm(t)        # each finger along its own ray from the wrist
    t = 0.5 * t + 0.5 * fwd                                           # half the fan (a relaxed flat hand)
    for b in chains[f]:
        aim(b, t)
bpy.context.view_layer.update()
t1 = np.array(arm.matrix_world.to_3x3() @ (arm.pose.bones[chains[thumb][0]].matrix.to_3x3() @ Vector((0, 1, 0))))
for b in chains[thumb][1:]:
    aim(b, t1)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); ev = me.evaluated_get(dg); m2 = ev.to_mesh()
V = np.array([me.matrix_world @ v.co for v in m2.vertices]); m2.calc_loop_triangles()
T = np.array([t.vertices[:] for t in m2.loop_triangles])
J = {b.name: (np.array(arm.matrix_world @ b.head), np.array(arm.matrix_world @ b.tail)) for b in arm.pose.bones}
gi = {g.index: g.name for g in me.vertex_groups}
dom = np.array([gi[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in me.data.vertices])
np.savez(out + ".npz", V=V, T=T, dom=dom, n=n, fwd=fwd, tdir=tdir, right=right, thumb=thumb, order=np.array(order),
         jn=np.array(list(J)), jh=np.array([J[k][0] for k in J]), jt=np.array([J[k][1] for k in J]), oh=np.array([ORIG[k][0] for k in J]), ot=np.array([ORIG[k][1] for k in J]), wr=wr)
bpy.ops.object.mode_set(mode="OBJECT")
scn = bpy.context.scene; scn.render.engine = "BLENDER_WORKBENCH"; scn.render.resolution_x, scn.render.resolution_y = 640, 480
c = V.mean(0); cam = bpy.data.objects["Camera"]; scn.camera = cam
for k, d in enumerate((n, -n, np.cross(n, fwd) + 0.3 * n)):
    cam.location = Vector(c) + Vector(d).normalized() * 9
    cam.rotation_euler = (Vector(c) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scn.render.filepath = f"{out}_{k}.png"; bpy.ops.render.render(write_still=True)
