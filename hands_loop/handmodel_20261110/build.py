"""build.py -- OUT.blend [VERTS]: the human hand asset in the rig's layout (as mpfb_hands.blend: mesh "hands", armature
"Human.rig", bones lowerarm01/02, wrist, metacarpal1-4, finger1..5-1..3 with .R / .L). Mesh: LibHand's hand (CC BY 3.0,
Marin Saric), flattened (flatten.py), scaled to a 193 mm hand, decimated; bones: joints.json (joints.py). Both hands sit
where the stock hands' rest wrists and hand frames are (blockout/hand_model/skeleton.json), the left a mirror."""
import bpy, bmesh, json, sys
import numpy as np
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index("--") + 1:]; out = argv[0]; NV = int(argv[1]) if len(argv) > 1 else 4000
D = np.load("hand_local.npz"); X, T = D["X"] / 1000.0, D["T"]
JN = json.load(open("joints.json")); Jt = {k: np.array(v) / 1000.0 for k, v in JN["joints"].items()}; AX = JN["axes"]
S0 = json.load(open("/home/frosty40/h3b_pianoman/blockout/hand_model/skeleton.json"))["hands"]["R"]
h = lambda n: np.array(S0[n]["head"])
mc0 = np.array([h(f"finger{f}-1") for f in range(2, 6)]); w0 = h("wrist")
# our frame, the same construction on our joints: origin wrist, fwd to the knuckles' centre, across index -> pinky
mc = np.array([Jt[k][0] for k in ("index", "middle", "ring", "pinky")])
def frame(w, m):
    fw = m.mean(0) - w; fw /= np.linalg.norm(fw); ac = m[3] - m[0]; ac -= fw * (ac @ fw); ac /= np.linalg.norm(ac)
    return np.array([ac, fw, np.cross(ac, fw)])
Mn = frame(np.zeros(3), mc); M0 = frame(w0, mc0)
toW = lambda p: w0 + (np.asarray(p) @ Mn.T) @ M0            # our local (m) -> world at the stock right hand's rest
dirW = lambda v: (np.asarray(v) @ Mn.T) @ M0
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
me = bpy.data.meshes.new("hands"); me.from_pydata([tuple(p) for p in toW(X)], [], [tuple(int(i) for i in t) for t in T]); me.update()
ob = bpy.data.objects.new("hands", me); bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.objects.active = ob; ob.select_set(True)
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
dec = ob.modifiers.new("dec", "DECIMATE"); dec.ratio = NV / len(me.vertices); bpy.ops.object.modifier_apply(modifier="dec")
print("mesh verts", len(me.vertices), "faces", len(me.polygons))
# bones (right hand): name -> head, tail, z axis (world)
up = dirW([0, 0, 1]); ac = dirW([1, 0, 0]); fw = dirW([0, 1, 0])
bones = {}
el0 = h("lowerarm01") - w0; eld = el0 / np.linalg.norm(el0); FORE = 0.265
bones["lowerarm01"] = (w0 + eld * FORE, w0 + eld * FORE / 2, None, -ac)
bones["lowerarm02"] = (w0 + eld * FORE / 2, w0.copy(), "lowerarm01", -ac)
wt = toW(np.array([-0.006, 0.030, 0.0]))
bones["wrist"] = (w0.copy(), wt, "lowerarm02", -ac)
fing = {"index": 2, "middle": 3, "ring": 4, "pinky": 5}
for nm, f in fing.items():
    j = [toW(p) for p in Jt[nm]]; mh = wt if f <= 3 else toW(np.array([0.010, 0.028, 0.0]))
    bones[f"metacarpal{f - 1}"] = (mh, j[0], "wrist", -up)
    for k in range(3):
        bones[f"finger{f}-{k + 1}"] = (j[k], j[k + 1], f"metacarpal{f - 1}" if k == 0 else f"finger{f}-{k}", -up)
j = [toW(p) for p in Jt["thumb"]]; zt = dirW(AX["thumb"]["z_pad"])
for k in range(3):
    bones[f"finger1-{k + 1}"] = (j[k], j[k + 1], "wrist" if k == 0 else f"finger1-{k}", zt)
ad = bpy.data.armatures.new("Human.rig"); arm = bpy.data.objects.new("Human.rig", ad); bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
SX = np.diag([-1.0, 1.0, 1.0])
for side, S in (("R", np.eye(3)), ("L", SX)):
    for n, (hd, tl, par, z) in bones.items():
        eb = ad.edit_bones.new(f"{n}.{side}"); eb.head = Vector(S @ hd); eb.tail = Vector(S @ tl)
        y = (S @ (tl - hd)); y /= np.linalg.norm(y); zz = S @ z; zz = zz - y * (zz @ y)
        eb.align_roll(Vector(zz / np.linalg.norm(zz)))
        if par: eb.parent = ad.edit_bones[f"{par}.{side}"]
bpy.ops.object.mode_set(mode="OBJECT")
# skin weights: automatic (heat) from the right-hand bones, then the left hand as a mirror copy
for b in ad.bones: b.use_deform = b.name.endswith(".R")
for o in bpy.data.objects: o.select_set(False)
ob.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
nw = sum(1 for v in me.vertices if not v.groups); print("verts without weights", nw)
for b in ad.bones: b.use_deform = True
ob.select_set(True); arm.select_set(False); bpy.context.view_layer.objects.active = ob
bpy.ops.object.duplicate(); obL = bpy.context.active_object
for v in obL.data.vertices: v.co.x = -v.co.x
bm = bmesh.new(); bm.from_mesh(obL.data); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(obL.data); bm.free()
for g in obL.vertex_groups: g.name = g.name[:-2] + ".L"
for o in bpy.data.objects: o.select_set(False)
obL.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.join()
ob.name = "hands"; ob.data.name = "hands"
for p in ob.data.polygons: p.use_smooth = True
print("final verts", len(ob.data.vertices), "groups", len(ob.vertex_groups), "mods", [m.type for m in ob.modifiers])
bpy.ops.wm.save_as_mainfile(filepath=out)
print("saved", out)
