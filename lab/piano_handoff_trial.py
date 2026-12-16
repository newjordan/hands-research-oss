"""Bounded fixed-wrist source15-thumb -> source16-index research experiment.

Proposal solves and sampled screens are not certificates. Existing entry-path
interval gates remain authoritative; no duty, physical limit or tolerance edits.
Outputs are immutable and never replace the saved iteration24 candidate.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
import sys
import importlib.metadata
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np
from scipy.optimize import least_squares

from blockout import piano
from blockout.rig_qa import key_surface
from blockout.rig.interval_entry import certify_entry_path
from blockout.rig.interval_reach import ReachIntervals
from blockout.rig.interval_kinematics import KinematicIntervals
from lab.piano_interval_thumb_trial import native_margin
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff, value, derivative


def put(path, obj):
    data = json.dumps(obj, indent=2, allow_nan=False)+'\n'
    if path.exists():
        if path.read_text() != data:
            raise ValueError('refuse changed output: '+str(path))
    else:
        path.write_text(data)


def endpoint_search(g, c, bank):
    """Only the index changes; wrist, thumb and all other digits are locked."""
    base = np.array(c['coordinates'][-1])
    sl = slice(3+g.rig.sl[1], 3+g.rig.sl[2])
    lower, upper = np.array(g.limits.lower)[sl], np.array(g.limits.upper)[sl]
    d = g.by_id[16]; key = g.keyboard[d.pitch]
    ylo, yhi = piano.hitpad(d.pitch, 1, False)
    seeds = [base[sl]]
    layer = min(bank, key=lambda l: abs(l['time']-d.start))
    seeds += [np.array(s['q'])[sl] for s in layer['states']
              if [16, 1] in s['assignments']][:4]
    roles = ((15, 0), (16, 1))
    attempts = []; survivors = []
    for y in np.linspace(ylo+.001, yhi-.001, 5):
        for depth in (.85, .9, .95):
            target = np.array([key['x'], y, key_surface(key, y, depth)])
            for seed in seeds:
                def residual(x):
                    q = base.copy(); q[sl] = x
                    rr, rp, pads, samples, clear = g._geometry(q)
                    env = np.array(piano._key_env({69:.9, 71:depth}, [True,True,False,False,False],
                        rig=g.rig, pressing_keys=[69,71,None,None,None])(samples,rr,rp))
                    return np.r_[(pads[1]-target)/.001,
                        np.maximum(env-.00035, 0)/.0005,
                        np.maximum(-.00035-clear, 0)/.0005,
                        .0001*(x-base[sl])]
                opt = least_squares(residual, np.clip(seed,lower+1e-12,upper-1e-12),
                    bounds=(lower,upper),max_nfev=160,ftol=1e-10,xtol=1e-10,gtol=1e-10)
                q = base.copy(); q[sl] = opt.x
                reasons = list(g.geometry_reasons(d.start,q,roles,roles))
                if native_margin(g,q)<0: reasons.append('thumb facing')
                rec = dict(y=float(y),depth=depth,nfev=opt.nfev,cost=float(opt.cost),
                           reasons=reasons,q=q.tolist(),pad=g._geometry(q)[2][1].tolist())
                attempts.append(rec)
                if not reasons:
                    survivors.append(rec)
                    # First native survivor is a proposal only. Preserve bounded evidence.
                    return dict(attempts=attempts,survivors=survivors,
                                fixed_coordinates=[i for i in range(len(base)) if i not in range(sl.start,sl.stop)])
    return dict(attempts=attempts,survivors=survivors)


def measure(g, c, search, out):
    """Distinguish a static feasible target from a dynamically reachable one."""
    ci = ReachIntervals(g.rig, g.rotation, g.keyboard)
    q0 = np.array(c['coordinates'][-1]); zero = np.zeros(len(q0))
    onset = g.by_id[16].start
    budget = dict(max_cells=1023, max_depth=24)
    def reach(start, **kw):
        return ci.rest_start_contact(q0, start, onset, 1, 71,
            g.piano.hitpad(71,1,False), g.spec.minimum_hold_depth,
            g.spec.contact_tolerance, g.limits, **kw)
    r = reach(c['times'][-1], **budget)
    put(out/'REACH.json',r)
    print('REACH',r['status'],r['evaluated_cells'],flush=True)
    sweep = []
    for h in (.03,.04,.05,.06):
        item = reach(onset-h, **budget)
        sweep.append(item)
        print('LEAD',h,item['status'],item['evaluated_cells'],flush=True)
    put(out/'LEAD_SWEEP.json',sweep)
    # With no available depth subdivision, an unexcluded large box MUST remain
    # unresolved. This is not a feasible-path claim.
    low = reach(onset-.15,max_cells=1,max_depth=0)
    put(out/'BUDGET.json',low)
    assert low['status']=='unresolved'
    if not search['survivors']:
        raise RuntimeError('no native endpoint survivor')
    target = np.array(search['survivors'][0]['q'])
    endpoint = certify_entry_path(g,[onset,onset+.001],[[15,0],[16,1]],
        [target,target],[zero,zero],[zero,zero])
    put(out/'ENDPOINT_CERTIFICATE.json',endpoint)
    print('ENDPOINT_CERTIFICATE',endpoint['status'],endpoint['evaluated_cells'],flush=True)
    assert endpoint['status']=='certified'
    fast = ci.bernstein(q0,zero,zero,target,zero,zero,onset-c['times'][-1])
    bad = KinematicIntervals(g.limits).classify(fast,onset-c['times'][-1])
    put(out/'RUSHED_SPLICE_KINEMATICS.json',bad)
    assert bad['status']=='witnessed_violation'
    delta = max(abs(target-q0))
    summary = dict(status='reported',rest_start_result=r['status'],
        lead_sweep=[dict(start=x['start'],end=x['end'],status=x['status'],
                         evaluated_cells=x['evaluated_cells']) for x in sweep],
        endpoint_status=endpoint['status'],rushed_splice_status=bad['status'],
        exhausted_budget_status=low['status'],max_joint_displacement=float(delta),
        rest_to_rest_target_quintic_min_duration=max(1.875*delta/g.spec.joint_speed,
            float(np.sqrt((10/np.sqrt(3))*delta/g.spec.joint_acceleration))),
        saved_candidate_unchanged=True,physical_note_on_certified=False,
        full_handoff_certified=False,performance_accepted=False)
    put(out/'SUMMARY.json',summary)


def archive(out, inputs):
    hashes = {}
    paths = set(Path('blockout').rglob('*.py')) | set(Path('blockout').rglob('*.json'))
    root = Path.cwd().resolve()
    for module in tuple(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if filename:
            p = Path(filename).resolve()
            if p.is_relative_to(root) and p.suffix == '.py':
                paths.add(p.relative_to(root))
    paths |= {Path('blockout/hand_model/skeleton.json'), Path('blockout/human_ref.json'),
              Path(__file__), Path('lab/piano_thumb_path_evidence.py'),
              Path('lab/piano_pose_slack_trial.py'), Path('lab/piano_interval_thumb_trial.py'),
              Path('requirements-interval-contact.txt')} | set(inputs) | set(out.glob('*.json'))
    for p in sorted(paths):
        data = p.read_bytes(); digest = hashlib.sha256(data).hexdigest()
        dest = out/'sources'/digest; dest.parent.mkdir(exist_ok=True)
        if dest.exists():
            assert dest.read_bytes() == data
        else:
            dest.write_bytes(data)
        hashes[str(p)] = digest
    put(out/'SOURCES.json', hashes)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',required=True,type=Path)
    args = ap.parse_args(); args.out.mkdir(parents=True,exist_ok=False)
    root = Path('artifacts/realism')
    saved = root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    proto = root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json'
    bank = proto.with_name('candidates.json')
    forbidden = {k:v for k,v in os.environ.items()
                 if k.startswith('RIG_') or k in ('PIANO_OVR','HAND_MODEL')}
    if forbidden:
        raise ValueError('refuse model overrides: '+','.join(sorted(forbidden)))
    put(args.out/'ENVIRONMENT.json', dict(hand_scale=os.environ.get('HAND_SCALE'),
        model_overrides=forbidden, python=sys.version,
        packages={k:importlib.metadata.version(k) for k in ('numpy','scipy','mpmath')}))
    c = json.loads(saved.read_text()); g = graph_from_protocol(json.loads(proto.read_text()))
    search = endpoint_search(g,c,json.loads(bank.read_text()))
    put(args.out/'ENDPOINT_SEARCH.json',search)
    print('ENDPOINT',len(search['attempts']),len(search['survivors']),flush=True)
    if search['survivors']:
        measure(g,c,search,args.out)
    archive(args.out,[saved,proto,bank])
    if not search['survivors']:
        put(args.out/'BLOCKER.json',dict(status='inconclusive',
            reason='bounded index-only fixed-wrist endpoint family has no native survivor; not an impossibility proof',
            performance_accepted=False))
        raise RuntimeError('no native endpoint survivor')


if __name__ == '__main__':
    main()
