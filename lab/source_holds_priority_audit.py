"""Replay the strict hold-to-next-preparation priority conflict, with real source."""
import argparse
import json
import os
from pathlib import Path
import sys

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
os.environ['HAND_SCALE']='.7284'
os.environ['PIANO_OVR']=json.dumps(dict(REACH_SPLIT=True,FINGER_CONTINUITY=True,
    WRIST_CARRY=False,NO_HAND_CROSS=False,COMPACT_HANDS=False))
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from blockout import midi,piano
from lab.contact_feasibility_trial import save,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--midi',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();source=args.source.resolve();midi_path=args.midi.resolve()
    a=json.loads(source.read_text());notes=midi.read(str(midi_path))
    score=piano.compile_score(notes,preserve_source_holds=True);H=score.hands['R'];finger=4
    ledger=next(r for r in score.action_ledger['records'] if r['source']['source_id']==401)
    if ledger['source']['start']!=69.75 or ledger['source']['end']!=70.125 or ledger['source']['pitch']!=64:
        raise ValueError('Exact frozen witness required')
    rows=[]
    for i in (42,43,44):
        frame=a['frames'][i];absolute=a['start']+frame['t'];target_time=absolute+piano.LEAD_TIP
        candidates=piano._event_candidates(H,finger,target_time)
        # Explicitly reconstruct the pre-edit stable reversed ordering.
        old=sorted(candidates,key=lambda e: -e[0])
        old=sorted(old,key=lambda e:0 if e[0]-piano.strike_time(e[5])<=target_time<=e[1] else 1)
        chosen=next(e for e in candidates if piano.finger_tip(target_time,e,[0,0,0],piano.TIP_R[finger],finger)[0] is not None)
        previous=next(e for e in old if piano.finger_tip(target_time,e,[0,0,0],piano.TIP_R[finger],finger)[0] is not None)
        held=ledger['source']['start']<=target_time<ledger['source']['end']
        rows.append(dict(index=i,absolute_time=absolute,target_time=target_time,
            previous_priority_pitch=previous[2],new_priority_pitch=chosen[2],source_hold_active=held,
            saved_prior_assignment=frame['hands']['R']['assigned_keys'][finger],
            original_gate_retained=bool(not held or chosen[2]==64)))
    result=dict(schema='piano-source-hold-priority-replay/v1',status='reported',
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (source,midi_path,Path(__file__),ROOT/'blockout/piano.py')},
        records=rows,all_requested_priorities_retained=all(r['original_gate_retained'] for r in rows),
        scope='Target priority replay, not regenerated motion or finite-skin contact.',
        performance_accepted=False,rig_promoted=False)
    save(args.out,result)
    print(json.dumps(result,indent=2))
    print('STRICT_HOLD_PRIORITY_REPLAY_OK' if result['all_requested_priorities_retained'] else 'STRICT_HOLD_PRIORITY_FAILED')
    raise SystemExit(0 if result['all_requested_priorities_retained'] else 2)


if __name__=='__main__':
    main()
