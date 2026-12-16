"""Reconcile experimental evidence, not accept playing or comfort."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from lab.native_joint_path_trial import publish,sha
from lab.duty_spline_audit import summarize,derivatives
from lab.evidence_checkpoint_15 import native_joint_differences

checks=0
hashes=0
differences=[]

def require(value,message):
    global checks
    checks+=1
    if not value:
        raise ValueError(message)

def pin(path,digest):
    global hashes
    require(sha(path)==digest,'Hash mismatch: '+str(path))
    hashes+=1

def document(path):
    return json.loads(path.read_text())

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='FINAL_EVIDENCE.json')
    args=parser.parse_args()
    root=ROOT/'artifacts/realism/surface_contact_20261013'
    names=['vertex_control','clipped','dense_budget','smooth_rms']
    plans={name:document(root/name/'PROTOCOL.json') for name in names}
    for key in ('source_sha256','frames','side','hand_scale','controls','mode','initial_parameters'):
        require(all(p[key]==plans[names[0]][key] for p in plans.values()),'Comparability: '+key)
    require(plans['clipped']['surface_contact'] and not plans['vertex_control']['surface_contact'],'Contact ablation')
    require(plans['dense_budget']['substeps']==8 and plans['clipped']['substeps']==2,'Grid denominator')
    source=ROOT/plans['clipped']['source']
    animation=document(source)
    for name,p in plans.items():
        folder=root/name
        pin(ROOT/p['source'],p['source_sha256'])
        pin(ROOT/p['initial_parameters']['path'],p['initial_parameters']['sha256'])
        for files in (p['code_sha256'],document(folder/'DEPENDENCY_PINS.json')['code_sha256']):
            for file,digest in files.items():
                pin(folder/'source_snapshot'/file,digest)
                if sha(ROOT/file)!=digest:
                    differences.append(dict(case=name,path=file,pinned=digest,live=sha(ROOT/file)))
        parameters=document(folder/'PARAMETERS.json')
        path=DutySpline(HandRig(p['side']),[animation['frames'][i] for i in p['frames']],p['controls'],p['mode'])
        z=np.asarray(parameters['parameters'])
        require(path.certificate(z)==parameters['certificate'],'Emitted certificate '+name)
        require(document(folder/'RESULT.json')['rig_promoted'] is False,'No promotion '+name)
        candidate=document(folder/'candidate.native.anim.json')
        require(candidate['hand_scale']==animation['hand_scale']==.7284,'Normal scale')
        require(candidate['key_action_ledger']==animation['key_action_ledger'],'Original ledger')
        require(len(candidate['frames'])==len(animation['frames']),'Original frame count')
        for i,(a,b) in enumerate(zip(animation['frames'],candidate['frames'])):
            require(a['t']==b['t'] and a['keys']==b['keys'],'Original time/key '+str(i))
            require(a['hands']['L']==b['hands']['L'],'Untouched left hand '+str(i))
            if i not in p['frames']:
                require(a['hands']['R']==b['hands']['R'],'Outside-window right '+str(i))
        for filename in ('SURFACE_AUDIT.json','EXTRA_TIME_AUDIT.json'):
            audit=document(folder/filename)
            pin(folder/'PROTOCOL.json',audit['protocol_sha256'])
            pin(folder/'PARAMETERS.json',audit['parameters_sha256'])
            plan=audit.get('sample_plan')
            fractions=plan['fractions'] if plan else p['independent_audit_fractions']
            if plan:
                pin(ROOT/plan['path'],plan['sha256'])
            expected=sorted([(i,0.) for i in p['frames']]+[(i,u) for i in p['frames'][:-1] for u in fractions])
            cache='audit_sites_'+plan['sha256'][:16] if plan else 'audit_sites'
            for treatment,records in audit['records'].items():
                require([(r['native_index'],r['fraction']) for r in records]==expected,'Complete sites '+name)
                require(summarize(records)==audit['summary'][treatment],'Summary '+name)
                require(derivatives(path,z if treatment=='contact_c2' else path.seed)==audit['derivatives'][treatment],'Exact jerk '+name)
                for r in records:
                    suffix=f'{r["fraction"]:.12f}' if plan else f'{r["fraction"]:.6f}'
                    site=document(folder/cache/f'{treatment}_{r["native_index"]}_{suffix}.json')
                    require(site['record']==r,'Immutable site record '+name)
                    require(site['protocol_sha256']==audit['protocol_sha256'] and site['parameters_sha256']==audit['parameters_sha256'] and site['source_sha256']==sha(source),'Site input pins')
            require(audit['rig_promoted'] is False and audit['comfort_validated'] is False,'Scope limits')
    budget=plans['dense_budget']['jerk_budget']
    pin(ROOT/budget['path'],budget['sha256'])
    measured=document(root/'dense_budget/SURFACE_AUDIT.json')['derivatives']['contact_c2']
    budget_ratios={key:measured[key]/limit for key,limit in budget['limits'].items()}
    parity=document(root/'blender_display.json')
    require(parity['passed'] is True and parity['validation']=='complete','External Blender parity')
    for file in ('ACTUAL_RIGHT_AUDIT.json','ACTUAL_LEFT_AUDIT.json','ACTUAL_DENSE_AUDIT.json'):
        actual=document(root/file)
        for path,digest in actual['input_sha256'].items():
            pin(ROOT/path,digest)
        require(actual['rig_promoted'] is False,'Actual scope')
    for name in names:
        probe=document(root/name/'FOOTPRINT_PARITY.json')
        require(probe['maximum_absolute_gap_delta_mm']==0. and probe['diagonal_comparisons']==56,'Exact scalar clipping '+name)
        pin(root/name/'PROTOCOL.json',probe['protocol_sha256'])
        pin(root/name/'PARAMETERS.json',probe['parameters_sha256'])
        require(probe['source_sha256']==sha(source),'Clipping source '+name)

    margin=document(root/'MARGIN_DIAGNOSIS.json')
    for row in margin['comparison']:
        error=abs(row['command_depth']-row['independent_skin_depth'])
        require(error==row['absolute_depth_error'] and .001-error==row['remaining_gate_margin'],'Margin arithmetic')
    all40=document(root/'ALL40_PAIRED_v3.json')
    for file,digest in all40['input_sha256'].items():
        pin(ROOT/file,digest)
    for name,value in all40['measurements'].items():
        input_path=source if name=='source' else root/name/'candidate.native.anim.json'
        require(native_joint_differences(document(input_path))==value,'All40 reconstruction '+name)
    guard=document(root/'hanon12_guard/RESULT.json')
    require(guard['reason']=='FIXED_BOUNDARY_INFEASIBLE' and guard['failed_fixed_indices']==[30,35] and not guard['solver_started'],'Fixed transfer not replaced')
    transfer=document(root/'hanon12_guard/PROTOCOL.json')
    pin(ROOT/transfer['source'],transfer['source_sha256'])
    require(transfer['frames']==[30,31,32,33,34,35] and transfer['side']=='R','Frozen Hanon window')
    boundary=document(root/'hanon12_guard/BOUNDARY_CHECK.json')
    require(boundary['necessary_boundaries_clear'] is False,'Transfer boundary failure')
    context=document(root/'TWO_HAND_CONTEXT_v2.json')
    pin(root/'blender_display.json',context['parity_sha256'])
    for file,digest in context['input_sha256'].items():
        pin(ROOT/file,digest)
    for record in context['records']:
        totals=[p['unexpected_surface_intersections'] for p in record['audit']['triangulations']+[record['audit']['cross_diagonal']]]
        require(totals==[sum(bucket.values()) for bucket in record['scope_counts']],'Whole two-hand scope buckets')
    dense_context=document(root/'DENSE_TWO_HAND_CONTEXT.json')
    pin(ROOT/dense_context['parity_path'],dense_context['parity_sha256'])
    for file,digest in dense_context['input_sha256'].items():
        pin(ROOT/file,digest)
    for record in dense_context['records']:
        totals=[p['unexpected_surface_intersections'] for p in record['audit']['triangulations']+[record['audit']['cross_diagonal']]]
        require(totals==[sum(bucket.values()) for bucket in record['scope_counts']],'Dense context buckets')
    for name in ('REFERENCE_PANEL_v2.json','MEASUREMENT_PANEL.json','SCHEMATIC_v2.json','DENSE_PANEL_v2.json'):
        panel=document(root/name)
        pin(ROOT/panel['output'],panel['sha256'])
        if name in ('REFERENCE_PANEL_v2.json','DENSE_PANEL_v2.json'):
            for input in panel['inputs']:
                pin(ROOT/input['path'],input['sha256'])
        elif name=='MEASUREMENT_PANEL.json':
            for input in panel['inputs'].values():
                pin(ROOT/input['path'],input['sha256'])
        else:
            pin(root/'MARGIN_DIAGNOSIS.json',panel['input_sha256'])
    result=dict(schema='surface-contact-evidence/v1',status='reported',evidence_consistency='MATCH',
        checks_reconciled=checks,immutable_hash_pairs=hashes,live_source_differences=differences,
        jerk_budget_ratios=budget_ratios,rig_promoted=False,performance_accepted=False,
        scope='Evidence reconciliation only; independent action samples still fail; not continuous/body/comfort acceptance')
    publish(root/args.output,result)
    print('EVIDENCE_MATCH',checks,'checks;',hashes,'hash pairs; NOT_PERFORMANCE_ACCEPTANCE',flush=True)

if __name__=='__main__':
    main()