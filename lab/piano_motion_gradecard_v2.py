"""Optional onset-proxy evidence cannot be averaged away by a smoothness score.

Consumes explicit certified-safety and independently replayed early-depth receipts.
The optional half-depth contract is not a calibrated piano acoustic onset model.
Earlier gradecards/sources remain immutable. No motion or actuation is emitted.
"""
import argparse
import json
from pathlib import Path

from lab.piano_handoff_trial import put
from lab.piano_motion_gradecard import card, load, sha


def grade(candidate, audit, guard, witness_audit):
    base=card(candidate,audit)
    c=load(candidate/'CANDIDATE.json');r=load(guard/'RESULT.json');w=load(witness_audit)
    if r['schema']!='optional-early-qa-half-depth-guard/v1':
        raise ValueError('explicit supported optional contract required')
    if r['candidate_sha256']!=sha(candidate/'CANDIDATE.json'):
        raise ValueError('onset guard belongs to another motion')
    for key,p in (('candidate_sha256',candidate/'CANDIDATE.json'),
                  ('guard_result_sha256',guard/'RESULT.json'),
                  ('guard_sources_sha256',guard/'SOURCES.json')):
        if w[key]!=sha(p):raise ValueError('stale witness audit: '+key)
    if any(r[k] for k in ('modifies_native_permission_contract','physical_note_on_certified','threshold_acoustically_calibrated','performance_accepted')):
        raise ValueError('unsupported onset scope promotion')
    if any(w[k]for k in('physical_note_on_certified','threshold_acoustically_calibrated','performance_accepted')):
        raise ValueError('unsupported witness scope promotion')
    states=[x['status']for x in r['checks']]
    if not states or any(x not in ('certified','witnessed_violation','unresolved')for x in states):
        raise ValueError('complete known proxy grades required')
    aggregate=('witnessed_violation'if'witnessed_violation'in states else
               'unresolved'if'unresolved'in states else'certified')
    if r['proxy_grade']!=aggregate or w['proxy_grade']!=aggregate:
        raise ValueError('proxy grade disagrees with evidence')
    # This wrapper's supported independent evidence is a witnessed rejection only.
    # It must not treat a missing partial-horizon query as a successful guard.
    if aggregate!='witnessed_violation':
        raise ValueError('this audit format supports witnessed rejection only')
    roles={s:f for s,f in c['roles']}
    rows={row['source']:row for row in r['checks']}
    if len(rows)!=len(r['checks'])or set(rows)!=set(roles):
        raise ValueError('onset role coverage mismatch')
    failed={s for s,row in rows.items()if row['status']=='witnessed_violation'}
    witnessed=set()
    for item in w['witnesses']:
        s=item['source']
        if s not in failed or item['finger']!=roles[s]:
            raise ValueError('witness role mismatch')
        if not (item['qa_ownership'] and item['qa_half_depth_violation_metres']>0 and item['gated_emitted_depth']>.5):
            raise ValueError('nonviolating witness')
        if not (c['times'][0]<=item['time']<=c['times'][-1] and
                item['time']<=rows[s]['score_onset']-r['lead_guard_seconds']):
            raise ValueError('witness outside declared early interval')
        witnessed.add(s)
    if witnessed!=failed:raise ValueError('missing independent rejection witness')
    base['schema']='piano-evidence-separated-gradecard/v2'
    base['optional_onset_proxy']=dict(grade=aggregate,lead_guard_seconds=r['lead_guard_seconds'],
        threshold=.5,threshold_acoustically_calibrated=False,
        independent_native_witnesses=w['witnesses'],physical_note_on_grade='unresolved')
    base['combined_local_safety_and_declared_onset_proxy_grade']='witnessed_violation'
    base['rankable_smoothness']['eligible_for_current_native_safety_contract']=base['rankable_smoothness'].pop('eligible')
    base['rankable_smoothness']['eligible_for_declared_no_early_proxy_contract']=False
    base['rankable_smoothness']['may_offset_onset_proxy_violation']=False
    base['perfection_claimed']=False
    base['provenance'].update(onset_guard_result_sha256=sha(guard/'RESULT.json'),
        onset_guard_sources_sha256=sha(guard/'SOURCES.json'),witness_audit_sha256=sha(witness_audit),
        gradecard_v2_source_sha256=sha(Path(__file__)))
    return base


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('candidate','audit','guard','witness-audit','out'):
        p.add_argument('--'+arg,type=Path,required=True)
    a=p.parse_args();r=grade(a.candidate,a.audit,a.guard,a.witness_audit)
    put(a.out,r)
    print('SAFETY_ONSET_SMOOTHNESS_GRADECARD',json.dumps(r),flush=True)


if __name__=='__main__':main()
