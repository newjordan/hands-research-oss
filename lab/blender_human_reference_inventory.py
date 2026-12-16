"""Read-only asset inventory plus independent Blender human metarig discovery."""
import hashlib
import json
from pathlib import Path
import sys
import addon_utils
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
report = dict(blender_version=bpy.app.version_string, source_assets={}, reference={},
              production_assets_changed=False)
for label, path in [('original', ROOT/'artifacts/realism/short_fingers_model_v1/original/mpfb_hands.blend'),
                    ('shortened', ROOT/'blockout/hand_model/mpfb_hands.blend')]:
    bpy.ops.wm.open_mainfile(filepath=str(path))
    arm = bpy.data.objects['Human.rig']
    bones = {b.name: dict(head=list(arm.matrix_world @ b.head_local),
                         tail=list(arm.matrix_world @ b.tail_local), length=b.length,
                         parent=b.parent.name if b.parent else None,
                         constraints=[dict(type=c.type, name=c.name, influence=c.influence)
                                      for c in arm.pose.bones[b.name].constraints])
             for b in arm.data.bones}
    report['source_assets'][label] = dict(path=str(path),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(), bones=bones,
        objects=[dict(name=o.name, type=o.type) for o in bpy.data.objects],
        embedded_model_id=arm.get('hand_model_id'))

available = [dict(name=m.__name__, path=m.__file__) for m in addon_utils.modules()
             if 'rigify' in m.__name__.lower() or 'mpfb' in m.__name__.lower()]
report['available_human_addons'] = available
try:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable('rigify', default_set=False, persistent=False)
    bpy.ops.object.armature_human_metarig_add()
    arm = bpy.context.object
    report['reference'] = dict(source='Blender bundled Rigify human metarig; independent skeleton, no human skin',
        path=str(OUT/'rigify_human_reference.blend'),
        bones={b.name: dict(head=list(arm.matrix_world @ b.head_local),
                            tail=list(arm.matrix_world @ b.tail_local), length=b.length,
                            parent=b.parent.name if b.parent else None,
                            rigify_type=arm.pose.bones[b.name].rigify_type)
               for b in arm.data.bones},
        claims='Default stylized human rig, NOT measured human anatomy or a playing-quality certificate')
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'rigify_human_reference.blend'))
except Exception as exc:
    report['reference'] = dict(available=False, error=repr(exc),
        claims='No substitute invented; asset-only comparison remains available')
(OUT/'INVENTORY.json').write_text(json.dumps(report, indent=2)+'\n')
print('BLENDER_HUMAN_REFERENCE_INVENTORY', json.dumps(dict(
    blender_version=report['blender_version'], reference_available='bones' in report['reference'],
    reference_error=report['reference'].get('error'), addons=available)), flush=True)
