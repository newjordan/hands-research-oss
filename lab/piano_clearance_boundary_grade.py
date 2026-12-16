"""Separate frozen-neighbor and idle-clearance grades; no proposal imports.

A locally clean patch need not splice into the old candidate graph. This checks
necessary endpoint displacement bounds, not a sufficient transition certificate.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from lab.piano_c2_preparation_audit import differentiate, value
from lab.piano_velocity_preparation_trial import load_frozen


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def grade(root, samples):
    proto = json.loads((root/'PROTOCOL.json').read_text())
    patch = json.loads((root/'PATCH.json').read_text())
    graph, _ = load_frozen(Path(proto['frozen']))
    q, v, a, ts = (np.asarray(patch[k]) for k in ('coordinates', 'velocities', 'accelerations', 'times'))
    speed, acc = np.asarray(graph.limits.speed), np.asarray(graph.limits.acceleration)
    boundaries = []
    for anchor, direction in ((0, -1), (3, 1)):
        layer = next(i for i, layer in enumerate(graph.layers) if abs(layer.time-ts[anchor]) < 1e-10)
        neighbor = layer+direction
        h = abs(graph.layers[neighbor].time-ts[anchor])
        poses = np.asarray([s.q for s in graph.layers[neighbor].states])
        delta = abs(poses-q[anchor])
        # Necessary displacement with unconstrained boundary velocities.
        ratios = delta/(h*speed)
        # Stronger necessary bound: zero velocity at our patch boundary only.
        # With |v|<=V, |a|<=A, integral min(V,A*t) over the gap is this cap.
        cap = np.where(speed/acc <= h, speed*h-speed**2/(2*acc), acc*h*h/2)
        zero_ratios = delta/cap
        speed_rows, zero_rows = ratios.max(axis=1), zero_ratios.max(axis=1)
        k, z = int(speed_rows.argmin()), int(zero_rows.argmin())
        boundaries.append(dict(anchor=anchor, layer=layer, neighbor_layer=neighbor,
            duration=float(h), neighbor_candidates=len(poses),
            candidates_passing_speed_bound=int(np.sum(speed_rows <= 1.+1e-10)),
            best_speed_bound_utilization=float(speed_rows[k]), best_speed_candidate=k,
            best_speed_candidate_name=graph.layers[neighbor].states[k].name,
            best_speed_limiting_coordinate=int(ratios[k].argmax()),
            candidates_passing_zero_boundary_velocity_bound=int(np.sum(zero_rows <= 1.+1e-10)),
            best_zero_boundary_velocity_utilization=float(zero_rows[z]),
            best_zero_boundary_candidate=z,
            best_zero_boundary_limiting_coordinate=int(zero_ratios[z].argmax())))
    roles = set(f for _, f in patch['roles'])
    idle = [f for f in range(5) if f not in roles]
    idle_room, self_room, env_room = float('inf'), float('inf'), float('inf')
    minimum_at = None
    for s, h in enumerate(np.diff(ts)):
        c = np.zeros((6, q.shape[1])); c[0], c[1], c[2] = q[s], h*v[s], h*h*a[s]/2
        rhs = np.array([q[s+1]-c[0]-c[1]-c[2], h*v[s+1]-c[1]-2*c[2], h*h*a[s+1]-2*c[2]])
        c[3:] = np.linalg.solve(np.array([[1., 1., 1.], [3., 4., 5.], [6., 12., 20.]]), rhs)
        for u in np.linspace(0., 1., samples):
            rr, rp, pads, sections, clearances = graph._geometry(value(c, u))
            self_room = min(self_room, min(clearances)-graph.spec.minimum_self_clearance)
            for f in idle:
                room = pads[f, 2]-graph.piano.surface_under(pads[f, 0], pads[f, 1], 0., {})
                if room < idle_room:
                    idle_room = float(room)
                    minimum_at = dict(segment=s, fraction=float(u), digit=f)
    audit = json.loads((root/'INDEPENDENT_AUDIT.json').read_text())
    env_room = graph.spec.environment_tolerance-max(s['maximum_native_environment_residual'] for s in audit['segments'])
    out = dict(schema='piano-clearance-boundary-grade/v1', boundaries=boundaries,
        idle_digits=idle, sampled_idle_top_clearance=idle_room, minimum_idle_at=minimum_at,
        sampled_self_clearance_margin=float(self_room), sampled_environment_margin=float(env_room),
        sampled_sites=3*samples, unique_times=3*samples-2,
        local_patch_sampled_geometry_clear=audit['sampled_geometry_clear'],
        frozen_neighbor_splice_speed_rejected=any(b['candidates_passing_speed_bound'] == 0 for b in boundaries),
        interpolant_independent_speed_rejection=True,
        global_impossibility_proven=False, all_time_native_geometry_certified=False,
        grace_validated=False, performance_accepted=False,
        input_hashes={str(p): digest(p) for p in (root/'PROTOCOL.json', root/'PATCH.json', root/'INDEPENDENT_AUDIT.json', Path(__file__))})
    (root/'BOUNDARY_GRADE.json').write_text(json.dumps(out, indent=2)+'\n')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--samples', type=int, default=1025)
    args = parser.parse_args()
    if not 3 <= args.samples <= 10001:
        parser.error('Finite sample budget 3..10001 required')
    grade(args.root, args.samples)
