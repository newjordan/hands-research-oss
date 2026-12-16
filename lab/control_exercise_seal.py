"""Seal first strict hold-control trial against source duties and Blender parity."""
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.skin_contacts import triangle_key_support
from blockout.piano_geometry import scene_from_animation
REF=ROOT/'lab/references/control_exercises_20261013'
ART=ROOT/'artifacts/realism/control_exercises_20261013/R_hold_low_move'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    report=ROOT/'lab/realism_results/control_exercises_20261013.first.json'
    r=json.loads(report.read_text());source=ROOT/r['animation'];a=json.loads(source.read_text())
    duty=ART/'duties.json';d=json.loads(duty.read_text());parity=ART/'planned.parity.json';p=json.loads(parity.read_text())
    assert r['animation_sha256']==sha(source) and r['duties_sha256']==sha(duty)
    assert a['hand_scale']==.7284 and p['hand_scale']==.7284 and p['passed'] and p['validation']=='complete'
    assert [x['frame'] for x in p['records']]==[x['frame'] for x in r['sampled_surfaces']]
    assert a['control_probe']['allocation']['suggested_fingering_matches']
    assert a['control_probe']['allocation']['requested_hand_matches']
    for e,entry in zip(d['events'],a['key_action_ledger']['records']):
        assert (entry['source']['start'],entry['source']['end'],entry['source']['pitch'])==(e['start'],e['end'],e['pitch'])
        for stage in ('ownership','slicing','key_action_plan','finger_reuse','reach_release'):
            assert entry['stages'][stage] and all(z['start']==e['start'] and z['end']==e['end'] for z in entry['stages'][stage])
    assert all(sha(ROOT/q)==h for q,h in a['experiment_provenance']['input_sha256'].items())
    geometries={}
    for side in ('L','R'):
        s=Skin(side,scale=.7284);op,faces=catmull_clark(len(s.vertices),s.faces,2,limit=True)
        geometries[side]=(s,op,faces,np.asarray(op@s.weights))
    checked=[];errors=[]
    for sample,production in zip(r['sampled_surfaces'],p['records']):
        i=sample['frame'];frame=a['frames'][i];scene=scene_from_animation(a,frame,music_desk=True)
        with np.load(production['data_file'],allow_pickle=False) as data:
            expected=np.concatenate([geometries[s][1]@data[s] for s in ('L','R')]);actual=data['blender']
        error,mapping=cKDTree(expected).query(actual)
        assert np.array_equal(np.sort(mapping),np.arange(len(expected)))
        assert error.max()*1000.<p['tolerance_mm'] and production['surface_faces_match']
        ordered=actual[np.argsort(mapping)];offset=geometries['L'][1].shape[0]
        s,op,faces,w=geometries['R'];v=ordered[offset:]
        diagonals=[np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
        for c in sample['contacts']:
            ids=np.flatnonzero(w[:,s.bone_index[f"finger{c['finger']}-3"]]>.2)
            checks=[triangle_key_support(v,t,ids,c['pitch'],scene) for t in diagonals]
            assert c['supported']==all(x['supported'] for x in checks)
            checked.append(dict(frame=i,finger=c['finger'],pitch=c['pitch'],supported=c['supported'],role=c['role']))
        errors.append(float(error.max()*1000.))
    summary=r['summary']
    assert summary['held_observations']==71 and summary['held_pad_proxy_depressed']==0
    assert summary['moving_observations']==25 and summary['moving_pad_proxy_depressed']==25
    assert not summary['wrong_allocation_observations'] and not any(x['supported'] for x in checked)
    receipt=dict(schema='piano-control-first-evidence-seal/v1',status='reported',
        source_sha256=sha(source),report=str(report.relative_to(ROOT)),report_sha256=sha(report),
        duties_sha256=sha(duty),production_parity=str(parity.relative_to(ROOT)),production_parity_sha256=sha(parity),
        exact_source_gate_and_assigned_digits_retained=True,code_hashes_unchanged=True,
        production_instants=len(p['records']),max_production_parity_error_mm=max(errors),
        actual_production_contact_replay=checked,summary=summary,performance_accepted=False,
        force_comfort_or_continuous_time_validated=False)
    target=ROOT/'lab/realism_results/control_exercises_20261013.sealed.json'
    with target.open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
    print(json.dumps(dict(status='reported',production_instants=len(p['records']),actual_contacts=len(checked),
                         max_production_parity_error_mm=max(errors),summary=summary,performance_accepted=False),indent=2))
if __name__=='__main__':main()
