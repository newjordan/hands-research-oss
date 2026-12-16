"""Bounded held-contact interval measurement on immutable saved patches.

Run from repository root, PYTHONPATH=., HAND_SCALE=.7284. Not acceptance.
Dense numeric replay is a diagnostic cross-check, not a certificate.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time

import mpmath
import numpy as np

from blockout import piano
from blockout.contact import on_key
from blockout.rig.hand import HandRig
from blockout.rig.interval_contact import ContactIntervals
from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_context_preparation_audit import value as evaluate


def coefficients(q0, v0, a0, q1, v1, a1, h):
    # Independent endpoint linear system in power basis (not Bernstein).
    c = np.zeros((6, len(q0)))
    c[:3] = q0, h*v0, h*h*a0/2
    A = np.array([[1., 1., 1.], [3., 4., 5.], [6., 12., 20.]])
    c[3:] = np.linalg.solve(A, np.array([q1-c[:3].sum(0),
        h*v1-c[1]-2*c[2], h*h*a1-2*c[2]]))
    return c


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def held_sources_for_segment(proto, patch, start, end):
    """Require complete held-duty coverage before any contact classification.

    Midpoint membership alone misses a short duty wholly inside one half of
    the segment. Every positive-length overlap must instead span the complete
    segment: the caller must split motion at duty edges. Boundary-only touching
    is not an overlapping duty; returned duties still get closed-endpoint FK
    checks. This is a coverage guard, not proof of key actuation.
    """
    if not np.isfinite([start, end]).all() or not start < end:
        raise ValueError('invalid segment interval')
    roles = dict(patch['roles'])
    if len(roles) != len(patch['roles']):
        raise ValueError('duplicate role source')
    selected = set(proto['selected_source_ids'])
    records = proto['source_records']
    relevant = [r for r in records if r['source_id'] in selected | roles.keys()]
    ids = [r['source_id'] for r in relevant]
    if len(ids) != len(set(ids)) or not (selected | roles.keys()) <= set(ids):
        raise ValueError('missing or duplicate source record')
    active = []
    for r in relevant:
        lo, hi, sid = r['start'], r['end'], r['source_id']
        if not np.isfinite([lo, hi]).all() or not lo < hi:
            raise ValueError('invalid duty interval')
        if lo >= end or hi <= start:
            continue
        if sid not in roles:
            raise ValueError(f'missing selected source role: {sid}')
        if lo > start or hi < end:
            raise ValueError(f'split at duty edges required: source {sid}')
        active.append((r, roles[sid]))
    if not active:
        raise ValueError('no held source on segment')
    return active


def run(roots, out, max_depth, max_cells, predicate='qa-contact'):
    if predicate not in ('qa-contact', 'production-ownership'):
        raise ValueError('unknown predicate')
    if predicate == 'production-ownership':
        from blockout.rig.interval_ownership import OwnershipIntervals
        classifier_type = OwnershipIntervals
    else:
        classifier_type = ContactIntervals
    out.mkdir(parents=True, exist_ok=False)
    sources = ['blockout/rig/interval_contact.py', 'lab/piano_interval_contact_trial.py',
               'blockout/rig/interval_ownership.py', 'blockout/contact.py',
               'lab/piano_context_preparation_audit.py', 'blockout/rig/hand.py',
               'blockout/rig/ik.py', 'blockout/rig/skeleton.py', 'blockout/rig/skin_contact.py',
               'blockout/rig_qa.py', 'blockout/piano.py', 'blockout/rig/furelise_cal.json',
               'blockout/rig/comfort.json', 'blockout/rig/comfort_mediapipe.json',
               'blockout/hand_model/skeleton.json', 'blockout/human_ref.json', 'requirements-interval-contact.txt']
    sources = [p for p in sources if Path(p).is_file()]
    sources += [str(root/name) for root in roots for name in ('PATCH.json', 'PROTOCOL.json')]
    captured = {p: Path(p).read_bytes() for p in sources}
    hashes = {p: hashlib.sha256(data).hexdigest() for p, data in captured.items()}
    (out/'sources').mkdir()
    for p, data in captured.items():
        archived = out/'sources'/hashes[p]
        if not archived.exists():
            archived.write_bytes(data)
    begin = time.perf_counter()
    results = []
    for root in roots:
        proto, patch = (json.loads((root/n).read_text()) for n in ('PROTOCOL.json', 'PATCH.json'))
        assert os.environ.get('HAND_SCALE') == proto['hand_scale']
        rig = HandRig(proto['side'])
        frame = piano.hand_frame_from_plan(1 if proto['side'] == 'R' else -1, 0., 0., 0.)
        rotation, _ = rig.root_from_hand_frame(frame, np.zeros(3))
        keyboard = {k['pitch']: k for k in piano.keyboard()}
        classifier = classifier_type(rig, rotation, keyboard)
        q, v, a, ts = [np.asarray(patch[k], float) for k in ('coordinates', 'velocities', 'accelerations', 'times')]
        assert q.shape == v.shape == a.shape == (len(ts), 3+len(rig.lo))
        assert len(ts) >= 2 and np.isfinite(ts).all() and np.all(np.diff(ts) > 0)
        assert all(np.isfinite(x).all() for x in (q, v, a))
        # Validate ALL duty coverage before spending any interval/replay budget.
        segment_duties = [held_sources_for_segment(proto, patch, ts[i], ts[i+1])
                          for i in range(len(ts)-1)]
        spec = proto['spec']
        segments = []
        for i, h in enumerate(np.diff(ts)):
            active = segment_duties[i]
            controls = classifier.bernstein(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            c = coefficients(q[i], v[i], a[i], q[i+1], v[i+1], a[i+1], h)
            near_black = any(piano.is_black(r['pitch']) for r, _ in active)
            for r, f in active:
                band = piano.hitpad(r['pitch'], f, near_black)
                policy = (() if predicate == 'production-ownership' else
                          (band, spec['minimum_hold_depth'], spec['contact_tolerance']))
                result = classifier.classify(controls, f, r['pitch'], *policy,
                    max_depth=max_depth, max_cells=max_cells)
                # Independent scalar native replay, including every interval witness
                # and 257 evenly spaced times. It neither proves nor replaces bounds.
                us = sorted(set(np.linspace(0, 1, 257).tolist()+[(cell['start']+cell['end'])/2
                            for cell in result['cells'] if cell['status'] == 'witnessed_violation']))
                failed = 0
                witness_replay_failed = 0
                qa_failed = 0
                witness_us = {(cell['start']+cell['end'])/2 for cell in result['cells'] if cell['status'] == 'witnessed_violation'}
                max_pad_enclosure_miss = 0.
                for u in us:
                    coord = evaluate(c, u)
                    _, _, points = rig.points(np.r_[coord[:3], np.zeros(3), coord[3:]], rotation)
                    pad = rig.chains[f].effector(points[f], rig._rots[f])
                    key = keyboard[r['pitch']]
                    qa_ok = (pad_on_key(pad, key, keyboard) and band[0] <= pad[1] <= band[1]
                          and key_surface(key, pad[1], 1.)-spec['contact_tolerance'] <= pad[2]
                          <= key_surface(key, pad[1], spec['minimum_hold_depth'])+1e-9)
                    qa_failed += not qa_ok
                    ok = on_key(r['pitch'], pad, keyboard) if predicate == 'production-ownership' else qa_ok
                    failed += not ok
                    if u in witness_us:
                        witness_replay_failed += not ok
                    # Cross-check some interval cell boxes vs native samples.
                    if u in (0., .25, .5, .75, 1.):
                        coord_iv = [classifier.iv.mpf([float(x)-2e-13, float(x)+2e-13]) for x in coord]
                        pad_iv = classifier.pad(coord_iv, f)
                        max_pad_enclosure_miss = max(max_pad_enclosure_miss,
                            max(max(float(pad_iv[j].a)-pad[j], pad[j]-float(pad_iv[j].b), 0.) for j in range(3)))
                assert witness_replay_failed == len(witness_us), 'interval violation not reproduced numerically'
                assert max_pad_enclosure_miss == 0., 'native scalar pad outside roundoff-sized input box'
                if result['status'] == 'certified':
                    assert failed == 0, 'certificate contradicted by replay'
                knot_margins = []
                for knot in (q[i], q[i+1]):
                    pad_iv = classifier.pad([classifier.s(z) for z in knot], f)
                    if predicate == 'production-ownership':
                        pm, _ = classifier.ownership_predicates(pad_iv, r['pitch'])
                        knot_margins.append({k: dict(bounds=[float(z.a), float(z.b)], strict=strict)
                                             for k, (z, strict) in pm.items()})
                    else:
                        pm, _ = classifier.margins(pad_iv, r['pitch'], *policy)
                        knot_margins.append({k: [float(z.a), float(z.b)] for k, z in pm.items()})
                budget_probe = classifier.classify(controls, f, r['pitch'], *policy, max_depth=0, max_cells=1)
                if predicate == 'qa-contact':
                    assert budget_probe['status'] != 'certified', 'wide uncertain cell wrongly certified'
                result.update(knot_margins=knot_margins, budget_probe_status=budget_probe['status'], segment=i, source_id=r['source_id'], finger=f, pitch=r['pitch'],
                    duration=h, start=ts[i], end=ts[i+1], numeric_replay_sites=len(us),
                    numeric_replay_failed_sites=failed, witness_count=len(witness_us),
                    independently_reproduced_witnesses=witness_replay_failed,
                    numeric_qa_contact_failed_sites=qa_failed,
                    max_pad_enclosure_miss=max_pad_enclosure_miss)
                segments.append(result)
                print(root.name, i, f, result['status'], result['evaluated_cells'], result['partition_fraction'], flush=True)
        results.append(dict(root=str(root), segments=segments))
    assert all(digest(p) == h for p, h in hashes.items())
    report = dict(schema='piano-interval-hold-research/v1', predicate=predicate,
        method='30-digit outward-rounded mpmath interval FK and quintic Bernstein subdivision',
        frozen_inputs='binary64 rig constants; exact-real Hermite interpolation of saved binary64 endpoints and h',
        scope=('contact.on_key spatial ownership ONLY; no thumb orientation, depth, force, collision, onset, audio or full-score acceptance'
               if predicate == 'production-ownership' else
               'native playing-pad held-contact ONLY; closed segment endpoints, not collision, onset, audio, full skin or full score'),
        max_depth=max_depth, max_cells=max_cells, mpmath=mpmath.__version__, input_hashes=hashes,
        environment={k: os.environ.get(k) for k in ('HAND_SCALE', 'RIG_CAL_PARTS', 'RIG_NO_FURELISE', 'RIG_COMFORT', 'HAND_MODEL')},
        patches=results, input_hashes_unchanged=True, production_motion_changed=False,
        performance_accepted=False, elapsed=time.perf_counter()-begin)
    (out/'RESULT.json').write_text(json.dumps(report, indent=2)+'\n')
    print('RESULT saved', out/'RESULT.json', 'elapsed', report['elapsed'], flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--roots', nargs='+', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--max-depth', type=int, default=14)
    p.add_argument('--max-cells', type=int, default=4095)
    p.add_argument('--predicate', choices=('qa-contact', 'production-ownership'), default='qa-contact')
    args = p.parse_args()
    run(args.roots, args.out, args.max_depth, args.max_cells, args.predicate)
