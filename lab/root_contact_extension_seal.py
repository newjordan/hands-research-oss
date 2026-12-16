"""Replay frozen static/root and repertoire measurements without re-solving."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.root_contact_seal import sha,save,surfaces,support,production
from lab.root_contact_trial import encode
from blockout import piano
from blockout.control_exercises import exercise,compile_exercise
from blockout.rig.hand import HandRig
from blockout.piano_geometry import scene_from_animation

ART=ROOT/'artifacts/realism/root_contact_20261013'


def static_animation(objective,root_mode):
    base=ART/'static_matrix_v3';m=json.loads((base/'manifest.json').read_text())
    assert all(sha(ROOT/p)==h for p,h in m['code_sha256'].items())
    source=ROOT/m['source']['animation'];assert sha(source)==m['source']['animation_sha256']
    a=json.loads(source.read_text());report=json.loads((base/'report.json').read_text())
    rig=HandRig('R');probe=exercise('hold_low_move','R');score,_=compile_exercise(probe)
    plan=piano.prepare_plan(compiled_score=score,fps=a['fps'],start=0.,dur=probe['duration'],schedule=(),seed=0)
    for row in report['records']:
        if (row['objective'],row['root_mode'])!=(objective,root_mode):continue
        i=row['frame'];frame=a['frames'][i];h=frame['hands']['R'];ref=np.asarray(h['root']['rot'])
        x=np.r_[row['root_position'],np.zeros(3),row['angles']]
        frame['hands']['R']=encode(rig,x,ref,h,frame['body']['shoulders']['R'],h['elbow'])
        frame['body']['elbows']['R']=frame['hands']['R']['elbow']
        _,depth=piano._frame_targets(plan.hands,plan.first_visible+i)
        frame['keys']={str(k):float(v) for k,v in depth.items() if v>0.}
    a['root_contact_static_replay']=dict(objective=objective,root_mode=root_mode,
        manifest_sha256=sha(base/'manifest.json'),static_counterfactual=True,
        connected_trajectory=False,performance_accepted=False)
    return a


def check_static(geo):
    base=ART/'static_matrix_v3';m=json.loads((base/'manifest.json').read_text())
    r=json.loads((base/'report.json').read_text())
    assert sha(ROOT/m['source']['duties'])==m['source']['duties_sha256']
    duties=json.loads((ROOT/m['source']['duties']).read_text())['events']
    skin,op,faces,weights=geo['R'];records=[]
    for objective in ('proxy_axes','proxy_iso','skin_iso'):
        for mode in ('fixed','translation'):
            a=static_animation(objective,mode);counts={'held':[0,0],'moving':[0,0]}
            actual=None;error=None;production_count=0
            if objective=='skin_iso':
                p=base/f'{objective}.{mode}.replay.anim.json'
                assert json.loads(p.read_text())==a
                actual,error=production(p,base/f'{objective}.{mode}.production.json',geo)
            for row in r['records']:
                if (row['objective'],row['root_mode'])!=(objective,mode):continue
                i=row['frame'];f=a['frames'][i];v=op @ skin.from_frame(f['hands']['R'])
                scene=scene_from_animation(a,f,music_desk=True)
                expected=[e for e in duties if e['start']+.04<=f['t']<e['end']-.02]
                assert len(row['duties'])==len(expected)
                for e,d in zip(expected,row['duties']):
                    got=support(skin,weights,faces,v,e['pitch'],e['suggested_finger'],scene)
                    assert e['source_id']==d['source_id'] and got==d['triangle_supported_both']
                    counts[e['role']][0]+=int(got and d['key_command']>=.8);counts[e['role']][1]+=1
                    if actual is not None:
                        assert support(skin,weights,faces,actual[i]['R'],e['pitch'],e['suggested_finger'],scene)==got
                        production_count+=1
            g=r['groups'][objective+':'+mode]
            for role in counts:assert counts[role]==[g[role+'_supported'],g[role+'_total']]
            records.append(dict(objective=objective,root_mode=mode,reported_counts=g,replay_counts=counts,
                production_contacts_replayed=production_count,max_production_parity_error_mm=error))
    return dict(report_sha256=sha(base/'report.json'),records=records,
        static_counterfactual=True,connected_trajectory=False,performance_accepted=False)


def check_repertoire(geo):
    base=ART/'mozart_challenge12/pilot_v1';m=json.loads((base/'manifest.json').read_text())
    r=json.loads((base/'report.json').read_text())
    assert all(sha(ROOT/p)==h for p,h in m['code_sha256'].items())
    source=ROOT/m['source'];notes=ROOT/m['notes'];challenge=ROOT/m['challenge']
    assert sha(source)==m['source_sha256'] and sha(notes)==m['notes_sha256']
    assert sha(challenge)==m['challenge_sha256']
    draw=json.loads(challenge.read_text());assert draw['candidate_index']==12 and draw['start']==203.5
    old=json.loads(source.read_text());outputs={mode:json.loads((base/f'{mode}.anim.json').read_text()) for mode in ('fixed','translation')}
    actuals={};errors={}
    actuals['source'],errors['source']=production(source,base.parent/'source.production.json',geo)
    for mode,a in outputs.items():
        for key in ('scheduled_note_events','key_action_ledger','physical_key_plan','fingering','hand_model','keyboard'):
            assert a[key]==old[key]
        for f,before in zip(a['frames'],old['frames']):
            assert f['t']==before['t'] and f['keys']==before['keys']
            for side in ('L','R'):
                assert f['hands'][side]['assigned_keys']==before['hands'][side]['assigned_keys']
                assert f['hands'][side]['activation']==before['hands'][side]['activation']
        assert a['hand_scale']==.7284
        actuals[mode],errors[mode]=production(base/f'{mode}.anim.json',base/f'{mode}.production.v2.json',geo)
    result={}
    for mode in ('source','fixed','translation'):
        a=old if mode=='source' else outputs[mode];assigned=supported=held=held_supported=missing=clear=0;worst=0.
        for row in r['records']:
            measured=row['source'] if mode=='source' else row['treatments'][mode]
            side=row['hand'];i=row['frame'];f=a['frames'][i];scene=scene_from_animation(a,f,music_desk=True)
            skin,op,faces,weights=geo[side];v=actuals[mode][i][side]
            for c in measured['contacts']:
                got=support(skin,weights,faces,v,c['pitch'],c['finger'],scene)
                assert got==c['supported_both_diagonals']
                assigned+=1;supported+=int(got);held+=bool(c['original_held_notes'])
                held_supported+=int(bool(c['original_held_notes']) and got and c['source_key_depth']>=.9)
            missing+=len(measured['unassigned_original_held_notes']);clear+=measured['static_skin_clear']
            worst=max(worst,measured['geometry']['instrument']['maximum_penetration_mm'])
        result[mode]=dict(assigned=assigned,supported=supported,held_assigned=held,held_supported=held_supported,
            unassigned_original_held_observations=missing,static_clear_hand_poses=clear,hand_poses=6,
            worst_instrument_penetration_mm=worst,production_contacts_replayed=assigned,
            max_production_parity_error_mm=errors[mode])
    return dict(draw_sha256=sha(challenge),report_sha256=sha(base/'report.json'),summary=result,
        static_counterfactual=True,connected_trajectory=False,performance_accepted=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare-static',action='store_true');p.add_argument('--out',type=Path)
    args=p.parse_args()
    if args.prepare_static:
        for mode in ('fixed','translation'):
            save(ART/f'static_matrix_v3/skin_iso.{mode}.replay.anim.json',static_animation('skin_iso',mode))
        print('Prepared saved-row static replays; no new optimization');return
    if args.out is None:raise ValueError('--out required for evidence seal')
    geo=surfaces();result=dict(schema='piano-root-contact-extension-seal/v1',status='reported',
        static_matrix=check_static(geo),repertoire=check_repertoire(geo),evidence_replayed=True,
        performance_accepted=False,rig_promoted=False)
    save(args.out,result);print(json.dumps(result,indent=2))


if __name__=='__main__':main()
