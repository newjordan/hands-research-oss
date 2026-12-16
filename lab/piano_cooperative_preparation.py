"""Lab-only cooperative wrist/thumb preparation, with exact endpoint identity.

Unlike the ring-only detour, translation of the wrist and compensating thumb
coordinates share obstacle avoidance. The first two C2 bump modes are deliberately
lower order than the previous three-mode ring detour. No clock, asset, assignment,
source duty, collision tolerance or production controller changes.
"""
import argparse
import hashlib
import json
import multiprocessing
import os
from pathlib import Path

import numpy as np
from numpy.polynomial import Polynomial as P
from scipy.optimize import least_squares
from scipy.sparse import vstack

from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation, triangle_box_margin
from blockout.rig.skin_contact import continuous_elbow
from blockout.rig.skin_envelope import ExposedTopEnvelope
from lab.piano_preparation_curve import Curve as RingCurve, PHASE, BUMP, extrema
from lab.short_hand_continuous_skin_repair import surface_geometry

CONTROL_SHAPE = (2, 11)
BASES = (BUMP, BUMP * P([-1., 2.]))
_RESIDUAL = None


def worker_residual(flat):
    # Installed before a Linux fork; workers own independent FK/state arrays.
    return _RESIDUAL(flat)


def norm_peak(polys):
    squared = sum((p*p for p in polys), P([0.]))
    return np.sqrt(max(0., extrema(squared)[1]))


class Curve(RingCurve):
    def coordinates(self, u, c):
        q, pos, rot = super().coordinates(u, np.zeros((3, 4)))
        delta = np.array([b(u) for b in BASES]) @ np.asarray(c).reshape(CONTROL_SHAPE)
        pos = pos + .01*delta[:3]
        q[:4] += delta[3:7]
        q[self.indices] += delta[7:]
        return q, pos, rot

    def polynomials(self, c):
        c = np.asarray(c).reshape(CONTROL_SHAPE)
        joint = [P([a])+PHASE*(b-a) for a, b in zip(self.q0, self.q1)]
        pos = [P([a])+PHASE*(b-a) for a, b in zip(self.a['wrist'], self.b['wrist'])]
        for row, basis in enumerate(BASES):
            for i in range(3): pos[i] += .01*basis*c[row, i]
            for j, i in enumerate(list(range(4))+list(self.indices)):
                joint[i] += basis*c[row, 3+j]
        return joint, pos

    def analytic(self, c):
        joint, pos = self.polynomials(c)
        out = {}
        for order, label in ((1, 'speed'), (2, 'acceleration'), (3, 'jerk')):
            out[label] = max(max(abs(x) for x in extrema(p.deriv(order)))/self.duration**order for p in joint)
        bounds = np.array([extrema(p) for p in joint])
        out['max_bound_excess_rad'] = float(max(0., np.max(self.rig.lo-bounds[:, 0]), np.max(bounds[:, 1]-self.rig.hi)))
        out['joint_extrema_rad'] = bounds.tolist()
        out['root_peak_speed_m_s'] = float(norm_peak([p.deriv() for p in pos])/self.duration)
        out['root_peak_acceleration_m_s2'] = float(norm_peak([p.deriv(2) for p in pos])/self.duration**2)
        out['root_peak_jerk_m_s3'] = float(norm_peak([p.deriv(3) for p in pos])/self.duration**3)
        out['root_peak_angular_speed_rad_s'] = float(1.875*np.linalg.norm(self.rv)/self.duration)
        out['minimum_duration_for_12_rad_s'] = float(out['speed']*self.duration/12.)
        return out


def optimize(curve, sites, nfev, jerk_weight, workers, checkpoint):
    skin = Skin('R', scale=curve.source['hand_scale'])
    surface, distal = surface_geometry(skin)
    op1, _ = catmull_clark(len(skin.vertices), skin.faces, 1, limit=True)
    ringids, ringtris = distal[4]
    thumbids = distal[1][0]
    ids = np.unique(np.r_[ringids, thumbids])
    op = vstack([op1, surface[0][ids]]).tocsr()
    weights = np.asarray(op@skin.weights)
    local = np.asarray(op@skin.weighted_local.reshape(len(skin.vertices), -1)).reshape(op.shape[0], len(skin.names), 3)
    offset = op1.shape[0]
    ringrows = offset + np.searchsorted(ids, ringids[ringtris])
    thumbrows = offset + np.searchsorted(ids, thumbids)
    scene = scene_from_animation(curve.source, dict(curve.first, keys={'69': .85}))
    envelope = ExposedTopEnvelope(scene, 69)
    boxes = scene.candidates(op@skin.from_frame(curve.a), padding=.09)
    guard = [i for i in boxes if scene.specs[i].pitch in (68, 70, 73, 74, 75, 76, 77, 78)]
    grid = np.linspace(0, 1, 65)
    active = list(range(4))+list(curve.indices)
    calls = 0

    def residual(flat):
        nonlocal calls
        c = flat.reshape(CONTROL_SHAPE)
        terms = []
        for u in sites:
            q, pos, rot = curve.coordinates(u, c)
            s = PHASE(u)
            shoulder = (1-s)*np.asarray(curve.first['body']['shoulders']['R'])+s*np.asarray(curve.second['body']['shoulders']['R'])
            elbow = continuous_elbow(shoulder, pos, curve.elbow_reference(u))
            m = skin.transforms(rot, pos, curve.rig.angles(np.r_[pos, np.zeros(3), q]), elbow)
            v = np.einsum('bij,nbj->ni', m[:, :3, :3], local)+weights@m[:, :3, 3]
            d = scene.distances(v, boxes).min(1)
            terms.append(np.maximum(.00002-d, 0.)*4000.)
            terms.append(np.array([min(0., envelope.support_slack(v[thumbrows], radius=.00008))])*20000.)
            triangles = v[ringrows]
            for box in guard:
                t = (triangles-scene.origins[box])@scene.rotations[box]
                margin = triangle_box_margin(t, scene.lower[box], scene.upper[box])
                terms.append(np.maximum(.0001-margin, 0.)*20000.)
        joints, pos = curve.polynomials(c)
        for i in active:
            low, high = extrema(joints[i])
            terms.append(np.array([max(0., curve.rig.lo[i]+1e-8-low), max(0., high-curve.rig.hi[i]+1e-8)])*10000.)
            slow, shigh = extrema(joints[i].deriv())
            terms.append(np.array([max(0., max(abs(slow), abs(shigh))/curve.duration-11.9)])*200.)
            terms.append(joints[i].deriv(3)(grid)/curve.duration**3/10000.*jerk_weight)
        terms.append(np.array([max(0., extrema(joints[14])[1]-np.deg2rad(40.))])*10000.)
        # Deliberately weak root jerk and excursion regularizers; neither is an
        # independently validated comfort threshold or an admission condition.
        terms.extend(p.deriv(3)(grid)/curve.duration**3/100.*jerk_weight for p in pos)
        terms.append(flat*.08)
        calls += 1
        if calls % 200 == 0:
            print('COOPERATIVE_RESIDUAL', calls, float(sum(t@t for t in terms)/2), flush=True)
        return np.concatenate(terms)

    def save_iterate(intermediate_result):
        content=json.dumps(dict(status='reported',controls=intermediate_result.x.reshape(CONTROL_SHAPE).tolist(),
            cost=float(intermediate_result.cost),nfev=int(intermediate_result.nfev),accepted=False))
        temporary=checkpoint.with_suffix('.tmp')
        temporary.write_text(content)
        os.replace(temporary,checkpoint)
        print('COOPERATIVE_ITERATE',intermediate_result.nfev,float(intermediate_result.cost),flush=True)

    def solve(mapper):
        function=worker_residual if mapper is not None else residual
        return least_squares(function, np.zeros(np.prod(CONTROL_SHAPE)), bounds=(-.8, .8),
            max_nfev=nfev, diff_step=1e-4, ftol=1e-7, xtol=1e-7, gtol=1e-7, verbose=1,
            callback=save_iterate,workers=mapper)

    if workers == 1: return solve(None)
    global _RESIDUAL
    _RESIDUAL=residual
    try:
        with multiprocessing.get_context('fork').Pool(workers) as pool:
            return solve(pool.map)
    finally:
        _RESIDUAL=None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('seed_trial', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--sites', type=int, default=13)
    p.add_argument('--max-nfev', type=int, default=100)
    p.add_argument('--jerk-weight', type=float, default=.08)
    p.add_argument('--workers', type=int, default=1)
    args = p.parse_args()
    if args.sites < 3 or args.max_nfev < 1 or not 1 <= args.workers <= 12 or not np.isfinite(args.jerk_weight) or args.jerk_weight < 0:
        p.error('Finite nonnegative jerk weight, positive solve budget, at least 3 sites')
    args.out.mkdir(parents=True, exist_ok=False)
    raw = (args.seed_trial/'curve.json').read_bytes()
    data = json.loads(raw)
    source_fit = json.loads((args.seed_trial/'RESULT.json').read_text())
    if hashlib.sha256(raw).hexdigest() != source_fit['curve_sha256']:
        raise ValueError('Seed curve hash differs')
    for key in ('source', 'first', 'second'):
        original = Path(source_fit['input_paths'][key]).read_bytes()
        if hashlib.sha256(original).hexdigest() != source_fit['input_sha256'][key]:
            raise ValueError('Pinned seed input changed: '+key)
        expected = json.loads(original)
        if key != 'source': expected = expected['frames'][source_fit['cli'][key+'_index']]
        if data[key] != expected:
            raise ValueError('Embedded seed input differs: '+key)
    curve = Curve(data['source'], data['first'], data['second'])
    fit = optimize(curve, np.linspace(0, 1, args.sites)[1:-1], args.max_nfev, args.jerk_weight,
                   args.workers,args.out/'ITERATE.json')
    controls = fit.x.reshape(CONTROL_SHAPE)
    data['controls'] = controls.tolist()
    blob = json.dumps(data).encode()
    paths = {k: source_fit['input_paths'][k] for k in ('source', 'first', 'second')}
    solver = Path(__file__).read_bytes()
    (args.out/'solver.py').write_bytes(solver)
    (args.out/'curve.json').write_bytes(blob)
    report = dict(status='reported', input_paths=paths,
        input_sha256={**{k: hashlib.sha256(Path(v).read_bytes()).hexdigest() for k, v in paths.items()},
                      'solver': hashlib.sha256(solver).hexdigest()},
        curve_sha256=hashlib.sha256(blob).hexdigest(), controls=controls.tolist(),
        cli={**source_fit['cli'], 'cooperative': {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()}},
        optimizer=dict(success=bool(fit.success), nfev=fit.nfev, cost=float(fit.cost)),
        analytic=curve.analytic(controls), direct_analytic=curve.analytic(np.zeros(CONTROL_SHAPE)),
        interval_s=curve.duration, continuous_clearance_proven=False, source_joins_validated=False,
        naturalness_accepted=False, promoted=False)
    (args.out/'RESULT.json').write_text(json.dumps(report, indent=2))
    print('COOPERATIVE_REPORTED', json.dumps(report), flush=True)


if __name__ == '__main__': main()
