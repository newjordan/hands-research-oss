"""Original-duty observations for the same frozen passage; scheduling != contact."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.skin_action_trial import original_duties,original_releases
from lab.skin_action_motion import metrics
from lab.contact_feasibility_trial import save,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('control',type=Path)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--matched-priority',action='store_true',help=
        'Both inputs use full-score source holds; only the event-priority implementation differs')
    args=parser.parse_args();paths=[args.control.resolve(),args.candidate.resolve()]
    animations=[json.loads(p.read_text()) for p in paths]
    for key in ('hand_scale','start','speed','fps','keyboard'):
        if animations[0].get(key)!=animations[1].get(key):
            raise ValueError(f'Incomparable original clock/geometry: {key}')
    if len(animations[0]['frames'])!=len(animations[1]['frames']):
        raise ValueError('Do not drop a failed frame')
    if [f['t'] for f in animations[0]['frames']] != [f['t'] for f in animations[1]['frames']]:
        raise ValueError('Do not change any original sample time')
    changes=[]
    if args.matched_priority:
        if animations[0]['key_action_ledger']!=animations[1]['key_action_ledger']:
            raise ValueError('Matched priority comparison requires identical complete action ledgers')
        a,b=[v['experiment_provenance'] for v in animations]
        if a['overrides']!=b['overrides']:
            raise ValueError('Matched priority comparison requires equal controller overrides')
        x,y=a['input_sha256'],b['input_sha256']
        if set(x)!=set(y):
            raise ValueError('Matched priority comparison requires the same producer inputs')
        changes=[name for name in x if x[name]!=y[name]]
        if changes!=['blockout/piano.py']:
            raise ValueError('Priority pair requires only the piano controller source to differ')
    sources=[{r['source']['source_id']:r['source'] for r in a['key_action_ledger']['records']} for a in animations]
    common=set(sources[0]) & set(sources[1])
    if not common or any(sources[0][i]!=sources[1][i] for i in common):
        raise ValueError('Common original score event identities changed')
    begin=animations[0]['start'];end=begin+len(animations[0]['frames'])*animations[0].get('speed',1.)/animations[0]['fps']
    for table in sources:
        if any(n['start']<end and n['end']>begin and i not in common for i,n in table.items()):
            raise ValueError('An original event in the measured passage is missing')
    treatments=[]
    labels=('source_holds_previous_priority','source_holds_held_first_priority') if args.matched_priority else ('ordinary_window','full_score_source_holds')
    for label,animation in zip(labels,animations):
        rows=[]
        for side in ('L','R'):
            for i,frame in enumerate(animation['frames']):
                for role,ds in (('held',original_duties(animation,frame,side)),('release',original_releases(animation,frame,side))):
                    for duty in ds:
                        command=frame['keys'].get(str(duty['pitch']),0.)
                        rows.append(dict(role=role,side=side,index=i,**duty,command_depth=command,
                            ownership_known=bool(duty['digit'] in range(1,6)),
                            command_criterion=bool(command>=.9 if role=='held' else command<=.1)))
        totals={role:dict(observations=sum(r['role']==role for r in rows),
            assigned=sum(r['role']==role and r['assigned'] for r in rows),
            command_criterion=sum(r['role']==role and r['command_criterion'] for r in rows),
            assigned_and_command=sum(r['role']==role and r['assigned'] and r['command_criterion'] for r in rows))
            for role in ('held','release')}
        for role in ('held','release'):
            totals[role]['ownership_known']=sum(r['role']==role and r['ownership_known'] for r in rows)
        totals['release']['ownership_and_command']=sum(r['role']=='release' and r['ownership_known'] and r['command_criterion'] for r in rows)
        treatments.append(dict(treatment=label,totals=totals,records=rows,
            local_witness=[r for r in rows if r['source_id']==401 and 42<=r['index']<=47],
            motion={side:metrics([f['hands'][side] for f in animation['frames']],animation['fps']) for side in ('L','R')}))
    result=dict(schema='piano-original-duty-motion-comparison/v1',status='reported',
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths+[Path(__file__)]},
        treatments=treatments,source_and_clock_equal=True,common_source_id_count=len(common),
        source_ledger_sizes=[len(s) for s in sources],
        matched_priority=args.matched_priority,changed_producer_inputs=changes,
        comparison_limit='Matched full-score source-holds before/after held-first priority; identical ledgers and all other producer inputs.' if args.matched_priority else 'Whole-score compilation differs from ordinary window compilation as well as the source-hold flag. Do not attribute all pose/command differences to that flag.',
        release_assignment_limit='Release assigned is current old-pitch assignment, not required after lawful reassignment. Ownership-and-command is only a command diagnostic; full-skin release is a separate audit.',
        scope='Command diagnostic only; not achieved finite-skin contact or action/force proof.',
        performance_accepted=False,rig_promoted=False)
    save(args.out,result)
    for treatment in treatments:
        print(json.dumps({k:treatment[k] for k in ('treatment','totals','local_witness')},indent=2))
    print('ORIGINAL_DUTY_MOTION_REPORTED; PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')


if __name__=='__main__':
    main()
