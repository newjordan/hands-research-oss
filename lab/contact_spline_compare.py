"""Matched native and material-motion comparison for the bass contact spline.

Does not accept a complete performance. Full skin/actuation evidence is separate
from derivative energies; a dense finite-difference jerk is a sampled diagnostic,
not a proof that source wrist channels or external splices are C2.
"""
import copy,json,os,sys
from pathlib import Path
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.contact_spline import ContactJointSpline
from blockout.rig.coordinated_free_path import joint_vector
from blockout.rig.hand import HandRig
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.contact_spline_trial import FOLDER_OUT,seeds,sites,bass_path,at,energies,skin_command
from lab.free_thumb_transfer import SOURCE
from lab.native_joint_path_trial import publish,sha


def rms_difference(values,times):
    dt=np.diff(times)
    if not np.allclose(dt,dt[0],rtol=0,atol=1e-11):raise ValueError('Uniform physical sampling required')
    return {name:float(np.sqrt(np.mean(np.diff(values,n=order,axis=0)**2))/dt[0]**order)
            for order,name in ((1,'speed'),(2,'acceleration'),(3,'jerk'))}


def same_with_roundoff(first,second):
    """Recursive identity except <=1e-12 absolute float re-evaluation roundoff.

    Accepted static seeds regenerate IK elbows. Their 1e-17 metre roundoff
    must not be misreported as added wrist/arm choreography.
    """
    if isinstance(first,dict) and isinstance(second,dict):
        return first.keys()==second.keys() and all(same_with_roundoff(first[k],second[k]) for k in first)
    if isinstance(first,(list,tuple)) and isinstance(second,(list,tuple)):
        return len(first)==len(second) and all(same_with_roundoff(a,b) for a,b in zip(first,second))
    if isinstance(first,float) or isinstance(second,float):
        return isinstance(first,(float,int)) and isinstance(second,(float,int)) and abs(first-second)<=1e-12
    return first==second


def main():
    source=json.loads(SOURCE.read_text());rig=HandRig('L');restored=seeds(source)
    skin=Skin('L',scale=.7284);operator,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    weights=np.asarray(operator@skin.weights)
    groups={'all':np.arange(operator.shape[0]),'distal_bass':np.flatnonzero(weights[:,skin.bone_index['finger5-3']]>.2)}
    begin,end=[source['frames'][i]['t'] for i in (64,70)]
    times=np.linspace(begin,end,241)
    candidates=sorted(FOLDER_OUT.glob('constrained*.PATH.json'))
    pathfile=candidates[-1] if candidates else FOLDER_OUT/'unconstrained.PATH.json'
    path=ContactJointSpline.from_descriptor(json.loads(pathfile.read_text()))
    source_invariants=[]
    original={i:source['frames'][i] for i in sites()}
    for t in times:
        fr=at(source,rig,restored,path,float(t))
        control=bass_path(source,original,float(t))
        source_invariants.append(dict(time=float(t),clock=fr['t']==control['t'],
            root=fr['hands']['L']['root']==control['hands']['L']['root'],
            elbow=same_with_roundoff(fr['hands']['L'].get('elbow'),control['hands']['L'].get('elbow')),
            elbow_error_m=float(np.max(abs(np.asarray(fr['hands']['L']['elbow'])-
                                         np.asarray(control['hands']['L']['elbow'])))),
            right_hand=fr['hands']['R']==control['hands']['R'],
            other_top_level=all(same_with_roundoff(fr.get(k),control.get(k)) for k in control if k not in ('hands','keys')),
            other_keys={k:v for k,v in fr['keys'].items() if k!='44'}==
                       {k:v for k,v in control['keys'].items() if k!='44'},
            original_owner=fr['hands']['L']['assigned_keys']==control['hands']['L']['assigned_keys']))
    invariants_clear=all(all(v for k,v in row.items() if k not in ('time','elbow_error_m')) for row in source_invariants)
    if not invariants_clear:raise ValueError('Saved source clock/root/body/right hand/ledger geometry changed')
    records={};vectors={};motions={}
    for kind in ('accepted_linear','optimized_total'):
        q=[];v=[]
        for t in times:
            frame=bass_path(source,restored,float(t)) if kind=='accepted_linear' else at(source,rig,restored,path,float(t))
            q.append(joint_vector(rig,frame['hands']['L']))
            v.append(operator@skin.from_frame(frame['hands']['L']))
        vectors[kind]=np.array(q);motions[kind]=np.array(v)
        records[kind]=dict(joints_grid_deg=rms_difference(np.rad2deg(q),times),
            material_grid_mm={name:rms_difference(np.array(v)[:,ids]*1000.,times) for name,ids in groups.items()})
    velocities=np.diff(np.array([joint_vector(rig,restored[i]['hands']['L']) for i in sites()]),axis=0)/np.diff(
        np.array([source['frames'][i]['t'] for i in sites()]))[:,None]
    native_linear_rms=float(np.sqrt(np.mean(np.rad2deg(velocities)**2)))
    native_times=np.array([source['frames'][i]['t'] for i in sites()])
    native_seed=np.array([joint_vector(rig,restored[i]['hands']['L']) for i in sites()])
    joint_speed_pass=energies(path)['speed_rms_deg_s1']<=native_linear_rms
    material_speed_pass=records['optimized_total']['material_grid_mm']['all']['speed']<=records['accepted_linear']['material_grid_mm']['all']['speed']
    anatomy_pass=bool(np.all(path.coefficients>=rig.lo-1e-10) and np.all(path.coefficients<=rig.hi+1e-10))
    joins=[]
    for site,outside,fraction in ((64,63,.5),(70,71,.5)):
        original=joint_vector(rig,source['frames'][site]['hands']['L'])
        restored_q=joint_vector(rig,restored[site]['hands']['L'])
        joins.append(dict(site=site,endpoint_source_displacement_deg=float(np.max(abs(np.rad2deg(restored_q-original)))),
                          source_join_accepted=False))
    auditfile=pathfile.with_name(pathfile.name.replace('PATH','AUDIT'))
    audit=json.loads(auditfile.read_text())
    baseline=json.loads((FOLDER_OUT/'LINEAR_BASELINE_AUDIT.json').read_text())
    if [(r['site'],r['fraction'],r['t']) for r in audit['records']] != [
            (r['site'],r['fraction'],r['t']) for r in baseline['records']]:
        raise ValueError('Candidate and reference geometry must use identical physical sites')
    hold_clear=audit['geometry_and_duty_passes']==audit['sites']
    baseline_clear=baseline['geometry_and_duty_passes']==baseline['sites']
    material_reduction={name:records['optimized_total']['material_grid_mm']['all'][name]<
        records['accepted_linear']['material_grid_mm']['all'][name] for name in ('acceleration','jerk')}
    result=dict(schema='contact-total-matched-motion/v1',status='reported',
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (SOURCE,pathfile,auditfile,
            FOLDER_OUT/'LINEAR_BASELINE_AUDIT.json',Path(__file__))},
        source_times_seconds=[begin,end],grid_hz=960.,grid_sites=len(times),
        joint_count=20,continuous_joint_energies=energies(path),linear_joint_speed_rms_deg_s=native_linear_rms,
        matched_grid_motion=records,maximum_native_change_deg=float(np.max(abs(np.rad2deg(path.at(native_times)-native_seed)))),
        maximum_matched_skin_change_mm=float(np.max(np.linalg.norm(motions['optimized_total']-motions['accepted_linear'],axis=2)))*1000.,
        continuous_coefficient_bounds_clear=anatomy_pass,endpoint_positions_exact=bool(np.array_equal(path.at(native_times[[0,-1]]),native_seed[[0,-1]])),
        matched_original_source_invariants=dict(all_clear=invariants_clear,
            numeric_identity_absolute_tolerance=1e-12,
            maximum_elbow_roundoff_m=max(r['elbow_error_m'] for r in source_invariants),records=source_invariants),
        speed_no_regression=dict(total_joints=joint_speed_pass,whole_skin=material_speed_pass),
        independent_geometry_duty=dict(passes=audit['geometry_and_duty_passes'],sites=audit['sites']),
        material_derivative_reduction=material_reduction,
        baseline_geometry_duty=dict(passes=baseline['geometry_and_duty_passes'],sites=baseline['sites']),
        local_gain_without_regression=bool(joint_speed_pass and material_speed_pass and anatomy_pass and
            hold_clear and baseline_clear and all(material_reduction.values())),
        external_source_joins=joins,full_material_motion_C2=False,continuous_clearance_certified=False,
        comfort_validated=False,performance_accepted=False,default_changed=False)
    publish(FOLDER_OUT/'MATCHED_MOTION.json',result)
    print(json.dumps({k:result[k] for k in ('continuous_joint_energies','linear_joint_speed_rms_deg_s','matched_grid_motion','speed_no_regression','independent_geometry_duty','local_gain_without_regression')},indent=2),flush=True)
    print('LOCAL_GAIN_MEASURED; EXTERNAL_JOINS_AND_PERFORMANCE_UNACCEPTED' if result['local_gain_without_regression'] else 'LOCAL_CANDIDATE_REJECTED',flush=True)

if __name__=='__main__':main()
