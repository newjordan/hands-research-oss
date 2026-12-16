"""Isolated mechanism replay from a frozen historical supported failure instant.

This is not matched trajectory evidence: same-frame primary coordinates and
carry targets are held fixed. Production env residuals stay on. Numerical result
reports exact pad/finite-key-depth identity, not comfort or mesh acceptance.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ['HAND_SCALE'] = '.7284'
import numpy as np
from blockout import piano
from blockout.contact import key_depth, on_key
from blockout.rig.composure import carried_pad_targets
from blockout.rig.hand import HandRig


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    source = ROOT / 'artifacts/realism/normal_hand_20261013/planned.anim.json'
    animation = json.loads(source.read_text())
    frame, side = 13, 'L'
    h, old = [animation['frames'][i]['hands'][side] for i in (frame, frame-1)]
    rig = HandRig(side)
    rotation = np.asarray(h['root']['rot'])
    q = lambda hand: np.array([hand['angles'][b][d] for ch in rig.chains for b, d, *_ in ch.dofs])
    primary = np.r_[h['root']['pos'], np.zeros(3), q(h)]
    previous = np.r_[old['root']['pos'], np.zeros(3), q(old)]
    _, _, points = rig.points(primary, rotation)
    pads = np.asarray(rig.effectors(points, rig._rots))
    np.testing.assert_array_equal(pads, np.asarray(h['pads']))
    assigned = h['assigned_keys']
    pressing = np.array([p is not None for p in assigned])
    depths = {int(p): d for p, d in animation['frames'][frame]['keys'].items()}
    targets = carried_pad_targets(rig, rotation, primary[:3], pads, pressing, np.ones(5), previous,
        lambda x, y, f: piano.surface_under(x, y, piano.TIP_R[f], depths), clearance=.003)
    # Recreate exported press-axis settings, without changing score assignments.
    overrides = animation['experiment_provenance']['overrides']
    weights = [np.asarray(overrides['PRESS_AXES_BLACK'] if piano.is_black(p) else overrides['PRESS_AXES'])*.8
               if p is not None else .15 for p in assigned]
    W = dict(comfort=9e-6, couple=5e-5, env=20., smooth=2e-5, comfort_sigma=True,
        activation=np.asarray(h['activation']), motion_last=previous, dt=1./24., max_joint_speed=12.,
        rest_override={f: previous[6+rig.sl[f]:6+rig.sl[f+1]] for f in range(5) if not pressing[f]},
        rest_override_w=1.)
    env = piano._key_env(depths, pressing, None, rig, assigned, None)
    keys = {k['pitch']: k for k in animation['keyboard']}
    records = {}
    for mode, fixed in (('unlocked', []), ('locked', np.flatnonzero(pressing).tolist())):
        result = rig.solve_fingers(rotation, primary, targets, weights, env=env,
            W={**W, 'fixed_fingers': fixed}, last=previous, iters=piano.FINGER_ITERS)
        _, _, final_points = rig.points(result, rotation)
        final = np.asarray(rig.effectors(final_points, rig._rots))
        contacts = []
        for f, p in enumerate(assigned):
            if p is not None:
                contacts.append(dict(finger=f, pitch=p, primary_depth=key_depth(p, pads[f], keys, .01),
                    secondary_depth=key_depth(p, final[f], keys, .01),
                    primary_on_key=on_key(p, pads[f], keys), secondary_on_key=on_key(p, final[f], keys),
                    displacement_mm=float(np.linalg.norm(final[f]-pads[f])*1000)))
        records[mode] = dict(fixed_digits=fixed, contacts=contacts,
            joint_change_rad=(result[6:]-primary[6:]).tolist(),
            maximum_speed_rad_s=float(np.max(abs(result[6:]-previous[6:]))*24),
            pads=final.tolist(), root_unchanged=np.array_equal(result[:6], primary[:6]))
        if mode == 'locked':
            for f in fixed:
                np.testing.assert_array_equal(result[6+rig.sl[f]:6+rig.sl[f+1]], primary[6+rig.sl[f]:6+rig.sl[f+1]])
                np.testing.assert_array_equal(final[f], pads[f])
    np.testing.assert_array_equal(primary[6:], q(h))
    report = dict(schema='contact-priority-local-replay/v1', status='reported',
        source=str(source.relative_to(ROOT)), source_sha256=sha(source), frame=frame, hand=side,
        primary_pads=pads.tolist(), carry_targets=targets.tolist(), assigned_keys=assigned, records=records,
        code_sha256={p: sha(ROOT / p) for p in ('blockout/rig/hand.py', 'blockout/rig/composure.py',
            'blockout/piano.py', 'lab/contact_priority_replay.py')},
        exact_primary_contact_retained=all(c['displacement_mm'] == 0. for c in records['locked']['contacts']),
        scope='Isolated historical same-root mechanism replay. Target-side identity is not trajectory music, collision clearance or comfort.',
        performance_accepted=False)
    output = ROOT / 'lab/realism_results/contact_priority_20261013.replay.json'
    with output.open('x') as stream:
        stream.write(json.dumps(report, indent=2)+'\n')
    print(json.dumps(dict(status=report['status'], exact_primary_contact_retained=report['exact_primary_contact_retained'],
        records={m: {'contacts': r['contacts'], 'maximum_speed_rad_s': r['maximum_speed_rad_s']} for m, r in records.items()}), indent=2))


if __name__ == '__main__':
    main()
