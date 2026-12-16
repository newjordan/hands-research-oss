"""Inventory anchored subgrades and exact splice jets; not global admission."""
import json
from pathlib import Path
import numpy as np
from lab.piano_interval_contact_trial import digest
from lab.piano_interval_self_trial import partition


def run():
    base=Path('artifacts/realism');tag='piano_anchored_bump_20261015_iteration18_'
    out=base/(tag+'combined');out.mkdir(exist_ok=False)
    files={};summaries=[];checks=0
    for name in ('contact','ownership','bed','self','upper','kinematics'):
        folder=base/(tag+name);path=folder/'RESULT.json';r=json.loads(path.read_text());files[str(path)]=digest(path)
        for p,h in r['input_hashes'].items():
            assert digest(p)==h
            archives=[folder/d/h for d in ('source_snapshot','sources') if (folder/d/h).is_file()]
            assert name=='bed' or archives
            assert all(digest(a)==h for a in archives);files[p]=h;checks+=2
        if name=='kinematics':grades=r['grades']
        else:
            p=r['patches'][0]
            grades=[g for s in p['segments'] for g in s['grades']] if name=='self' else p.get('grades',p.get('segments'))
        for grade in grades:
            partition(grade);assert grade['status']=='certified'
            assert grade.get('numeric_replay_failed_sites',0)==0;checks+=3
        summaries.append(dict(gate=name,grades=len(grades),cells=sum(g['evaluated_cells'] for g in grades),leaves=sum(len(g['cells']) for g in grades),native_sites=sum(g.get('numeric_replay_sites',0) for g in grades)))
    root=base/(tag+'final');trial=json.loads((root/'RESULT.json').read_text())
    patch=json.loads((root/'PATCH.json').read_text())
    seedpath=next(Path(p) for p in trial['input_hashes'] if p.endswith('all_digits/PATCH.json'));seed=json.loads(seedpath.read_text())
    for k in ('coordinates','velocities','accelerations'):
        np.testing.assert_array_equal(np.array(patch[k])[[0,-1]],np.array(seed[k])[[0,-1]]);checks+=1
    assert patch['times']==seed['times'] and patch['roles']==seed['roles'];checks+=2
    ap=base/(tag+'audit_final')/'RESULT.json';audit=json.loads(ap.read_text());files[str(ap)]=digest(ap)
    assert not audit['native_failures'] and audit['jerk_reduction_fraction']>0;checks+=2
    for p,h in audit['input_hashes'].items():assert digest(p)==h;files[p]=h;checks+=1
    files[str(Path(__file__))]=digest(__file__);(out/'source_snapshot').mkdir()
    for p,h in files.items():(out/'source_snapshot'/h).write_bytes(Path(p).read_bytes())
    result=dict(schema='piano-anchored-combined/v1',status='reported',local_assertions=checks,summaries=summaries,total_grades=sum(s['grades'] for s in summaries),external_jets_identical=True,timing_fingering_unchanged=True,jerk_reduction_fraction=audit['jerk_reduction_fraction'],independent_native_poses=audit['native_sites'],input_hashes=files,production_admitted=False,full_score_accepted=False)
    (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='input_hashes'},indent=2),flush=True)


if __name__=='__main__':run()
