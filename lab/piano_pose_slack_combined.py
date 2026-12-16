"""Bounded inventory of separate candidate gates, not production admission."""
import json
from pathlib import Path
from collections import Counter

from lab.piano_interval_contact_trial import digest
from lab.piano_interval_self_trial import partition


def run():
    base=Path('artifacts/realism');tag='piano_pose_slack_20261015_iteration18_'
    out=base/(tag+'combined_final');out.mkdir(exist_ok=False)
    summaries=[];assertions=0;references={}
    for name,expected in (('contact',3),('ownership',3),('bed',15),('self',234),('upper',20),('kinematics_final',3)):
        directory=base/(tag+name);report=json.loads((directory/'RESULT.json').read_text())
        for p,h in report['input_hashes'].items():
            assert digest(p)==h;assertions+=1
            archives=[directory/folder/h for folder in ('source_snapshot','sources') if (directory/folder/h).is_file()]
            if archives:
                assert all(digest(a)==h for a in archives);assertions+=1
            else:
                assert name=='bed','unexpected missing source archive'
            references[p]=h
        if name=='kinematics_final':grades=report['grades']
        else:
            patch=report['patches'][0]
            if name=='self':grades=[g for s in patch['segments'] for g in s['grades']]
            else:grades=patch.get('grades',patch.get('segments'))
        assert len(grades)==expected;assertions+=1
        for grade in grades:
            partition(grade);assert grade['status']=='certified';assertions+=2
            assert grade.get('numeric_replay_failed_sites',0)==0;assertions+=1
        summaries.append(dict(gate=name,statuses=dict(Counter(g['status'] for g in grades)),grades=len(grades),cells=sum(g['evaluated_cells'] for g in grades),leaves=sum(len(g['cells']) for g in grades),native_replay_sites=sum(g.get('numeric_replay_sites',0) for g in grades)))
        references[str(directory/'RESULT.json')]=digest(directory/'RESULT.json')
    replay=base/(tag+'audit_v1/RESULT.json');r=json.loads(replay.read_text())
    assert r['native_sites']==1548 and not r['native_failures'];assertions+=2
    for s in r['summaries']:
        assert s['position_margin']>0 and s['minimum_contact']>0
        assert s['maximum_environment']<=.0005 and s['minimum_self']>=-.0005
        assert max(s[k] for k in ('speed_utilization','acceleration_utilization','wrist_speed_utilization','wrist_acceleration_utilization'))<=1
        assertions+=5
    assert 0<r['jerk_reduction_fraction']<1;assertions+=1
    references[str(replay)]=digest(replay)
    references[str(Path(__file__))]=digest(__file__)
    for p,h in r['input_hashes'].items():
        assert digest(p)==h and digest(replay.parent/'source_snapshot'/h)==h
        references[p]=h;assertions+=2
    (out/'source_snapshot').mkdir()
    for p,h in references.items():(out/'source_snapshot'/h).write_bytes(Path(p).read_bytes())
    result=dict(schema='piano-slack-combined-inventory/v1',status='reported',local_assertions=assertions,grades=sum(s['grades'] for s in summaries),summaries=summaries,independent_replay_sites=1548,jerk_reduction_fraction=r['jerk_reduction_fraction'],input_hashes=references,production_admitted=False,global_stitching_accepted=False,scope='separate nominal frozen exact-real subgrades only; changed external poses require re-solving joins')
    (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='input_hashes'},indent=2))


if __name__=='__main__':run()
