"""Lab-only cooperative little-finger arch on the pinned 125ms corridor.

Uses surviving finite-site little-only survey endpoints. A quintic ramp is a
proposed posture prior, not a learned human trajectory. All other native DOFs,
source duties, clock and measured axial skin policy remain unchanged.
"""
import argparse
import copy
import json
import multiprocessing
from pathlib import Path

import numpy as np
from numpy.polynomial import Polynomial

from blockout.skin import Skin, ASSET
from lab import piano_axial_level_curve as level
from lab import piano_preparation_curve as preparation
from blockout import skin as skin_module
from lab.piano_axial_little_trial import change_little
from lab.piano_preparation_curve import PHASE, extrema


class RelaxedCurve(level.LeveledCurve):
    little_first_deg = np.array([-10., 0., 20., 10.])
    little_second_deg = np.array([-10., 10., 30., 15.])

    def frame(self, u):
        if not np.isfinite(u) or not 0 <= u <= 1:
            raise ValueError('Normalized finite source time required')
        target = self.little_first_deg + PHASE(u)*(self.little_second_deg-self.little_first_deg)
        return change_little(super().frame(u), self.rig, target)

    def analytic_joints(self):
        joint, _ = self.base.polynomials(self.controls)
        for j in range(4):
            joint[8+j] = Polynomial([self.q0[j]]) + PHASE*(self.q1[j]-self.q0[j])
            joint[12+j] += PHASE*self.ring_delta[j]
            first, second = np.deg2rad([self.little_first_deg[j], self.little_second_deg[j]])
            joint[16+j] = Polynomial([first]) + PHASE*(second-first)
        result = {}
        for order, label in ((1, 'speed'), (2, 'acceleration'), (3, 'jerk')):
            result[label] = max(max(abs(x) for x in extrema(p.deriv(order)))
                                / self.duration**order for p in joint)
        bounds = np.array([extrema(p) for p in joint])
        result['joint_extrema_rad'] = bounds.tolist()
        result['max_bound_excess_rad'] = float(max(0., np.max(self.rig.lo-bounds[:, 0]),
                                                   np.max(bounds[:, 1]-self.rig.hi)))
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('trial', 'first', 'second', 'endpoint', 'survey'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--sites', type=int, default=17)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--survey-context', type=Path, required=True,
                        help='Unmodified parent samples used by the posture survey')
    args = parser.parse_args()
    if args.sites < 2 or not 1 <= args.workers <= 8:
        raise ValueError('2+ sites, 1..8 workers required')
    survey = json.loads((args.survey/'RESULT.json').read_bytes())
    for target in (RelaxedCurve.little_first_deg, RelaxedCurve.little_second_deg):
        if not any(row['all_sampled_geometry_clear'] and np.array_equal(target, row['target_deg'])
                   for row in survey['rows']):
            raise ValueError('Each endpoint must survive the independent static survey')
    curve = RelaxedCurve(args.trial, args.first, args.second, args.endpoint)
    # Matching four angles alone does not bind an endpoint geometry. Reconstruct
    # the exact parent samples that were surveyed before trusting their results.
    parent_raw = args.survey_context.read_bytes()
    parent = json.loads(parent_raw)
    if (level.sha(args.survey_context) != survey['samples_sha256']
            or parent['hand_model_id'] != curve.source['hand_model_id']
            or parent['hand_scale'] != curve.source['hand_scale']
            or survey['skin_policy'] != curve.skin_policy):
        raise ValueError('Survey model, scale, samples or skin policy differs')
    for i in {r['index'] for row in survey['rows'] for r in row['rows']}:
        u = i/(len(parent['frames'])-1)
        reconstructed = level.LeveledCurve.frame(curve, float(u))
        expected = copy.deepcopy(parent['frames'][i])
        expected['keys'] = expected.pop('source_key_commands')
        if reconstructed != expected:
            raise ValueError('Survey parent frame differs from this curve context')
    args.out.mkdir(parents=True, exist_ok=False)
    level._STATE = curve, args.sites
    with multiprocessing.get_context('fork').Pool(args.workers) as pool:
        results = pool.map(level.measure, range(args.sites))
    animation = copy.deepcopy(curve.source)
    for key in ('qa', 'validation', 'performance_accepted'):
        animation.pop(key, None)
    animation['frames'] = [frame for frame, _ in results]
    animation['fps'] = (args.sites-1)/curve.duration
    animation['lab_diagnostic'] = dict(scope='Right-hand little/middle/ring/wrist local corridor',
        production=False, source_joins_validated=False, other_hand_unvalidated=True,
        duties_unchanged=True, little_motion='quintic proposed cooperative arch, not human data')
    samples = args.out/'samples.anim.json'
    samples.write_text(json.dumps(animation))
    files = [args.trial/'curve.json', args.trial/'solver.py', args.first, args.second,
             args.endpoint/'RESULT.json', args.endpoint/'candidate.anim.json', args.survey/'RESULT.json',
             Path(__file__), Path(level.__file__), Path(__file__).with_name('piano_axial_little_trial.py'),
             Path(__file__).with_name('piano_axial_skin.py'), args.survey_context,
             Path(preparation.__file__), Path(skin_module.__file__), ASSET,
             Path(__file__).parents[1]/'blockout/hand_model/skeleton.json']
    result = dict(status='reported', rows=[row for _, row in results],
        duration_s=curve.duration, analytic=curve.analytic_joints(),
        samples_sha256=level.sha(samples), inputs={str(p.resolve()): level.sha(p) for p in files},
        skin_policy=curve.skin_policy, pivot=curve.pivot,
        little_first_deg=curve.little_first_deg.tolist(), little_second_deg=curve.little_second_deg.tolist(),
        root_dynamics_validated=False, continuous_clearance_proven=False,
        source_joins_validated=False, naturalness_accepted=False, promoted=False)
    skins = {side: Skin(side, scale=curve.source['hand_scale']) for side in 'LR'}
    ids = np.concatenate([skin.vertex_ids for skin in skins.values()])
    if not np.array_equal(np.sort(ids), np.arange(ids.size)):
        raise ValueError('Skin IDs must partition the complete exported vertex array')
    checks = []
    for i, frame in enumerate(animation['frames']):
        base = np.empty((sum(len(s.vertex_ids) for s in skins.values()), 3))
        for side, skin in skins.items():
            base[skin.vertex_ids] = skin.from_frame(frame['hands'][side])
        changed = base.copy()
        changed[skins['R'].vertex_ids] = curve.skin.from_frame(frame['hands']['R'])
        np.savez_compressed(args.out/f'BASE_f{i}.npz', original=base, corrected=changed)
        checks.append(dict(frame=i, achieved_actions=frame['keys']))
    (args.out/'RENDER_CHECKS.json').write_text(json.dumps(dict(status='reported',
        source_sha256=level.sha(samples), rows=checks)))
    result['render_checks_sha256'] = level.sha(args.out/'RENDER_CHECKS.json')
    # Publish a final measurement only after all required mesh exports succeed.
    temporary = args.out/'RESULT.json.tmp'
    temporary.write_text(json.dumps(result, indent=2))
    temporary.replace(args.out/'RESULT.json')
    print('LITTLE_CURVE_REPORTED', len(results), result['analytic'], flush=True)


if __name__ == '__main__':
    main()
