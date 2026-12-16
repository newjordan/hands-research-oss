"""Measure stationary knot sensitivity, not a motion proposal or acceptance.

Uses saved binary64 native constants and the unchanged rig_qa contact policy,
including its fixed +1e-9 m upper height comparison slack. Contact is inferred
from pad height; there is no independent dynamic key trajectory here.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.interval_contact import ContactIntervals
from blockout.rig_qa import key_surface, pad_on_key


def run():
    root = Path('artifacts/realism/piano_clearance_preparation_20261015_all_digits')
    paths = [root/'PATCH.json', root/'PROTOCOL.json', Path(__file__),
             Path('blockout/rig/interval_contact.py')]
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    hashes = {str(p): digest(p) for p in paths}
    patch, proto = [json.loads((root/name).read_text()) for name in ('PATCH.json', 'PROTOCOL.json')]
    rig = HandRig(proto['side'])
    R, _ = rig.root_from_hand_frame(piano.hand_frame_from_plan(1, 0., 0., 0.), np.zeros(3))
    keyboard = {k['pitch']: k for k in piano.keyboard()}
    g = ContactIntervals(rig, R, keyboard)
    f, pitch, knot = 2, 71, 2
    band = piano.hitpad(pitch, f, False)
    spec, rows = proto['spec'], []
    for shift in (0., 1e-9):
        q = np.asarray(patch['coordinates'][knot], float).copy()
        q[1] += shift  # Positive keyboard-y wrist translation, no joint edits.
        actual_shift = q[1]-patch['coordinates'][knot][1]
        pad_iv = g.pad([g.s(z) for z in q], f)
        margins, occlusions = g.margins(pad_iv, pitch, band,
            spec['minimum_hold_depth'], spec['contact_tolerance'])
        _, _, P = rig.points(np.r_[q[:3], np.zeros(3), q[3:]], R)
        pad = rig.effectors(P, rig._rots)[f]
        key = keyboard[pitch]
        native_ok = bool(pad_on_key(pad, key, keyboard) and band[0] <= pad[1] <= band[1]
            and key_surface(key, pad[1], 1.)-spec['contact_tolerance'] <= pad[2]
            <= key_surface(key, pad[1], spec['minimum_hold_depth'])+1e-9)
        rows.append(dict(requested_wrist_y_shift=shift, binary64_wrist_y_shift=actual_shift,
            pad=pad.tolist(), native_contact=native_ok,
            interval_hitpad_rear_margin=[float(margins['hitpad_rear'].a), float(margins['hitpad_rear'].b)],
            interval_contact_certified=all(z.a >= 0 for z in margins.values()) and all(o for o, _ in occlusions),
            interval_contact_rejected=any(z.b < 0 for z in margins.values()) or any(i for _, i in occlusions)))
    assert rows[0]['native_contact'] and rows[0]['interval_contact_certified']
    assert not rows[1]['native_contact'] and rows[1]['interval_contact_rejected']
    assert all(digest(Path(p)) == h for p, h in hashes.items())
    report = dict(schema='piano-interval-knot-sensitivity/v1', source=str(root), knot=knot,
        source_id=16, finger=f, pitch=pitch, time=patch['times'][knot], rows=rows,
        explanation='A mathematical proxy contact certificate is not robust contact under geometry/model uncertainty.',
        input_hashes=hashes, input_hashes_unchanged=True, production_motion_changed=False,
        performance_accepted=False)
    out = Path('artifacts/realism/piano_interval_contact_20261015_final/KNOT_SENSITIVITY.json')
    with out.open('x') as stream:
        stream.write(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    run()
