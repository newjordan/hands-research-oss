"""Explain a frozen failed-duty gate using the producer's source-stage ledger."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.contact_feasibility_trial import save,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('prerequisites',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args();source_path=args.source.resolve();preflight=args.prerequisites.resolve()
    source=json.loads(source_path.read_text());gate=json.loads(preflight.read_text())
    if sha(source_path)!=gate['input_sha256'][str(source_path.relative_to(ROOT))]:
        raise ValueError('Cannot trace a changed source')
    missing={d['source_id'] for row in gate['records'] for field in ('original_duties','original_releases')
             for d in row[field] if not d['assigned']}
    ledger=source['key_action_ledger']['records'];rows=[]
    for record in ledger:
        note=record['source']
        if note['source_id'] not in missing:
            continue
        actual_end=max((a['end'] for a in record['scheduled_actions'] if a['pitch']==note['pitch']),default=None)
        affected=[]
        for row in gate['records']:
            duties=[dict(role=role,**d) for role,field in (('held','original_duties'),('release','original_releases'))
                    for d in row[field] if d['source_id']==note['source_id'] and not d['assigned']]
            for duty in duties:
                absolute=duty['absolute_time']
                frame=source['frames'][row['index']]
                affected.append(dict(index=row['index'],fraction=row['fraction'],absolute_time=absolute,role=duty['role'],
                    assigned_keys=frame['hands'][row['side']]['assigned_keys'],digit=duty['digit']))
        fingers={int(a['finger']) for a in record['scheduled_actions'] if a['pitch']==note['pitch']}
        competing=[dict(source=r['source'],actions=r['scheduled_actions']) for r in ledger
            if r['hand']==record['hand'] and r['source']['source_id']!=note['source_id']
            and any(a.get('finger') in fingers and a['start']<note['end'] and a['end']>note['start']
                    for a in r['scheduled_actions'])]
        successors=[dict(source=r['source'],actions=r['scheduled_actions']) for r in ledger
            if r['hand']==record['hand'] and r['source']['source_id']!=note['source_id']
            and any(a.get('finger') in fingers and note['end']<=a['start']<=note['end']+.15
                    for a in r['scheduled_actions'])]
        predicted=[]
        from blockout.piano import strike_time
        for successor in successors:
            for action in successor['actions']:
                if action.get('finger') not in fingers:
                    continue
                # The immutable ordinary producer used this default touch. No
                # prediction is counted as a force or contact measurement.
                touch=.3
                predicted.append(dict(successor_id=successor['source']['source_id'],successor_pitch=action['pitch'],
                    successor_start=action['start'],touch_default=touch,
                    ordinary_preparation_lead_ms=1000*(strike_time(touch)+.02),
                    predicted_previous_end=action['start']-strike_time(touch)-.02))
        rows.append(dict(hand=record['hand'],source=note,scheduled_end=actual_end,
            shortened_ms=None if actual_end is None else 1000*(note['end']-actual_end),
            source_stages=record['stages'],mutations=record.get('mutations',[]),
            scheduled_actions=record['scheduled_actions'],affected_samples=affected,
            competing_same_digit_original_events=competing,next_same_digit_events=successors,
            preparation_policy_prediction=predicted))
    report=dict(schema='piano-window-original-duty-trace/v1',status='reported',
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (source_path,preflight,Path(__file__))},
        records=rows,performance_accepted=False,rig_promoted=False,
        conclusion='Pose-window optimization cannot restore an obligation deleted by schedule/ownership. Restore original-duration fingering before contact/smoothness; do not mask source duties.')
    save(args.out,report)
    print(json.dumps({k:report[k] for k in ('status','conclusion')},indent=2))
    for row in rows:
        print(json.dumps(dict(hand=row['hand'],pitch=row['source']['pitch'],source_id=row['source']['source_id'],
            shortened_ms=row['shortened_ms'],missing_samples=len(row['affected_samples']),
            competing_same_digit_events=row['competing_same_digit_original_events'],
            preparation_policy_prediction=row['preparation_policy_prediction']),indent=2))
    print('FROZEN_ORIGINAL_DUTY_TRACE_REPORTED; PERFORMANCE_NOT_ACCEPTED')


if __name__=='__main__':
    main()
