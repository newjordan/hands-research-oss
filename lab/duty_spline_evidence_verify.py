"""Reconcile scoped duty-spline evidence; never accept a whole performance."""
import json
import math
import os
import argparse
from pathlib import Path
import sys
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from lab.duty_spline_audit import derivatives,summarize
from lab.native_joint_path_trial import publish,sha
from lab.evidence_checkpoint_15 import native_joint_differences


def require(value,message):
    if not value:
        raise ValueError(message)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='FINAL_EVIDENCE_v2.json')
    args=parser.parse_args()
    root=ROOT/'artifacts/realism/duty_spline_20261013'
    folder=root/'right_total_short_v5'
    protocol=json.loads((folder/'PROTOCOL.json').read_text())
    parameters=json.loads((folder/'PARAMETERS.json').read_text())
    audit=json.loads((folder/'surface_audit_v3.json').read_text())
    source=ROOT/protocol['source']
    a=json.loads(source.read_text())
    b=json.loads((folder/'candidate.native.anim.json').read_text())
    path=DutySpline(HandRig('R'),[a['frames'][i] for i in protocol['frames']],
                    protocol['controls'],protocol['mode'])
    z=np.asarray(parameters['parameters'])
    checks=0
    hashes=0
    differences=[]
    for case in ('right_total_long_v5','hanon12_total_v5','right_total_short_v5'):
        f=root/case
        p=json.loads((f/'PROTOCOL.json').read_text())
        require(sha(ROOT/p['source'])==p['source_sha256'],'Source pin '+case)
        hashes+=1
        for name,digest in p['code_sha256'].items():
            snapshot=f/'source_snapshot'/name
            pinned=snapshot if snapshot.exists() else ROOT/name
            require(sha(pinned)==digest,'Generation pin '+name)
            hashes+=1
            if sha(ROOT/name)!=digest:
                differences.append(dict(case=case,path=name,pinned_sha256=digest,
                                        live_sha256=sha(ROOT/name)))
    for name in ('PROTOCOL.json','PARAMETERS.json'):
        field='protocol_sha256' if name.startswith('PROTOCOL') else 'parameters_sha256'
        require(sha(folder/name)==audit[field],'Audit input pin '+name)
        hashes+=1
    require(sha(source)==audit['source_sha256'],'Audit source pin')
    hashes+=1
    require(a['hand_scale']==b['hand_scale']==.7284,'Hand size changed')
    require(a['key_action_ledger']==b['key_action_ledger'],'Physical source duty ledger changed')
    require(len(a['frames'])==len(b['frames']),'Source timeline changed')
    for i,(original,candidate) in enumerate(zip(a['frames'],b['frames'])):
        require(original['t']==candidate['t'],'Timing changed')
        require(original['keys']==candidate['keys'],'Key command changed')
        require(original['hands']['L']==candidate['hands']['L'],'Untreated left hand changed')
        if i not in protocol['frames']:
            require(original['hands']['R']==candidate['hands']['R'],'Outside-window right pose changed')
        checks+=4
    controls=path.bezier_hulls(z)
    maximum=0.
    for i,(lo,hi) in enumerate(zip(path.breaks,path.breaks[1:])):
        for u in (.137,.431,.893):
            actual=path.coordinates(float(lo+u*(hi-lo)),z)
            reconstructed=sum(math.comb(5,k)*u**k*(1-u)**(5-k)*controls[i,k] for k in range(6))
            maximum=max(maximum,float(np.max(abs(actual-reconstructed))))
            checks+=1
    require(maximum<1e-10,'Total emitted polynomial is not the certified hull')
    certificate=path.certificate(z)
    require(certificate==parameters['certificate'],'Native emission certificate differs')
    require(certificate['continuous_sufficient_kinematic_bounds'] and
            certificate['continuous_joint_rate_bound'],'Invalid emitted native path')
    checks+=2
    wanted=[(i,0.) for i in protocol['frames']]+[
        (i,u) for i in protocol['frames'][:-1] for u in protocol['independent_audit_fractions']]
    wanted=sorted(wanted)
    for key,value in audit['records'].items():
        require([(r['native_index'],r['fraction']) for r in value]==wanted,
                'Omitted, substituted, or reordered sampled site')
        require(summarize(value)==audit['summary'][key],'Summary does not equal actual samples')
        expected=derivatives(path,path.seed if key=='unconstrained_c2' else z)
        require(expected==audit['derivatives'][key],'Exact derivative reconstruction differs')
        for record in value:
            f=folder/'audit_sites'/f'{key}_{record["native_index"]}_{record["fraction"]:.6f}.json'
            site=json.loads(f.read_text())
            require(site['record']==record,'Summary site differs from pinned independent site')
            require(site['parameters_sha256']==sha(folder/'PARAMETERS.json') and
                    site['source_sha256']==sha(source) and
                    site['protocol_sha256']==sha(folder/'PROTOCOL.json'),'Independent site input pin')
            checks+=2
        checks+=3
    require(audit['summary']['contact_c2']['sampled_playing_clear'] <
            audit['summary']['contact_c2']['samples'] and audit['rig_promoted'] is False,
            'False playing promotion')
    all40=json.loads((folder/'ALL40_MEASUREMENT.json').read_text())
    require(native_joint_differences(a)==all40['source'],'All40 source derivative mismatch')
    require(native_joint_differences(b)==all40['candidate'],'All40 candidate derivative mismatch')
    checks+=3
    actual=[]
    for report,parity in [('HANON_ACTUAL_AUDIT.json','blender_hanon_boundaries.json'),
                          ('RIGHT_ACTUAL_AUDIT.json','blender_right_boundaries.json'),
                          ('right_total_short_v5/ACTUAL_SELECTED_AUDIT.json',
                           'right_total_short_v5/blender_display_poses.json')]:
        r=json.loads((root/report).read_text())
        p=json.loads((root/parity).read_text())
        require(p['passed'] is True and p['validation']=='complete','Incomplete actual topology parity')
        require(r['rig_promoted'] is False and r['performance_accepted'] is False,
                'Actual mesh false promotion')
        require(sha(root/parity)==r['input_sha256'][(root/parity).relative_to(ROOT).as_posix()],
                'Actual report parity input differs')
        for file,digest in r['input_sha256'].items():
            require(sha(ROOT/file)==digest,'Actual Blender input pin '+file)
            hashes+=1
        actual.append(dict(report=report,selected_samples=len(r['records']),
            playing_clear=sum(row['sampled_action_clear'] for row in r['records']),
            maximum_blender_error_mm=max(row['maximum_error_mm'] for row in p['records'])))
        checks+=3
        hashes+=1
    footprint=json.loads((folder/'FINITE_FOOTPRINT_FINDING.json').read_text())
    require(footprint['source_sha256']==sha(source) and
            footprint['parameters_sha256']==sha(folder/'PARAMETERS.json'),
            'Finite footprint measured different skin/parameters')
    hashes+=2
    for name,digest in footprint['code_sha256'].items():
        require(sha(ROOT/name)==digest,'Finite footprint code mismatch '+name)
        hashes+=1
    for row in footprint['records']:
        require(abs(row['command_minus_independent_depth']-
                    (row['incoming_depth']-row['actions']['0.0']['depth']))<1e-14,
                'Finite footprint depth discrepancy mismatch')
        require(abs(row['counterfactual_offset_bias']-
                    (row['actions']['0.0']['depth']-row['actions']['2e-06']['depth']))<1e-14,
                'Offset counterfactual arithmetic mismatch')
        checks+=2
    warning=footprint['records'][1]
    require(warning['minimum_vertex_solver_distance_mm']>0 and
            warning['vertex_finite_footprint_normal_gap_mm']>0 and
            warning['clipped_triangle_footprint_gap_mm']<0 and
            warning['clipped_witness_kind']=='edge/footprint intersection',
            'Missing same-skin vertex versus triangle witness')
    checks+=1
    result=dict(schema='duty-spline-scoped-evidence/v1',status='reported',
        evidence_consistency='MATCH',checks_reconciled=checks,immutable_hash_pairs=hashes,
        maximum_total_polynomial_reconstruction_error=maximum,
        native_certificate=certificate,live_source_differences=differences,
        sampled_comparison=audit['summary'],exact_derivatives=audit['derivatives'],
        actual_blender_scope=actual,performance_accepted=False,rig_promoted=False,
        verification_limits='Reconciles pins, polynomial, derivatives, preserved timeline/duties and independent site records. Does not rerun every mesh audit or certify unsampled/interhand/body/whole-path comfort.')
    publish(root/args.output,result)
    print('EVIDENCE_MATCH',checks,'checks;',hashes,'hash pairs;',
          'SAMPLED_PLAYING_FAIL; TRANSFER_FIXED_BOUNDARY_INFEASIBLE; rig_promoted=false',flush=True)


if __name__=='__main__':
    main()
