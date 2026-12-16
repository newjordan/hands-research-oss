"""Read-only reconciliation of reported working-hand evidence and publications.

This is scientific consistency acceptance only, never piano-playing acceptance.
Producer-generation hashes remain in archived receipts and may differ from live
library validation/docs; every difference is explicit, never replaced silently.
"""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
from lab.free_thumb_transfer import FOLDER
CHECKS=[]
def check(name,condition):
    CHECKS.append(dict(check=name,result=bool(condition)))
    if not condition:raise AssertionError(name)
def main():
    out=FOLDER/'collision_path';web=ROOT.parent/'results/band_site/web'
    audit=json.loads((out/'AUDIT.json').read_text());rows={k:[r for r in audit['records'] if r['treatment']==k] for k in ('source','candidate')}
    check('57 paired independent sites',all(len(r)==57 for r in rows.values()) and len(audit['paired'])==57)
    check('crossing counts reproduce reported reduction',sum(r['self_intersections'] for r in rows['source'])==1826 and sum(r['self_intersections'] for r in rows['candidate'])==263)
    check('geometry-clear samples',sum(r['geometry_clear'] for r in rows['source'])==0 and sum(r['geometry_clear'] for r in rows['candidate'])==8)
    check('16 worsened paired key sites retained',sum(p['penetration_change_mm']>.001 for p in audit['paired'])==16)
    check('original-duty retention is not playing success',audit['duties_no_regression'] and not audit['local_gain_without_regression'] and not audit['geometric_no_regression'] and all(audit['summary'][k]['hold_pass']==0 and audit['summary'][k]['hold_count']==57 and audit['summary'][k]['release_pass']==13 and audit['summary'][k]['release_count']==13 for k in rows))
    check('motion worsening retained',audit['motion']['candidate']['deg/s3']['rms']>audit['motion']['source']['deg/s3']['rms'] and audit['motion']['candidate']['deg/s']['rms']>audit['motion']['source']['deg/s']['rms'])
    rest=json.loads((FOLDER/'PILOT_RESULT.json').read_text())
    check('rest-transfer counterexample',rest['summary']['1.0']['total_self_intersections']==52 and rest['summary']['0.0']['total_self_intersections']==126 and rest['summary']['1.0']['maximum_instrument_penetration_mm']>2.5 and all(s['combined_eligible_clear']==0 for s in rest['summary'].values()))
    actual=json.loads((out/'actual/ACTUAL.json').read_text())
    check('actual Blender reference/candidate crossings',[r['self_intersections'] for r in actual['records'][::2]]==[0,48,78] and [r['self_intersections'] for r in actual['records'][1::2]]==[0,0,4])
    check('actual original bass duties fail',all(not o['fulfilled'] for r in actual['records'] for o in r['obligations'] if o['role']=='held'))
    witness=json.loads((out/'FIXED_WITNESS_BONES.json').read_text());fixed=json.loads((out/'FIXED_GEOMETRY.json').read_text())
    check('middle-finger obstruction',witness['thumb_influence']==0 and set(witness['bone_weights'])=={'finger3-2','finger3-3'} and abs(fixed['records'][0]['fixed_key_penetration_mm']-1.2383441556792096)<1e-12 and all(r['maximum_fixed_vertex_change_mm']==0 for r in fixed['records']))
    native=json.loads((out/'NATIVE_INVARIANTS.json').read_text())
    check('native96-frame nonthumb invariance',native['frames']==96 and native['max_nonthumb_joint_change_rad']==0 and native['changed_native_frames']==list(range(62,73)))
    # Pin actual measurements/current receipts. Archived generation drift is a
    # separate issue from immutable artifact corruption or missing source files.
    sources=[FOLDER/'PILOT_RESULT.json',out/'PROTOCOL.json',out/'AUDIT.json',
        FOLDER/'rest_actual_subdiv/ACTUAL.json',out/'actual/ACTUAL.json',
        FOLDER/'comparison_viz/RECEIPT.json',FOLDER/'comparison_viz/DENSE_RECEIPT.json',FOLDER/'SITE_PUBLICATION.json']
    hashes=[];drift=[]
    for p in sources:
        a=json.loads(p.read_text());pins=a.get('input_sha256',a.get('inputs',{}))
        for n,h in pins.items():
            q=Path(n);q=q if q.is_absolute() else ROOT/q
            check('source exists '+str(q.relative_to(ROOT)) if q.is_relative_to(ROOT) else 'external source exists '+q.name,q.exists())
            measured=sha(q);hashes.append(dict(receipt=str(p.relative_to(ROOT)),source=n,recorded_sha256=h,current_sha256=measured,matching=measured==h))
            if measured!=h:drift.append(dict(receipt=str(p.relative_to(ROOT)),source=n,recorded_sha256=h,current_sha256=measured))
    expected={('PILOT_RESULT.json','blockout/rig/free_digit.py'),('PROTOCOL.json','blockout/rig/free_digit.py'),('PROTOCOL.json','lab/free_thumb_collision_path.py')}
    check('exact disclosed producer-generation differences',{(Path(r['receipt']).name,r['source']) for r in drift}==expected)
    report=ROOT/'lab/references/free_thumb_transfer_20261014/RESULT.md';site=json.loads((FOLDER/'SITE_PUBLICATION.json').read_text())
    for asset in site['assets']:
        check('website immutable asset '+asset['published'],sha(web/asset['published'])==asset['sha256']==sha(ROOT/asset['source']))
    check('rendered website matches publication',sha(web/'index.html')==site['index_sha256'] and sha(web/'manifest.json')==site['manifest_sha256'])
    check('no falsely promoted video',site['no_new_performance_roughcut'] and not site['rig_promoted'] and not site['performance_accepted'])
    check('no promoted claims in evidence',not audit['performance_accepted'] and not audit['rig_promoted'])
    log=FOLDER/'HAND_CONSTRAINTS_VERIFIER.log';check('pre-existing hand verifier8OK','Ran 8 tests' in log.read_text() and '\nOK\n' in log.read_text())
    inputs=[report,FOLDER/'FINDINGS.json',out/'AUDIT.json',out/'actual/ACTUAL.json',out/'FIXED_GEOMETRY.json',out/'FIXED_WITNESS_BONES.json',out/'NATIVE_INVARIANTS.json',
        ROOT/'lab/references/free_thumb_transfer_20261014/PRIMARY_EXCERPTS.json',FOLDER/'comparison_viz/MINI_VIZ.png',FOLDER/'comparison_viz/DENSE_MEASUREMENT.png',FOLDER/'SITE_PUBLICATION.json',
        ROOT/'blockout/rig/free_digit.py',ROOT/'lab/free_thumb_collision_path.py',ROOT/'lab/free_thumb_path_audit.py',Path(__file__),log]
    result=dict(status='reported',schema='working-hand-research-checkpoint/v1',checks=CHECKS,scoped_consistency_checks=len(CHECKS),
        hash_pairs=hashes,archived_producer_generation_differences=drift,
        generation_difference_explanation='free_digit live validation now also fails closed on malformed/invalid ownership; valid digit behavior measured previously is unchanged. collision_path live invariants now allow <=1e-14 numerical joint comparison for paired replay rather than exact-array equality; no geometry/action tolerance changed. Producer-generation receipts kept intact.',
        canonical_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},
        result='reported evidence reconciles; candidate rejected for geometry and native-replay motion regressions',
        rig_promoted=False,performance_accepted=False,scope='Consistency of real experiments and explicit publication, not natural/continuous/whole-score acceptance')
    publish(FOLDER/'RESEARCH_CHECKPOINT.json',result)
    print('RESEARCH_CHECKPOINT_RECONCILED',len(CHECKS),'scoped checks;',len(hashes),'hashpairs;',len(drift),'disclosed generation differences; PERFORMANCE_NOT_ACCEPTED')
if __name__=='__main__':main()
