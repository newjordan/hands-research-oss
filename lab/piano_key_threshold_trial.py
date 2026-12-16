"""Saved-candidate key-threshold localization experiment; not musical admission.

Run from rig_realism with the same HAND_SCALE/PYTHONPATH as the entry trial.
Does not synthesize or edit any motion, policy, or prior result. JSON outputs
are immutable on retry. Native bisection only proposes interval brackets.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from blockout.contact import key_depth
from blockout.rig.interval_key_threshold import KeyThresholdIntervals, threshold_event
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff, value


def put(path, obj):
    data = json.dumps(obj, indent=2, allow_nan=False)+'\n'
    if path.exists():
        if path.read_text() != data:
            raise ValueError('refuse changed output: '+str(path))
    else:
        path.write_text(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--thresholds', type=float, nargs='+', default=[.2, .5, .8])
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    base = Path('artifacts/realism')
    saved = base/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    protocol = base/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json'
    c = json.loads(saved.read_text())
    g = graph_from_protocol(json.loads(protocol.read_text()))
    ts = c['times']
    q,v,a = [np.array(c[k]) for k in ('coordinates','velocities','accelerations')]
    powers = [power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],ts[i+1]-ts[i])
              for i in range(len(ts)-1)]
    def depth(t):
        i = min(len(powers)-1, max(0, int(np.searchsorted(ts,t,side='right')-1)))
        u = (t-ts[i])/(ts[i+1]-ts[i])
        return key_depth(69,g._geometry(value(powers[i],u))[2][0],g.keyboard,.010)
    events = []
    for theta in args.thresholds:
        lo,hi = ts[1],ts[2]
        assert depth(lo)<theta<depth(hi)
        for _ in range(50):
            mid=(lo+hi)/2
            if depth(mid)<theta:
                lo=mid
            else:
                hi=mid
        native_time=(lo+hi)/2
        bracket=(native_time-1e-6,native_time+1e-6)
        result=threshold_event(g,c,15,0,theta,bracket,max_depth=24,max_cells=8191)
        put(out/('EVENT_'+str(theta)+'.json'),result)
        print('EVENT',theta,result['status'],result['evaluated_cells'],bracket,flush=True)
        events.append(dict(threshold=theta,native_bisection_hint=native_time,
            bracket=list(bracket),status=result['status'],evaluated_cells=result['evaluated_cells'],
            early_ms_bracket=[1000*(g.by_id[15].start-bracket[1]),
                              1000*(g.by_id[15].start-bracket[0])]))
    ci=KeyThresholdIntervals(g.rig,g.rotation,g.keyboard)
    h=ts[2]-ts[1]
    B=ci.bernstein(q[1],v[1],a[1],q[2],v[2],a[2],h)
    # Whole attack permission period is NOT musical timing permission.
    early=ci.classify(B,0,69,.5,'below',max_depth=24,max_cells=8191)
    put(out/'NO_EARLY_HALF.json',early)
    tiny=threshold_event(g,c,15,0,.5,(1.5603739172628448,1.5603759172628446),
                         max_depth=0,max_cells=1)
    put(out/'BUDGET.json',tiny)
    # Shift the proposed bracket after the real crossing: cannot pass.
    half=next((e for e in events if e['threshold']==.5),None)
    misplaced=None
    if half:
        t=half['native_bisection_hint']
        misplaced=threshold_event(g,c,15,0,.5,(t+.001,t+.001002),max_depth=18,max_cells=4095)
        put(out/'MISPLACED.json',misplaced)
    summary=dict(schema='key-threshold-localization-experiment/v1',events=events,
        no_early_half_status=early['status'],budget_status=tiny['status'],
        misplaced_status=None if misplaced is None else misplaced['status'],
        score_onset=g.by_id[15].start,held_depth_requirement=g.spec.minimum_hold_depth,
        input_candidate_unchanged=True,physical_note_on_certified=False,
        performance_accepted=False)
    put(out/'SUMMARY.json',summary)
    paths=[saved,protocol,Path(__file__),Path('blockout/rig/interval_key_threshold.py')]
    for p in Path('blockout').rglob('*.py'):
        paths.append(p)
    for p in (Path('lab/piano_pose_slack_trial.py'),Path('lab/piano_thumb_path_evidence.py')):
        paths.append(p)
    manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}
    archive=out/'sources'
    archive.mkdir(exist_ok=True)
    for name,digest in manifest.items():
        dest=archive/digest
        data=Path(name).read_bytes()
        if dest.exists():
            assert dest.read_bytes()==data
        else:
            dest.write_bytes(data)
    put(out/'SOURCES.json',manifest)
    assert all(e['status']=='certified' for e in events),summary
    assert early['status']=='witnessed_violation',early['status']
    assert tiny['status']=='unresolved',tiny['status']
    assert misplaced is None or misplaced['status']=='witnessed_violation'
    print('KEY_THRESHOLD_EXPERIMENT_COMPLETE',json.dumps(summary),flush=True)


if __name__=='__main__':
    main()
