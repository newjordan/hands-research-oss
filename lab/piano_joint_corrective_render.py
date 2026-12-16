"""Blender matched preview of lab skin corrective, with actual evaluated export.

Loads saved world-space BASE meshes only; Blender evaluates original subdivision.
No production assets are changed. Both variants use identical pose/camera/key action.
"""
import hashlib,json,runpy,sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]

def main():
    args=sys.argv[sys.argv.index('--')+1:]
    source=Path(args[0]).resolve();checks=Path(args[1]).resolve();out=Path(args[2]).resolve()
    iterations=int(args[3]);variant=args[4];ids=list(map(int,args[5].split(',')))
    angle=args[6] if len(args)>6 else 'front3q'
    if angle not in ('front3q','side','top','front'):raise ValueError('Unknown diagnostic angle')
    focus=int(args[7]) if len(args)>7 and args[7]!='none' else None
    if focus not in (None,3,4):raise ValueError('Diagnostic focus must be middle3 or ring4')
    camera_path=Path(args[8]).resolve() if len(args)>8 else None
    camera=json.loads(camera_path.read_bytes()) if camera_path is not None else None
    if camera is not None:
        if focus is not None:raise ValueError('Fixed camera cannot be combined with isolated focus')
        for field in ('eye','look','up'):
            value=np.asarray(camera[field],float)
            if value.shape!=(3,) or not np.isfinite(value).all():raise ValueError('Finite camera vectors required')
        direction=np.asarray(camera['look'])-camera['eye']
        if np.linalg.norm(direction)<1e-8 or np.linalg.norm(np.cross(direction,camera['up']))<1e-8:
            raise ValueError('Nondegenerate fixed camera required')
    if variant not in ('original','corrected'):raise ValueError('Explicit variant required')
    checkfile=checks/('RENDER_CHECKS.json' if (checks/'RENDER_CHECKS.json').exists() else 'RESULT.json')
    result=json.loads(checkfile.read_bytes())
    if hashlib.sha256(source.read_bytes()).hexdigest()!=result['source_sha256']:raise ValueError('Source changed')
    out.mkdir(parents=True,exist_ok=False)
    animation=json.loads(source.read_bytes());bases={}
    for i in ids:
        row=next(r for r in result['rows'] if r['frame']==i and (r.get('iterations')==iterations or iterations==-1))
        # Exact common achieved key scene, not source key commands.
        animation['frames'][i]['keys']=row['achieved_actions']
        basefile=checks/(f'BASE_f{i}.npz' if iterations==-1 else f'BASE_f{i}_n{iterations}.npz')
        with np.load(basefile,allow_pickle=False) as data:bases[i]=data[variant]
    anim=out/'render.anim.json';anim.write_text(json.dumps(animation))
    sys.argv=['blender_piano.py','--',str(anim),str(out/'frames'),'--frames',','.join(map(str,ids)),
        '--res','1200x900','--view','handcam','--hand','R','--angle',angle,'--dist','0.13','--hide','body,case']
    original_run=bpy.ops.render.render;records=[]

    def render(*args,**kwargs):
        ns=sys._getframe(1).f_globals;mesh=ns['MPFB_MESH'];i=ns['i']
        for modifier in mesh.modifiers:
            if modifier.type=='ARMATURE':modifier.show_viewport=False;modifier.show_render=False
        inv=mesh.matrix_world.inverted();base=bases[i]
        if len(base)!=len(mesh.data.vertices):raise ValueError('Base topology differs')
        for vertex,p in zip(mesh.data.vertices,base):vertex.co=inv@Vector(p)
        mesh.data.update();sub=mesh.modifiers['smooth'];sub.levels=2;sub.render_levels=2
        if camera is not None:
            eye,look,up=(Vector(camera[k]) for k in ('eye','look','up'))
            ns['cam'].matrix_world=ns['look_matrix'](eye,look-eye,up)
        if focus is not None:
            # Explicit isolated-skin diagnostic, NOT a performance/contact view.
            hand=animation['frames'][i]['hands']['R'];chain=hand['fingers'][focus-1]
            center=Vector(chain[1]);root=np.asarray(hand['root']['rot'])
            eye=center+Vector((root@np.array([.35,-.3,-1.])).tolist()).normalized()*.055
            ns['cam'].matrix_world=ns['look_matrix'](eye,center-eye,Vector((root@np.array([0.,1.,0.])).tolist()))
            for obj in ns['COL'].objects:
                if obj.type=='MESH' and obj!=mesh:obj.hide_render=True
        bpy.context.view_layer.update();obj=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());evaluated=obj.to_mesh()
        try:
            v=np.array([obj.matrix_world@vertex.co for vertex in evaluated.vertices]);faces=np.array([tuple(f.vertices) for f in evaluated.polygons])
            evaluated.calc_loop_triangles();tri=np.array([tuple(t.vertices) for t in evaluated.loop_triangles])
        finally:obj.to_mesh_clear()
        np.savez_compressed(out/f'ACTUAL_f{i}.npz',vertices=v,faces=faces,triangles=tri)
        records.append(dict(frame=i,vertices=len(v),parity_pending=True))
        return original_run(*args,**kwargs)
    # read_factory_settings resets bpy.ops attributes, so a monkey-patch before
    # scene construction silently loses the hook. Instrument the single render
    # invocation in a lab-only in-memory copy instead; production is untouched.
    path=ROOT/'blockout/blender_piano.py';text=path.read_text()
    old='    bpy.ops.render.render(write_still=True)'
    if text.count(old)!=1:raise ValueError('Production render call changed')
    namespace={'__file__':str(path),'__name__':'__main__','_collar_render':render}
    exec(compile(text.replace(old,'    _collar_render(write_still=True)'),str(path),'exec'),namespace)
    if sorted(r['frame'] for r in records)!=sorted(ids):raise ValueError('Actual export missing requested frames')
    report=dict(status='reported',variant=variant,iterations=iterations,source_sha256=result['source_sha256'],records=records,
        camera_reference_sha256=hashlib.sha256(camera_path.read_bytes()).hexdigest() if camera_path is not None else None,
        renderer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        note='Actual Blender subdivision of baked CPU base skin; skeleton and camera are identical. Not a force or continuous-motion certificate.')
    (out/'ACTUAL.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':
    sys.path.insert(0,str(ROOT));main()
