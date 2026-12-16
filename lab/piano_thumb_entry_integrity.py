"""Independent saved-entry evidence check, not a new continuous proof."""
import json
import hashlib
from collections import Counter
from pathlib import Path
import numpy as np
from blockout.rig_qa import key_surface
from blockout.rig.interval_entry import policy_schedule
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff, value


def main():
    b = Path('artifacts/realism/piano_thumb_entry_20261015_iteration24_v4')
    old = Path('artifacts/realism/piano_thumb_entry_20261015_iteration24_v2')
    load = lambda p: json.loads(p.read_text())
    audit, result, c = (load(b/n) for n in ('AUDIT.json','RESULT.json','CANDIDATE.json'))
    checks = [x for s in result['segments'] for part in s['cells']+s['boundaries'] for x in part['checks']]
    checks += [s['kinematics'] for s in result['segments']]
    assert len(checks) == 1146 and all(x['status']=='certified' for x in checks)
    assert result['status']=='certified' and not audit['motion']['failures'] and audit['motion']['emitter_failures']==0
    for name, digest in audit['hashes'].items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest, name
        assert hashlib.sha256((b/'sources'/digest).read_bytes()).hexdigest()==digest
    for name in ('CANDIDATE.json','RESULT.json'):
        assert (b/name).read_bytes()==(old/name).read_bytes()
    held = load(Path('artifacts/realism/piano_thumb_mean_20261015_iteration23_v1/CANDIDATE.json'))
    for k in ('times','coordinates','velocities','accelerations'):
        assert c[k][2:] == held[k]
    controls = {x:load(old/(x+'.json'))['status'] for x in ('BUDGET','EARLY_DEPRESSED','FAST')}
    assert controls == dict(BUDGET='unresolved',EARLY_DEPRESSED='witnessed_violation',FAST='witnessed_violation')
    g = graph_from_protocol(load(Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')))
    for roles in ([], [[15,0],[16,0]], [[15,0],[15,1]]):
        try:
            policy_schedule(g,c['times'][0],c['times'][-1],roles)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid roles accepted')
    try:
        policy_schedule(g,c['times'][0],g.by_id[15].end,[[15,0]])
    except ValueError:
        pass
    else:
        raise AssertionError('next source omitted at closed end')
    q,v,a = (np.array(c[k]) for k in ('coordinates','velocities','accelerations'))
    h = c['times'][2]-c['times'][1]
    coeff = power_coeff(q[1],v[1],a[1],q[2],v[2],a[2],h)
    key = g.keyboard[69]
    def depth(u):
        pad = g._geometry(value(coeff,u))[2][0]
        travel = key['top']-key_surface(key,pad[1],1.)
        return (key['top']-pad[2])/travel
    lo,hi = 0.,1.
    for _ in range(60):
        mid = (lo+hi)/2
        if depth(mid)<.5:
            lo = mid
        else:
            hi = mid
    half_time = c['times'][1]+h*(lo+hi)/2
    summary = dict(schema='entry-independent-integrity/v1',grade_counts=dict(Counter(x['status'] for x in checks)),
        evaluated_cells=result['evaluated_cells'],source_hashes_checked=len(audit['hashes']),
        archived_hashes_checked=len(audit['hashes']),prior_saved_candidate_and_grade_identical=True,
        held_tail_bit_identical=True,controls=controls,native_half_travel_time_diagnostic=half_time,
        native_half_travel_early_ms=1000*(g.by_id[15].start-half_time),performance_accepted=False)
    data = json.dumps(summary,indent=2)+'\n'
    target = b/'INTEGRITY.json'
    if target.exists():
        assert target.read_text()==data
    else:
        target.write_text(data)
    print('ENTRY_EXPLICIT_VERIFIER_OK',json.dumps(summary),flush=True)


if __name__=='__main__':
    main()
