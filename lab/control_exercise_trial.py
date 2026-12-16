"""Export and run original hand-control probes with strict, unshortened holds.

Run one preregistered development probe, not a cherry-picked exercise after a
physical failure. Digit allocation differences are visible and not overridden.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
REF=ROOT/'lab/references/control_exercises_20261013'
ART=ROOT/'artifacts/realism/control_exercises_20261013'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exclusive(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f:
        json.dump(value,f,indent=2);f.write('\n')


def variable(value):
    out=[value&127];value >>=7
    while value:
        out.insert(0,(value&127)|128);value >>=7
    return bytes(out)


def midi_bytes(probe):
    # Type 0, 480 ticks/quarter, with the declared diagnostic tempo. Hand/digit
    # prescriptions live in the paired duty JSON; MIDI alone cannot encode them.
    tempo=round(60000000/probe['bpm']);events=[]
    for e in probe['events']:
        channel=0 if probe['hand']=='R' else 1
        events.extend([(round(e['start_beat']*480),1,bytes([0x90+channel,e['pitch'],64])),
                       (round(e['end_beat']*480),0,bytes([0x80+channel,e['pitch'],0]))])
    data=b'\0\xff\x51\x03'+tempo.to_bytes(3,'big');previous=0
    for tick,_,event in sorted(events):
        data+=variable(tick-previous)+event;previous=tick
    data+=b'\0\xff\x2f\0'
    return b'MThd'+struct.pack('>IHHH',6,0,1,480)+b'MTrk'+struct.pack('>I',len(data))+data


def export():
    from blockout.control_exercises import KINDS,exercise,compile_exercise
    from blockout import midi
    records=[]
    for side in ('L','R'):
        for kind in KINDS:
            probe=exercise(kind,side)
            score,allocation=compile_exercise(probe)
            directory=ART/probe['id'];directory.mkdir(parents=True,exist_ok=True)
            source=directory/'source.mid'
            with source.open('xb') as f:f.write(midi_bytes(probe))
            expected=[(n.start,n.end,n.pitch,n.velocity) for n in probe['notes']]
            actual=[(n.start,n.end,n.pitch,n.velocity) for n in midi.read(str(source))]
            if actual!=expected:
                raise ValueError('Written MIDI differs from independent declared exercise notes')
            duties={k:v for k,v in probe.items() if k!='notes'}
            duties['allocation']=allocation;duties['source_midi']=str(source.relative_to(ROOT))
            duties['source_midi_sha256']=sha(source)
            target=directory/'duties.json';exclusive(target,duties)
            records.append(dict(id=probe['id'],duties=str(target.relative_to(ROOT)),duties_sha256=sha(target),
                midi=str(source.relative_to(ROOT)),midi_sha256=sha(source),notes=len(expected),
                hand_matches=allocation['requested_hand_matches'],
                desired_fingering_matches=allocation['suggested_fingering_matches']))
    value=dict(schema='piano-control-exercise-corpus/v1',status='reported',records=records,
        bpm=60.,scale=.7284,first_physical_probe='R_hold_low_move',
        selection='Declared lower-held neighbor task in the right hand; not selected from physics outcomes.',
        sources='lab/references/control_exercises_20261013/REFERENCES.md',
        no_exercise_performance_accepted=True,performance_accepted=False,
        code_sha256={p:sha(ROOT/p) for p in ('blockout/control_exercises.py','lab/control_exercise_trial.py')})
    exclusive(REF/'corpus.json',value)
    print(json.dumps(records,indent=2))


def solve(identifier):
    os.environ['HAND_SCALE']='.7284'
    os.environ['PIANO_OVR']=json.dumps(dict(PRESS_AXES=[20.,1.,20.],PRESS_AXES_BLACK=[20.,20.,20.],
        REPAIR_ITERS=2,PRESS_OVERSHOOT=.003,REACH_SPLIT=True,FINGER_CONTINUITY=True,
        FREE_CONTROL=False,WRIST_CARRY=False,NO_HAND_CROSS=False,COMPACT_HANDS=False,
        SOLVED_FREE_CARRY=False,SOLVED_CARRY_FIXED_WRIST=False,CONTACT_FIRST_CARRY=False))
    from blockout import piano
    from blockout.control_exercises import exercise,compile_exercise
    corpus=json.loads((REF/'corpus.json').read_text())
    item=next(r for r in corpus['records'] if r['id']==identifier)
    path=ROOT/item['duties']
    if sha(path)!=item['duties_sha256']:
        raise ValueError('Exercise source changed')
    duties=json.loads(path.read_text());probe=exercise(duties['kind'],duties['hand'],duties['bpm'])
    score,allocation=compile_exercise(probe)
    before=copy.deepcopy([vars(n) for n in probe['notes']])
    plan=piano.prepare_plan(compiled_score=score, fps=24,start=0.,dur=probe['duration'],schedule=(),seed=0)
    started=time.perf_counter();animation=piano.solve_plan(plan)
    if before!=[vars(n) for n in probe['notes']]:
        raise ValueError('Exercise notes were mutated')
    animation['control_probe']=dict(id=identifier,duties_sha256=sha(path),corpus_sha256=sha(REF/'corpus.json'),
        original_source_notes_unchanged=True,allocation=allocation,
        scale=.7284,mode='Planned formation; strict physical-key plan; no rendered-pad pilot correction.',
        performance_accepted=False)
    animation['experiment_provenance']=dict(schema='piano-control-probe-run/v1',
        input_sha256={p:sha(ROOT/p) for p in ('blockout/control_exercises.py','lab/control_exercise_trial.py',
                                           'lab/composure_trial.py','blockout/rig/hand.py','blockout/piano.py')},
        full_performance_accepted=False,seconds=time.perf_counter()-started)
    directory=ART/identifier
    exclusive(directory/'planned.anim.json',animation)
    exclusive(directory/'planned.anim.notes.json',[[n.start,n.end,n.pitch,n.velocity,n.track] for n in probe['notes']])
    print(json.dumps(dict(id=identifier,frames=len(animation['frames']),qa=animation['qa'],
        requested_hand_matches=allocation['requested_hand_matches'],desired_digits_match=allocation['suggested_fingering_matches'],
        seconds=animation['experiment_provenance']['seconds'],performance_accepted=False)))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('export','solve'))
    p.add_argument('--id',default='R_hold_low_move');a=p.parse_args()
    if a.action=='export':export()
    else:solve(a.id)


if __name__=='__main__':main()
