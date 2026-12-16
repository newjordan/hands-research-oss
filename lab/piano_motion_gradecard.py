"""Evidence-separated piano grade card: safety before smoothness, never perfection.

No single averaged score can hide a violation or unresolved interval. Local nominal
certification cannot promote physical onset, full-score coverage or perceptual grace.
Consumes explicit result/audit files, validates their identity, and emits no motion.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from lab.piano_handoff_trial import put
from lab.piano_motion_grades import metrics
from lab.piano_pose_slack_trial import graph_from_protocol
from blockout.rig.entry_evidence import validate_entry_evidence


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())


def card(candidate,audit):
    c=load(candidate/'CANDIDATE.json');r=load(candidate/'RESULT.json');au=load(audit/'AUDIT.json')
    if r['schema']!='native-proxy-entry-path/v1':raise ValueError('unsupported classifier receipt')
    for key,file in (('candidate_sha256','CANDIDATE.json'),('result_sha256','RESULT.json'),('sources_sha256','SOURCES.json')):
        if au[key]!=sha(candidate/file):raise ValueError('stale audit: '+file)
    # The audit itself is reported evidence, not an independently trusted oracle.
    if (au['status']!='reported' or au['failures']!={} or
        any(au[k] is not False for k in ('dense_replay_is_certificate','performance_accepted',
            'physical_note_on_certified','grace_calibrated','full_handoff_certified'))):
        raise ValueError('contradictory replay evidence')
    if au['nominal_proxy_horizon']!=[c['times'][0],c['times'][-1]]:raise ValueError('audit horizon mismatch')
    # Hash agreement alone does not establish nonempty, complete query coverage.
    # Validate source identity before constructing the graph from original inputs.
    source=load(candidate/'SOURCES.json')
    spec=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    required={str((candidate/f).resolve()) for f in ('CANDIDATE.json','RESULT.json')}
    required.add(str(spec.resolve()))
    if not isinstance(source,dict) or not required <= {str(Path(p).resolve()) for p in source}:
        raise ValueError('missing candidate/result/protocol source bindings')
    for name,digest in source.items():
        if not isinstance(digest,str) or len(digest)!=64 or any(x not in '0123456789abcdef' for x in digest):
            raise ValueError('invalid source digest')
        if sha(Path(name))!=digest or sha(candidate/'sources'/digest)!=digest:
            raise ValueError('changed current or archived source: '+name)
    g=graph_from_protocol(load(spec))
    evidence=validate_entry_evidence(c,r,
        duties=[dict(source=d.source_id,pitch=d.pitch,start=d.start,end=d.end) for d in g.duties],
        attack_lead=g.spec.attack_lead,release_tail=g.spec.release_tail,
        coordinate_count=len(g.limits.lower),self_pair_count=len(g.rig._skin_pairs))
    for key in ('checked_subgrades','continuous_certificate_leafs'):
        if type(au[key]) is not int or au[key]!=evidence[key]:
            raise ValueError('audit coverage/count mismatch: '+key)
    if type(au['source_hashes_checked']) is not int or au['source_hashes_checked']!=len(source):
        raise ValueError('audit source inventory mismatch')
    if type(au['native_emitter_pose_evaluations']) is not int or au['native_emitter_pose_evaluations']<=0:
        raise ValueError('empty native replay')
    parts=[]
    for seg in r['segments']:
        parts.append(seg['kinematics'])
        for item in seg['cells']+seg['boundaries']:parts.extend(item['checks'])
    statuses=[p['status']for p in parts]
    if any(s not in('certified','witnessed_violation','unresolved')for s in statuses):raise ValueError('unknown grade')
    aggregate='witnessed_violation'if'witnessed_violation'in statuses else 'unresolved'if'unresolved'in statuses else 'certified'
    if aggregate!=r['status']:raise ValueError('classifier aggregate mismatch')
    if any(r[k]for k in('performance_accepted','physical_note_on_certified','native_roundoff_certified','exterior_splice_certified')):raise ValueError('unsupported scope promotion')
    start,end=c['times'][0],c['times'][-1]
    duties=[]
    for source,finger in c['roles']:
        d=g.by_id[source]
        duties.append(dict(source=source,finger=finger,pitch=d.pitch,duty=[d.start,d.end],
            permission=[d.start-g.spec.attack_lead,d.end+g.spec.release_tail],
            whole_duty_in_horizon=bool(start<=d.start and d.end<=end),
            release_permission_closing_in_horizon=bool(start<=d.end+g.spec.release_tail<=end)))
    m=metrics(c,np.array(g.limits.speed),np.array(g.limits.acceleration))
    return dict(schema='piano-evidence-separated-gradecard/v1',status='reported',horizon=[start,end],
        structural_evidence=evidence,
        local_nominal_safety=dict(grade=aggregate,certified_subgrades=statuses.count('certified'),
            violated_subgrades=statuses.count('witnessed_violation'),unresolved_subgrades=statuses.count('unresolved'),
            model='frozen-binary64 exact-real native proxies',hardware_roundoff_certified=False),
        replay=dict(status='reported',evaluations=au['native_emitter_pose_evaluations'],failures=au['failures'],
            method=au['independent_method'],dense_samples_are_proof=False),
        duties=duties,rankable_smoothness=dict(eligible=aggregate=='certified',
            joint_peak_jerk_rad_s3=max(m['peaks']['jerk'][3:]),
            joint_maximum_jerk_jump_rad_s3=max(m['maximum_jerk_jump_by_coordinate'][3:]),
            joint_total_integrated_squared_jerk_rad2_s5=sum(m['integrated_squared_jerk'][3:]),
            lower_is_smoother_not_safer=True,perceptual_grade='unresolved'),
        physical_note_on_grade='unresolved',whole_performance_grade='unresolved',
        exterior_splice_grade='unresolved',full_skin_uncertainty_grade='unresolved',
        performance_accepted=False,perfection_claimed=False,
        provenance=dict(candidate_sha256=sha(candidate/'CANDIDATE.json'),result_sha256=sha(candidate/'RESULT.json'),
            audit_sha256=sha(audit/'AUDIT.json'),gradecard_source_sha256=sha(Path(__file__)),
            evidence_gate_sha256=sha(Path('blockout/rig/entry_evidence.py'))))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--audit',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    x=card(a.candidate,a.audit);put(a.out,x);print('EVIDENCE_GRADECARD',json.dumps(x))


if __name__=='__main__':main()
