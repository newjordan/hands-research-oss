"""Matched original/shortened Blender skins beside independent human bones.
Diagnostic rest-anatomy scene only; no production asset edits or playing claims.
Run after blender_human_hand_comparison.py has generated PROPORTIONS_CHECK.json.
"""
import hashlib
import json
from pathlib import Path
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve()
report=json.loads((OUT/'PROPORTIONS_CHECK.json').read_text())
measurements=report['measurements']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_x=1800;scene.render.resolution_y=850;scene.render.resolution_percentage=100
shade=scene.display.shading
shade.light='STUDIO';shade.color_type='MATERIAL';shade.show_shadows=False
shade.show_cavity=True;shade.cavity_type='BOTH';shade.show_specular_highlight=True
shade.background_type='WORLD'
scene.world=bpy.data.worlds.new('Comparison background')
scene.world.color=(.025,.035,.048)


def material(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1.);return m


skin_mat=material('Both skins - identical shading',(.7,.74,.78))
bone_mat=material('Human reference bones',(.45,.75,.95))
anchor_mat=material('Measured bone overlays and wrist anchors',(.97,.66,.25))
text_mat=material('Labels',(.86,.9,.95))
base_mat=material('Grid',(.13,.18,.24))


def text(body,pos,size=.006):
    curve=bpy.data.curves.new('Label','FONT');curve.body=body;curve.size=size
    ob=bpy.data.objects.new('Label',curve);scene.collection.objects.link(ob)
    ob.location=pos;ob.data.materials.append(text_mat);return ob


def link_bone(a,b,radius,mat):
    a,b=Vector(a),Vector(b);delta=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=radius,depth=delta.length,
                                      location=(a+b)*.5)
    ob=bpy.context.object;ob.rotation_euler=delta.to_track_quat('Z','Y').to_euler()
    ob.data.materials.append(mat);return ob


columns=[('original',-.21),('shortened',0.),('rigify',.21)]
labels={'original':'ORIGINAL', 'shortened':'SHORTENED (CURRENT)', 'rigify':'BLENDER HUMAN RIG'}
assets=[]
for label,x in columns:
    text(labels[label],(x-.083,.223,.06),.007)
    text('Palm 95.44 mm',(x-.052,-.049,.015),.0055)
    # Parallel bone diagrams positioned on the same local hand frame as the skin.
    for digit,points in enumerate(measurements[label]['R']['canonical_points']):
        coords=[Vector((x+p[0],p[1],p[2])) for p in points]
        if label=='rigify':
            for a,b in zip(coords,coords[1:]):link_bone(a,b,.002,bone_mat)
            for p in coords:
                bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=.003,location=p)
                bpy.context.object.data.materials.append(bone_mat)
            if digit>0:link_bone((x,0,0),coords[0],.0013,bone_mat)
        else:
            # Same anatomical anchor as Rigify, visible over the skin. The cuff
            # ends are not anatomical wrist joints and must not imply alignment.
            overlay=[Vector((p.x,p.y,.055)) for p in coords]
            for a,b in zip(overlay,overlay[1:]):link_bone(a,b,.0007,anchor_mat)
            if digit>0:link_bone((x,0,.055),overlay[0],.00045,anchor_mat)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=.002,
                                       location=(x,0,.06))
    bpy.context.object.data.materials.append(anchor_mat)
    text('Wrist joint',(x-.075,-.013,.06),.004)
    if label=='rigify':
        text('Skeleton only - no skin',(x-.08,-.065,.015),.005)
        continue
    path=Path(json.loads((OUT/'INVENTORY.json').read_text())['source_assets'][label]['path'])
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        dst.objects=['hands','Human.rig']
    mesh,arm=dst.objects
    for ob in (mesh,arm):scene.collection.objects.link(ob)
    arm.data.pose_position='REST'
    bpy.context.view_layer.update()
    # Partition by anatomical side memberships, not screen X or a crop.
    names=[g.name for g in mesh.vertex_groups]
    keep=[]
    for v in mesh.data.vertices:
        right=sum(g.weight for g in v.groups if names[g.group].endswith('.R'))
        left=sum(g.weight for g in v.groups if names[g.group].endswith('.L'))
        keep.append(right>left)
    B=arm.data.bones;w=arm.matrix_world@B['wrist.R'].head_local
    mcps=[arm.matrix_world@B[f'finger{d}-1.R'].head_local for d in range(2,6)]
    forward=(sum(mcps,Vector())/4-w).normalized()
    across=mcps[-1]-mcps[0];across=(across-forward*across.dot(forward)).normalized()
    up=across.cross(forward).normalized();frame=Matrix((across,forward,up))
    scale=measurements[label]['R']['normalization_scale']
    for v in mesh.data.vertices:
        canonical=frame@((mesh.matrix_world@v.co)-w)*scale
        v.co=canonical+Vector((x,0,0))
    # Freeze REST only and remove unrelated left geometry and rig modifiers.
    bm=bmesh.new();bm.from_mesh(mesh.data)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not keep[v.index]],context='VERTS')
    bm.to_mesh(mesh.data);bm.free()
    mesh.matrix_world=Matrix.Identity(4)
    for mod in list(mesh.modifiers):mesh.modifiers.remove(mod)
    mesh.parent=None;mesh.data.materials.clear();mesh.data.materials.append(skin_mat)
    for face in mesh.data.polygons:face.use_smooth=True
    sub=mesh.modifiers.new('Identical level2 smoothing','SUBSURF');sub.levels=2;sub.render_levels=2
    arm.hide_render=True;arm.hide_set(True)
    assets.append(dict(label=label,path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                       displayed_pose='REST',normalization_scale=scale,right_hand_only=True))

# Fixed 10mm grid as a neutral spatial reference, not a piano-contact claim.
for k in range(-33,34):
    z=-.025
    if k%5==0:
        link_bone((k*.01,-.075,z),(k*.01,.2,z),.00015,base_mat)
for k in range(-5,21,5):link_bone((-.32,k*.01,-.025),(.32,k*.01,-.025),.00015,base_mat)
link_bone((-.32,0,.06),(.32,0,.06),.00015,base_mat)
text('Orange bones/dots: measured source skeleton and common wrist anchors. Blue: human reference.',
     (-.32,-.082,.06),.0042)
text('REST ONLY - same palm/camera/skin shading. No playing or collision approval.',
     (-.32,-.095,.06),.0042)
text('Rigify = template, not population anatomy. Thumb includes CMC/metacarpal; reference has no skin.',
     (-.32,-.106,.06),.0042)
bpy.ops.object.camera_add(location=(0,.065,.8));cam=bpy.context.object
cam.rotation_euler=(0,0,0);cam.data.type='ORTHO';cam.data.ortho_scale=.76
scene.camera=cam
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(OUT/'BLENDER_THREE_WAY_REST.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'matched_three_way_rest.blend'))
bpy.ops.render.render(write_still=True)
receipt=dict(blender_version=bpy.app.version_string,production_assets_changed=False,
    scope='Palm-normalized REST skin and human skeleton only',assets=assets,
    identical_camera_and_skin_material=True,orthographic_size_m=.76,
    common_anatomical_wrist_anchors_visible=True,
    source_assets_unchanged=all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'] for r in assets))
(OUT/'SCENE_RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
if not receipt['source_assets_unchanged']:raise RuntimeError('Source asset changed')
print('MATCHED_BLENDER_THREE_WAY_REST_READY',flush=True)
