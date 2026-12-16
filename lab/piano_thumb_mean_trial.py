"""Measured opt-in mean-value contact experiment on an immutable saved C2 path.

Uses archived old grade as a historical comparison, not as current admission.
Native power-basis/emitter replay is diagnostic independent of the encloser.
Outputs refuse overwrite. Does not alter the candidate or production settings.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time
from unittest.mock import patch

import numpy as np

from blockout import piano
from blockout.rig.interval_contact_mean import MeanContactIntervals
from blockout.rig.interval_path import certify_path
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import replay, verify_partition, power_coeff, value, derivative


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate', type=Path, default=Path('artifacts/realism/piano_thumb_path_20261015_iteration22_v1'))
    ap.add_argument('--bank', type=Path, default=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid'))
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    load = lambda p: json.loads(p.read_text())
    c = load(args.candidate/'CANDIDATE.json')
    old = load(args.candidate/'RESULT.json')
    proto = load(args.bank/'PROTOCOL.json')
    g = graph_from_protocol(proto)
    dump(args.out/'CANDIDATE.json', c)
    start = time.monotonic()
    grade = certify_path(g, c['times'], c['roles'], c['coordinates'], c['velocities'],
                         c['accelerations'], contact_method='mean_value')
    dump(args.out/'RESULT.json', grade)
    print('MEAN_GRADE', grade['status'], grade['evaluated_cells'], time.monotonic()-start, flush=True)
    structure = verify_partition(g, grade)
    # Geometry and the production emitter see only independent native/power poses.
    with patch.object(piano, '_rig', return_value=g.rig), patch.object(piano, 'STRICT_KEY_CONTACT', True), patch.object(piano, 'PLAYING_POSTURE', True):
        motion = replay(g, c, samples=2049)
    dump(args.out/'REPLAY.json', motion)
    assert not motion['failures']
    # Cross-check analytic path derivative against finite-difference native pads
    # and independently evaluate the native softmin at many points of enclosures.
    ci = MeanContactIntervals(g.rig, g.rotation, g.keyboard)
    q, v, a = (np.asarray(c[k]) for k in ('coordinates','velocities','accelerations'))
    coverage = derivative_checks = 0
    maximum_derivative_error = 0.
    enclosures = []
    roles = tuple(map(tuple, c['roles']))
    hitpad = g.piano.hitpad(69, 0, False)
    for i, h in enumerate(np.diff(c['times'])):
        B = ci.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
        coeff = power_coeff(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
        net = [B]
        for _ in range(4):
            net = [child for parent in net for child in ci.split(parent)]
        for cell, controls in enumerate(net):
            bounds = ci.enclose(controls, 0)
            enclosures.append([[float(x.a), float(x.b)] for x in bounds])
            for u in np.linspace(cell/16, (cell+1)/16, 17):
                pose = value(coeff, u)
                pad = g._geometry(pose)[2][0]
                # Only a binary64 consistency diagnostic, not a roundoff proof.
                assert all(float(x.a)-1e-12 <= z <= float(x.b)+1e-12 for x,z in zip(bounds,pad))
                coverage += 1
        for u in np.linspace(.05,.95,11):
            pose, velocity = value(coeff,u), value(derivative(coeff),u)
            _, dp = ci.pad_derivative([ci.s(x) for x in pose], [ci.s(x) for x in velocity])
            analytic = np.array([(float(x.a)+float(x.b))/2 for x in dp])
            eps = 1e-5
            plus = g._geometry(value(coeff,u+eps))[2][0]
            minus = g._geometry(value(coeff,u-eps))[2][0]
            error = float(max(abs((plus-minus)/(2*eps)-analytic)))
            maximum_derivative_error = max(maximum_derivative_error,error)
            assert error < 1e-9
            derivative_checks += 1
        # Raise the whole proxy in contact-only coordinates. A known missing
        # hold must still be witnessed rather than certified by a tighter bound.
        raised = [[x+ci.s(.001) if j==2 else x for x in row] for j,row in enumerate(B)]
        bad = ci.classify(raised,0,69,hitpad,g.spec.minimum_hold_depth,g.spec.contact_tolerance,max_depth=4,max_cells=31)
        dump(args.out/f'RAISED_CONTACT_{i}.json',bad)
        assert bad['status']=='witnessed_violation'
    budget = certify_path(g,c['times'],c['roles'],c['coordinates'],c['velocities'],c['accelerations'],contact_method='mean_value',max_depth=0,max_cells=1)
    dump(args.out/'BUDGET_RESULT.json',budget)
    assert budget['status']=='unresolved'
    # A large middle jet is an interior kinematic failure, not a knot-position test.
    bad_v = v.copy()
    j = int(np.argmax(abs(bad_v[1])))
    bad_v[1,j] = g.spec.joint_speed*2
    bad = certify_path(g,c['times'],c['roles'],c['coordinates'],bad_v,a,contact_method='mean_value',max_depth=4,max_cells=31)
    dump(args.out/'FAST_RESULT.json',bad)
    assert any(x['name']=='kinematics' and x['status']=='witnessed_violation' for s in bad['segments'] for x in s['checks'])
    # Immutable exact candidate equality, not a changed-motion comparison.
    assert (args.out/'CANDIDATE.json').read_bytes() == (args.candidate/'CANDIDATE.json').read_bytes()
    paths = set(Path('blockout').rglob('*.py')) | set(Path('blockout/rig').glob('*.json'))
    paths |= {Path('blockout/hand_model/skeleton.json'),Path('blockout/human_ref.json'),Path('requirements-interval-contact.txt'),Path(__file__),Path('lab/piano_thumb_path_evidence.py'),Path('lab/piano_pose_slack_trial.py'),args.bank/'PROTOCOL.json'}
    paths |= set(args.candidate.glob('*.json'))
    paths |= set(args.out.glob('*.json'))
    hashes = {}
    for p in sorted(paths):
        data = p.read_bytes()
        h = hashlib.sha256(data).hexdigest()
        dest = args.out/'sources'/h
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists():
            assert dest.read_bytes()==data
        else:
            dest.write_bytes(data)
        assert hashlib.sha256(dest.read_bytes()).hexdigest()==h
        hashes[str(p)]=h
    contacts = lambda r:[dict(segment=i,**x) for i,s in enumerate(r['segments']) for x in s['checks'] if x['name'].startswith('contact:')]
    summary = dict(schema='thumb-mean-value-experiment/v1',status=grade['status'],
        candidate_unchanged=True,structure=structure,motion=motion,
        old_status=old['status'],old_grade_counts=dict(Counter(x['status'] for s in old['segments'] for x in s['checks'])),
        new_grade_counts=dict(Counter(x['status'] for s in grade['segments'] for x in s['checks'])),
        old_contact_cells=[x['evaluated_cells'] for x in contacts(old)],new_contact_cells=[x['evaluated_cells'] for x in contacts(grade)],
        evaluated_cells=grade['evaluated_cells'],coverage_diagnostics=coverage,derivative_diagnostics=derivative_checks,
        maximum_native_finite_difference_derivative_error=maximum_derivative_error,
        budget_status=budget['status'],fast_status=bad['status'],raised_contact_status='witnessed_violation',
        source_count=len(hashes),hashes=hashes,performance_accepted=False,native_roundoff_certified=False)
    dump(args.out/'ENCLOSURES.json',enclosures)
    dump(args.out/'AUDIT.json',summary)
    print('MEAN_AUDIT',json.dumps({k:v for k,v in summary.items() if k!='hashes'}),flush=True)


if __name__=='__main__':
    main()
