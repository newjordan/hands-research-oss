"""Seal compact real result evidence, without changing prior iteration artifacts.

No performance acceptance semantics: consolidate independent Blender reports,
actual timestamps, frozen sample/seed selection and exact before/after invariants.
"""
import json,os,sys
from pathlib import Path
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[n]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import pose_vector
from lab.two_hand_context_trial import interpolation_metrics
from lab.contact_feasibility_trial import save,sha

ART=ROOT/'artifacts/realism/two_hand_context_20261013'
SOURCE=ROOT/'artifacts/realism/c2_contact_20261013/challenge30_final_source.anim.json'

def read(name):return json.loads((ART/name).read_text())
def action_summary(r):
    return dict(samples=r['samples'],combined_action_clear=r['clear'],
        maximum_penetration_mm=r['maximum_penetration_mm'],maximum_self_intersections=r['maximum_self_intersections'],
        records=[dict(frame=v['frame'],t=v['t'],self_intersections=v['self_intersections'],
            instrument_clear=v['instrument']['instrument_clear'],penetration_mm=v['instrument']['maximum_penetration_mm'],
            duties=[{k:d[k]for k in ('role','source_id','digit','pitch','independent_skin_depth','fulfilled')}
                    for d in v['obligations']])for v in r['records']])

def main():
    base=read('measurements.json');left=read('abduction_actual_action.json')
    offset=read('abduction_path_measurements.json');native=read('abduction_measurements.json')
    source=json.loads(SOURCE.read_text());candidate=read('abduction_c2offset.anim.json')
    scale=.7284
    if source['hand_scale']!=scale or candidate['hand_scale']!=scale:raise ValueError('Normal-size anatomy changed')
    exact=dict(window_endpoints=candidate['frames'][0]==source['frames'][0]and candidate['frames'][-1]==source['frames'][-1],
        all_left_roots=all(a['hands']['L']['root']==b['hands']['L']['root']for a,b in zip(candidate['frames'],source['frames'])),
        all_right_hands=all(a['hands']['R']==b['hands']['R']for a,b in zip(candidate['frames'],source['frames'])),
        all_keys=all(a['keys']==b['keys']for a,b in zip(candidate['frames'],source['frames'])),
        all_timestamps=all(a['t']==b['t']for a,b in zip(candidate['frames'],source['frames'])),
        source_ledger=candidate['key_action_ledger']==source['key_action_ledger'])
    if not all(exact.values()):raise ValueError('Idle correction changed a frozen invariant')
    rigs={s:HandRig(s)for s in ('L','R')}
    old=ROOT/'artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json'
    held_window=interpolation_metrics(json.loads(old.read_text()),rigs,[40,41,42,43,44])
    # Relative roots are calibration-continuous; SO(3) alone is not a C2 path.
    dt=1/source['fps'];rig=rigs['L'];coord=rig.sl[2]
    x=np.array([pose_vector(rig,f['hands']['L'])[6:][coord]for f in source['frames']])
    y=np.array([pose_vector(rig,f['hands']['L'])[6:][coord]for f in candidate['frames']])
    dynamics={}
    for label,q in [('source',x),('corrected',y),('additive_offset',y-x)]:
        dynamics[label]={name:float(np.max(abs(np.diff(q,n=i)/dt**i)))for i,name in
            [(1,'joint_velocity_rad_s'),(2,'joint_acceleration_rad_s2'),(3,'joint_jerk_rad_s3')]}
    # Full original distal set is not within the finite footprint at C48 f54.
    from blockout.skin import Skin
    from blockout.subdivision import catmull_clark
    skin=Skin('L',scale=scale);op,_=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    vertices=op@skin.from_frame(source['frames'][54]['hands']['L'])
    ids=np.flatnonzero((op@skin.weights)[:,skin.bone_index['finger1-3']]>.2)
    distal_minmax_mm=(np.array([vertices[ids].min(0),vertices[ids].max(0)])*1000).tolist()
    evidence_paths=[SOURCE,old,ROOT/'blockout/rig/motion.py',Path(__file__),
        ROOT/'lab/references/two_hand_context_20261013/PROTOCOL.md',
        ROOT/'lab/references/two_hand_context_20261013/challenge33.json',
        ROOT/'lab/rig_repertoire_v2.json',ROOT/'lab/references/hand_style_20261012/book.pdf',
        ROOT/'lab/references/hand_style_20261012/pages/p16-016.png']
    evidence_paths.extend(ART/n for n in ['measurements.json','relaxation_measurements.json',
        'abduction_measurements.json','abduction_actual_action.json','abduction_production.json',
        'abduction_path_measurements.json','offcollocation_actual_action.json','offcollocation_production.json',
        'challenge33_transfer_manifest.json','challenge33_source_left_actual.json','challenge33_2deg_left_actual.json',
        'challenge33_source_production.json','challenge33_2deg_production.json'])
    evidence_paths.extend(ROOT/p for p in base['input_sha256'])
    for p in [ART/'abduction_production.json',ART/'offcollocation_production.json',
              ART/'challenge33_source_production.json',ART/'challenge33_2deg_production.json']:
        report=json.loads(p.read_text())
        if report['passed']is not True:raise ValueError('Independent topology/geometry parity unverified')
        evidence_paths.extend(Path(r['data_file'])for r in report['records'])
    evidence_paths.extend(ROOT/'lab'/n for n in ['two_hand_context_trial.py','native_relaxation_trial.py',
        'idle_abduction_trial.py','idle_abduction_path_audit.py','idle_abduction_challenge33.py',
        'skin_parity.py','skin_parity_check.py','contact_window_rendered_audit.py'])
    report=dict(schema='piano-native-context-ablation-summary/v1',status='reported',hand_scale=scale,
        input_sha256={p.relative_to(ROOT).as_posix():sha(p)for p in dict.fromkeys(evidence_paths)},
        clementi_interpolation=base['clementi_interpolation'],held_window_interpolation=held_window,
        anatomical_attribution=[dict(frame=r['frame'],side=r['side'],
            maximum_unexpected=r['unexpected_maximum'],
            mixed_anatomical_category=r['records'][2]['anatomical_category'],
            mixed_region_pairs=r['records'][2]['dominant_region_pairs'],
            mixed_dominant_bone_pairs=r['records'][2]['dominant_bone_pairs'])for r in base['actual_native_folds']],
        rejected_rest_reset=[dict(frame=r['frame'],side=r['side'],self_intersections=r['self_intersections'],
            penetration_mm=r['instrument']['maximum_penetration_mm'],
            maximum_joint_correction_deg=r['maximum_joint_correction_deg'],
            two_sided_joint_speed_rad_s=r['two_sided_native_joint_speed_rad_s'],
            temporal_joint_budget_met=r['temporal_joint_budget_met'])for r in read('relaxation_measurements.json')['records']],
        left_2deg_native=action_summary(left),left_offcollocation_summary=offset['summary'],
        left_offcollocation_actual=action_summary(read('offcollocation_actual_action.json')),
        source_native_invariants=exact,native_24Hz_middle_abduction_differences=dynamics,
        thumb54_full_distal_bounding_box_mm=distal_minmax_mm,
        czerny33_control=action_summary(read('challenge33_source_left_actual.json')),
        czerny33_frozen_2deg=action_summary(read('challenge33_2deg_left_actual.json')),
        frozen_challenge33=json.loads((ROOT/'lab/references/two_hand_context_20261013/challenge33.json').read_text()),
        continuous_time_certified=False,full_window_audited=False,interhand_audited=False,
        source_hold_actuation_repaired=False,comfort_validated=False,performance_accepted=False,rig_promoted=False)
    save(ART/'SUMMARY.json',report)
    if (ART/'SUMMARY.json').stat().st_size>65536:raise ValueError('Compact deposition source exceeds 64 KiB')
    print('REAL_EVIDENCE_SUMMARY_RECORDED; PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')

if __name__=='__main__':main()
