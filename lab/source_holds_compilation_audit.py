"""Matched whole-score gate audit for the opt-in original-duration scheduler.

Measures scheduling only. Saved notes are original MIDI; no synthesized timing
receipt, pedal evidence, contact or force claim is manufactured.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
os.environ['HAND_SCALE']='.7284'
os.environ['PIANO_OVR']=json.dumps(dict(REACH_SPLIT=True,FINGER_CONTINUITY=True,
    WRIST_CARRY=False,NO_HAND_CROSS=False,COMPACT_HANDS=False))
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from blockout import midi,piano
from blockout.key_actions import interval_conflicts
from lab.contact_feasibility_trial import save,sha


def measure(score):
    rows=score.action_ledger['records']
    lost=[]
    for row in rows:
        source=row['source'];actions=row['scheduled_actions']
        identity=[a for a in actions if a['pitch']==source['pitch']]
        retained=bool(identity and min(a['start'] for a in identity)<=source['start']+1e-9
                      and max(a['end'] for a in identity)>=source['end']-1e-9)
        if not retained:
            lost.append(dict(hand=row['hand'],source=source,actions=actions))
    return dict(source_count=len(rows),source_gates_retained=len(rows)-len(lost),lost=lost,
                overlapping_digit_requests=interval_conflicts(score.hands),
                action_ledger=score.action_ledger)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--midi',type=Path,required=True)
    parser.add_argument('--challenge',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();path=args.midi.resolve();challenge=args.challenge.resolve()
    draw=json.loads(challenge.read_text())
    if path!=ROOT/draw['song']['midi'] or draw['candidate_index']!=24:
        raise ValueError('Fixed source family/candidate24 only; no redraw')
    notes=midi.read(str(path));original=copy.deepcopy([vars(n) for n in notes])
    control=piano.compile_score(notes)
    strict=piano.compile_score(notes,preserve_source_holds=True)
    if original!=[vars(n) for n in notes] or control.notes!=strict.notes:
        raise ValueError('Compilation changed original notes')
    control_result,strict_result=measure(control),measure(strict)
    local=[]
    begin,end=draw['start']+42/24,draw['start']+47/24
    for label,score in (('control',control),('source_holds',strict)):
        for row in score.action_ledger['records']:
            note=row['source']
            if note['start']<end and note['end']>begin:
                local.append(dict(treatment=label,**row))
    result=dict(schema='piano-original-duration-compilation/v1',status='reported',
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in
            (path,challenge,ROOT/'blockout/piano.py',Path(__file__))},
        control=control_result,source_holds=strict_result,local_window=local,
        original_input_unchanged=True,hand_scale=.7284,default_changed=False,
        scope='Scheduling only. Full source gates are not contact, action, onset, release or comfort acceptance.',
        performance_accepted=False,rig_promoted=False)
    save(args.out,result)
    for label,value in (('control',control_result),('source_holds',strict_result)):
        print(json.dumps(dict(treatment=label,source_count=value['source_count'],
            retained=value['source_gates_retained'],overlapping_digit_requests=len(value['overlapping_digit_requests']))))
    for row in local:
        if row['source']['source_id']==401:
            print(json.dumps(dict(treatment=row['treatment'],source=row['source'],actions=row['scheduled_actions'])))
    print('ORIGINAL_SOURCE_GATES_RETAINED' if not strict_result['lost'] else 'SOURCE_GATES_STILL_LOST')
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')
    raise SystemExit(0 if not strict_result['lost'] else 2)


if __name__=='__main__':
    main()
