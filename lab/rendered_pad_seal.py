"""Seal measured rendered-pad evidence; reject incomplete or mismatched sources."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/'lab/references/rendered_pad_20261013'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    manifest=REF/'experiment_v2.json';exp=json.loads(manifest.read_text())
    surface_path=REF/('surface_'+'_'.join(c['id'] for c in exp['cases'])+'.json')
    surface=json.loads(surface_path.read_text())
    if len(surface['records'])!=8 or surface['experiment_sha256']!=sha(manifest):
        raise ValueError('Eight complete matched production receipts required')
    inputs={str(manifest.relative_to(ROOT)):sha(manifest),str(surface_path.relative_to(ROOT)):sha(surface_path)}
    rows=[];scope=0
    for case in exp['cases']:
        path=ROOT/f"lab/realism_results/rendered_pad_20261013.{case['id']}.json"
        data=json.loads(path.read_text())
        if data['case']!=case or data['experiment_sha256']!=sha(manifest) or data['performance_accepted']:
            raise ValueError('Measured pilot identity differs')
        inputs[str(path.relative_to(ROOT))]=sha(path)
        if sha(ROOT/case['source'])!=case['source_sha256'] or sha(ROOT/case['notes'])!=case['notes_sha256']:
            raise ValueError('Original source identity changed')
        if len(data['records'])!=2*len(case['frames']):
            raise ValueError('Missing frozen pose measurement')
        code_unchanged=all(sha(ROOT/p)==digest for p,digest in exp['code_sha256'].items())
        # The new control-exercise module is outside this frozen inventory. Changes
        # to frozen files invalidate parity/pilot attribution; do not hide them.
        if not code_unchanged:raise ValueError('Frozen pilot computation source changed')
        for mode in ('proxy','rendered'):
            receipt=next(r for r in surface['records'] if r['case']==case['id'] and r['mode']==mode)
            source=ROOT/receipt['animation'];parity_path=ROOT/receipt['parity']
            parity=json.loads(parity_path.read_text());animation=json.loads(source.read_text());original=json.loads((ROOT/case['source']).read_text())
            if sha(source)!=receipt['animation_sha256'] or sha(parity_path)!=receipt['parity_sha256']:
                raise ValueError('Actual surface identity changed')
            if (not parity['passed'] or parity['validation']!='complete' or parity['hand_scale']!=.7284
                    or parity['subdivision_levels']!=2 or [r['frame'] for r in parity['records']]!=case['frames']):
                raise ValueError('Incomplete rendered surface audit')
            for key in ('fingering','scheduled_note_events','key_action_ledger','physical_key_plan'):
                if animation[key]!=original[key]:raise ValueError('Music/ownership ledger changed')
            for before,after in zip(original['frames'],animation['frames']):
                if before['keys']!=after['keys']:raise ValueError('Source commands changed')
                for side in 'LR':
                    for key in ('root','elbow','assigned_keys','activation'):
                        if before['hands'][side][key]!=after['hands'][side][key]:
                            raise ValueError('Physical dimensions/assignment/roots changed')
            scope+=len(parity['records']);inputs[receipt['animation']]=sha(source);inputs[receipt['parity']]=sha(parity_path)
        for mode in ('source','proxy','rendered'):
            records=[r['source'] if mode=='source' else r['treatments'][mode] for r in data['records']]
            contacts=[c for r in records for c in r['contacts']]
            held=[c for c in contacts if c['original_held_notes']]
            rows.append(dict(case=case['id'],mode=mode,assigned=len(contacts),supported=sum(c['supported_both_diagonals'] for c in contacts),
                held=len(held),supported_held=sum(c['supported_both_diagonals'] for c in held),
                unassigned_held=sum(len(r['unassigned_original_held_notes']) for r in records),
                static_clear_hands=sum(r['static_skin_clear'] for r in records),hand_poses=len(records),
                max_instrument_penetration_mm=max(r['geometry']['instrument']['maximum_penetration_mm'] for r in records),
                max_outgoing_joint_speed_rad_s=max(r['max_outgoing_joint_speed_rad_s'] or 0 for r in records),
                max_anatomy_excess_rad=max(r['joint_anatomy_excess_rad'] for r in records)))
    value=dict(schema='rendered-pad-evidence-seal/v1',status='reported',rows=rows,artifact_sha256=inputs,
        paired_solved_hand_poses=30,production_twohand_instants=scope,code_unchanged=True,
        maximum_production_parity_error_mm=max(r['max_error_mm'] for r in surface['records']),
        performance_accepted=False,rig_promoted=False,
        limitations=['Isolated static counterfactuals, not a new trajectory','Original source commands may fail to depress held keys',
          'No interhand, containment, continuous-time, tactile force, or clinical comfort acceptance',
          'Source held samples not assigned remain explicit; absence cannot count as support'])
    out=ROOT/'lab/realism_results/rendered_pad_20261013.sealed.json'
    with out.open('x') as f:json.dump(value,f,indent=2);f.write('\n')
    print(json.dumps(dict(status='reported',paired_solved_hand_poses=30,production_twohand_instants=scope,
        maximum_production_parity_error_mm=value['maximum_production_parity_error_mm'],
        performance_accepted=False,rig_promoted=False),indent=2))


if __name__=='__main__':main()
