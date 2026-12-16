"""Reproduce idle-pad transport from locked finger coordinates and moving wrist.

An explanatory counterexample, not a new planner or trajectory certificate.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_velocity_preparation_trial import load_frozen


def witness(root):
    protocol = json.loads((root/'PROTOCOL.json').read_text())
    result = json.loads((root/'RESULT.json').read_text())
    patch = json.loads((root/'PATCH.json').read_text())
    graph, _ = load_frozen(Path(protocol['frozen']))
    q = np.asarray(patch['coordinates'])
    roles = tuple(map(tuple, patch['roles']))
    assigned = {f for _, f in roles}
    pads = [graph._geometry(pose)[2] for pose in q]
    witnesses = []
    for digit in range(5):
        if digit in assigned:
            continue
        ids = list(range(3+graph.rig.sl[digit], 3+graph.rig.sl[digit+1]))
        assert set(ids) <= set(result['locked_coordinates'])
        np.testing.assert_array_equal(q[:, ids], np.broadcast_to(q[0, ids], (4, len(ids))))
        points = np.array([p[digit] for p in pads])
        error = float(np.max(abs((points-points[0])-(q[:, :3]-q[0, :3]))))
        assert error < 1e-12
        anchors = []
        for k, p in enumerate(points):
            keys = []
            for pitch, key in graph.keyboard.items():
                if pad_on_key(p, key, graph.keyboard):
                    keys.append(dict(pitch=pitch,
                        half_depth_surface_minus_pad=float(key_surface(key, p[1], .5)-p[2]),
                        top_minus_pad=float(key_surface(key, p[1], 0.)-p[2])))
            anchors.append(dict(anchor=k, time=patch['times'][k], world_pad=p.tolist(), keys_under_pad=keys))
        witnesses.append(dict(digit=digit, joint_coordinates_exactly_locked=ids,
            maximum_translation_identity_error=error, anchors=anchors))
    output = dict(schema='piano-c2-idle-transport-witness/v1',
        explanation='Joint-angle locks do not lock idle pad world coordinates when the wrist translates.',
        wrist_anchor_displacements_from_first=(q[:, :3]-q[0, :3]).tolist(), idle_digits=witnesses,
        performance_accepted=False)
    (root/'IDLE_TRANSPORT_WITNESS.json').write_text(json.dumps(output, indent=2)+'\n')
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    witness(p.parse_args().root)
