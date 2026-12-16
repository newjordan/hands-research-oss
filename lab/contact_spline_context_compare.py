"""Native-context contact refit's matched material and component audit.

Rechecks whole skin AND every material digit, not only aggregate energy. This
report never accepts full playback, joints to source, or continuous collision.
"""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.contact_spline_trial import SOURCE,FOLDER_OUT,seeds,bass_path,energies
from lab.contact_spline_context_trial import make_context,frame_at
from lab.contact_spline_context_refit import OUT
from lab.contact_spline_compare import rms_difference
from lab.native_joint_path_trial import publish,sha
from blockout.rig.contact_spline import ContactJointSpline
from blockout.rig.coordinated_free_path import joint_vector
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
import numpy as np


def main():
    source=json.loads(SOURCE.read_text());context=make_context(source);restored=seeds(source)
    pathfile=OUT/'PATH.json';path=ContactJointSpline.from_descriptor(json.loads(pathfile.read_text()))
    skin=Skin('L',scale=.7284);op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    weight=np.asarray(op@skin.weights)
    groups={'all':np.arange(len(weight))}
    for digit in range(1,6):
        groups[f'digit{digit}']=np.flatnonzero(np.sum(weight[:,[skin.bone_index[f'finger{digit}-{j}'] for j in (1,2,3)]],axis=1)>.5)
    groups['distal_bass']=np.flatnonzero(weight[:,skin.bone_index['finger5-3']]>.2)
    times=np.linspace(path.begin,path.end,241);records={};vertices={}
    for kind in ('accepted_linear','context_refit'):
        v=[];q=[]
        for t in times:
            frame=bass_path(source,restored,float(t)) if kind=='accepted_linear' else frame_at(source,context,path,float(t))
            v.append(op@skin.from_frame(frame['hands']['L']));q.append(joint_vector(context.rigs['L'],frame['hands']['L']))
        vertices[kind]=np.array(v);values=np.array(v)*1000.
        records[kind]=dict(joints_grid_deg=rms_difference(np.rad2deg(q),times),
            material_grid_mm={name:rms_difference(values[:,ids],times) for name,ids in groups.items()})
    audit=json.loads((OUT/'AUDIT.json').read_text())
    original=json.loads((FOLDER_OUT/'LINEAR_BASELINE_AUDIT.json').read_text())
    if [(r['site'],r['fraction'],r['t']) for r in audit['records']] != [(r['site'],r['fraction'],r['t']) for r in original['records']]:
        raise ValueError('Same physical audit grid required')
    reductions={name:{metric:records['context_refit']['material_grid_mm'][name][metric]<=
        records['accepted_linear']['material_grid_mm'][name][metric] for metric in ('speed','acceleration','jerk')}
        for name in groups}
    native_exact=all(context.at(source['frames'][i]['t'])==source['frames'][i] for i in range(60,75))
    native_times=np.array([source['frames'][i]['t'] for i in range(64,71)])
    seed=np.array([joint_vector(context.rigs['L'],restored[i]['hands']['L']) for i in range(64,71)])
    bounds=bool(np.all(path.coefficients>=context.rigs['L'].lo-1e-10) and np.all(path.coefficients<=context.rigs['L'].hi+1e-10))
    trust=float(np.max(abs(np.rad2deg(path.at(native_times)-seed))))
    local=bool(audit['geometry_and_duty_passes']==audit['sites'] and native_exact and bounds and trust<=1.+1e-8
        and all(all(v.values()) for v in reductions.values()))
    result=dict(schema='smooth-context-contact-refit-matched/v1',status='reported',
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (SOURCE,pathfile,OUT/'AUDIT.json',
            FOLDER_OUT/'LINEAR_BASELINE_AUDIT.json',Path(__file__))},
        matched_grid_motion=records,material_no_regression=reductions,
        native_context_exact=native_exact,off_grid_context_changed=True,
        maximum_native_joint_change_degrees=trust,continuous_native_anatomy_bounds=bounds,
        continuous_joint_energies=energies(path),
        geometry_and_duty_passes=audit['geometry_and_duty_passes'],sites=audit['sites'],
        maximum_skin_change_mm=float(np.max(np.linalg.norm(vertices['context_refit']-vertices['accepted_linear'],axis=2)))*1000.,
        local_all_components_clear=local,external_joins_accepted=False,performance_accepted=False,
        default_changed=False,continuous_clearance_certified=False)
    publish(OUT/'MATCHED_MOTION.json',result)
    print(json.dumps({k:result[k] for k in ('matched_grid_motion','material_no_regression','local_all_components_clear')},indent=2),flush=True)
    print('LOCAL_CONTEXT_COMPONENTS_CLEAR' if local else 'LOCAL_CONTEXT_COMPONENT_REGRESSION_OR_CONTACT_FAILURE',flush=True)


if __name__=='__main__':main()
