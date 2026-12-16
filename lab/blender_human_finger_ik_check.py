"""Generate and measure actual Blender Rigify finger IK in an isolated scene.
No production hand assets are written. Template IK is not collision-safe playing.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[sys.argv.index('--')+1]).resolve()
OUT.mkdir(parents=True,exist_ok=True)
pins={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in
      (ROOT/'blockout/hand_model').iterdir() if p.suffix in ('.blend','.json','.npz')}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module='rigify')
bpy.ops.object.armature_human_metarig_add()
meta=bpy.context.object
for bone in meta.pose.bones:
    if bone.rigify_type=='limbs.super_finger':
        bone.rigify_parameters.make_extra_ik_control=True
        bone.rigify_parameters.primary_rotation_axis='automatic'
bpy.ops.pose.rigify_generate()
rig=bpy.context.object
ik_constraints=[dict(bone=p.name,name=c.name,target=c.subtarget,use_stretch=c.use_stretch,
                     chain_count=c.chain_count)
                for p in rig.pose.bones for c in p.constraints if c.type=='IK' and c.name=='FingerIK']
if len(ik_constraints)!=10:
    raise RuntimeError(f'Expected ten generated finger IK constraints, got {len(ik_constraints)}')
report=dict(blender_version=bpy.app.version_string,reference='Bundled Rigify human metarig',
    generated_rig=rig.name,generated_finger_ik=ik_constraints,records=[],
    scope='Reachable isolated finger IK round-trip, no keyboard/skin/collision/body/temporal-naturalness claim',
    production_assets_changed=False)
evaluation_frame=0


def refresh():
    global evaluation_frame
    evaluation_frame+=1
    rig.update_tag(refresh={'OBJECT'})
    bpy.context.scene.frame_set(evaluation_frame)
    bpy.context.view_layer.update()


def reset():
    for bone in rig.pose.bones:
        bone.matrix_basis=Matrix.Identity(4)
        if 'FK_IK' in bone:
            bone['FK_IK']=0.
    refresh()


for side in ('L','R'):
    for name in ('thumb','f_index','f_middle','f_ring','f_pinky'):
        chain=[f'ORG-{name}.{i:02d}.{side}' for i in range(1,4)]
        ctrl=rig.pose.bones[f'{name}.01_ik.{side}']
        axis=rig.pose.bones[chain[0]].bone.matrix_local.to_3x3().col[0]
        lengths=[rig.data.bones[n].length for n in chain]
        palm=(meta.data.bones[f'f_middle.01.{side}'].head_local-
              meta.data.bones[f'hand.{side}'].head_local).length
        mm_scale=.09543937099562672/palm*1000.
        rest_wrist=rig.pose.bones[f'ORG-hand.{side}'].matrix.copy()
        targets=[]
        # FK produces proven reachable goals; IK must reproduce those tips with
        # the original segment lengths. No impossible target or scaled bone.
        for j in range(9):
            reset()
            ctrl['FK_IK']=0.
            u=math.sin(j/8*math.pi/2)
            for n,a in zip(chain,(15.,35.,22.) if name!='thumb' else (5.,20.,15.)):
                fk=rig.pose.bones[n.replace('ORG-','')]
                fk.rotation_mode='XYZ'
                fk.rotation_euler.x=math.radians(a)*u
            refresh()
            evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            targets.append(evaluated.pose.bones[chain[-1]].tail.copy())
        actual=[]
        for j,target in enumerate(targets):
            reset()
            ctrl['FK_IK']=1.
            refresh()
            m=ctrl.matrix.copy();m.translation=target;ctrl.matrix=m
            refresh()
            evaluated=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            bones=[evaluated.pose.bones[n] for n in chain]
            tip=bones[-1].tail.copy();actual.append(list(tip))
            measured=[(b.tail-b.head).length for b in bones]
            wrist=evaluated.pose.bones[f'ORG-hand.{side}'].matrix
            report['records'].append(dict(side=side,digit=name,sample=j,
                target=list(target),achieved=list(tip),error_equal_palm_mm=(tip-target).length*mm_scale,
                maximum_length_change_mm=max(abs(a-b) for a,b in zip(measured,lengths))*mm_scale,
                maximum_relative_length_change=max(abs(a/b-1) for a,b in zip(measured,lengths)),
                wrist_matrix_max_change=max(abs(wrist[a][b]-rest_wrist[a][b]) for a in range(4) for b in range(4)),
                constraint_influence=next(c.influence for c in evaluated.pose.bones[chain[-1]].constraints if c.name=='FingerIK'),
                evaluated_ik_target_error_mm=(evaluated.pose.bones[ctrl.name].head-target).length*mm_scale))
        # Independent poses, not a movie: no smoothness certificate from these samples.
        rig.animation_data.action=None  # preserve all generated IK drivers
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
for b in rig.pose.bones:
    if 'FK_IK' in b:b['FK_IK']=0.
report['max_target_error_equal_palm_mm']=max(r['error_equal_palm_mm'] for r in report['records'])
report['max_length_change_equal_palm_mm']=max(r['maximum_length_change_mm'] for r in report['records'])
report['max_wrist_matrix_change']=max(r['wrist_matrix_max_change'] for r in report['records'])
report['reachable_finger_ik_passed']=(report['max_target_error_equal_palm_mm']<=.1
    and report['max_length_change_equal_palm_mm']<=.01 and report['max_wrist_matrix_change']<=1e-5
    and all(r['constraint_influence']>.999 for r in report['records']))
report['source_asset_sha256_unchanged']=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in pins.items())
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'generated_human_finger_ik.blend'))
(OUT/'BLENDER_IK_CHECK.json').write_text(json.dumps(report,indent=2)+'\n')
print('BLENDER_FINGER_IK_MEASURED',json.dumps({k:v for k,v in report.items()
    if k not in ('records','generated_finger_ik')}),flush=True)
if not report['source_asset_sha256_unchanged']:raise RuntimeError('Production asset changed')
if not report['reachable_finger_ik_passed']:raise RuntimeError('Human reference finger IK failed declared check')
