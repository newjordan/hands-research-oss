"""Falsify a thumb bend-redistribution ramp on the unchanged 125ms corridor.

Only adds PHASE(u) times the saved thumb-only endpoint delta. No wrist pivot
readjustment or moving support witnesses. Finite-site audit, not continuous proof.
"""
import argparse
import copy
import json
import multiprocessing
from pathlib import Path

import numpy as np

from blockout.rig.skin_contact import pose_vector
from blockout.skin import Skin
from lab import piano_axial_level_curve as level
from lab.piano_axial_little_curve import RelaxedCurve
from lab.piano_phase_skin_refit import export_hand
from lab.piano_preparation_curve import PHASE


class ThumbCurve(RelaxedCurve):
    def __init__(self, *args, thumb):
        super().__init__(*args)
        end = super().frame(1.)['hands']['R']
        target = json.loads(thumb.read_bytes())['frames'][0]['hands']['R']
        self.thumb_delta = pose_vector(self.rig, target)[6:10]-pose_vector(self.rig, end)[6:10]
        if end['root'] != target['root'] or end['elbow'] != target['elbow']:
            raise ValueError('Thumb endpoint must preserve root and elbow')
        if any(end['angles'][k] != target['angles'][k] for k in end['angles'] if not k.startswith('finger1-')):
            raise ValueError('Thumb endpoint changed another digit')

    def frame(self, u):
        frame = super().frame(u)
        before = frame['hands']['R']
        q = pose_vector(self.rig, before)
        q[6:10] += PHASE(u)*self.thumb_delta
        changed = export_hand(self.rig, before, q, np.asarray(before['root']['rot']),
                              frame['body']['shoulders']['R'])
        # Only thumb serialized fields enter the actual measurement/export.
        for bone in ('finger1-1', 'finger1-2', 'finger1-3'):
            before['angles'][bone] = changed['angles'][bone]
        for field in ('fingers', 'pads'):
            before[field][0] = changed[field][0]
        return frame


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('trial', 'first', 'second', 'endpoint', 'thumb'):
        p.add_argument(name, type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--sites', type=int, default=17)
    p.add_argument('--workers', type=int, default=6)
    a = p.parse_args()
    if a.sites < 2 or not 1 <= a.workers <= 8:
        raise ValueError('2+ sites and 1..8 workers required')
    files = [a.trial/'curve.json', a.trial/'solver.py', a.first, a.second,
             a.endpoint/'RESULT.json', a.endpoint/'candidate.anim.json', a.thumb,
             Path(__file__), Path(level.__file__), Path(__file__).with_name('piano_axial_little_curve.py'),
             Path(__file__).with_name('piano_axial_skin.py'), Path(__file__).with_name('piano_preparation_curve.py')]
    inputs = {str(f.resolve()): level.sha(f) for f in files}
    curve = ThumbCurve(a.trial, a.first, a.second, a.endpoint, thumb=a.thumb)
    a.out.mkdir(parents=True, exist_ok=False)
    level._STATE = curve, a.sites
    with multiprocessing.get_context('fork').Pool(a.workers) as pool:
        results = pool.map(level.measure, range(a.sites))
    animation = copy.deepcopy(curve.source)
    for k in ('qa', 'validation', 'performance_accepted'):
        animation.pop(k, None)
    animation['frames'] = [f for f, _ in results]
    animation['fps'] = (a.sites-1)/curve.duration
    animation['lab_diagnostic'] = dict(production=False, source_joins_validated=False,
        thumb_motion='quintic delta ramp, finite sites only', other_hand_unvalidated=True)
    samples = a.out/'samples.anim.json'
    samples.write_text(json.dumps(animation, allow_nan=False))
    skins = {s: Skin(s, scale=animation['hand_scale']) for s in 'LR'}
    checks = []
    for i, frame in enumerate(animation['frames']):
        base = np.empty((sum(len(s.vertex_ids) for s in skins.values()), 3))
        for side, skin in skins.items():
            base[skin.vertex_ids] = skin.from_frame(frame['hands'][side])
        changed = base.copy()
        changed[skins['R'].vertex_ids] = curve.skin.from_frame(frame['hands']['R'])
        np.savez_compressed(a.out/f'BASE_f{i}.npz', original=base, corrected=changed)
        checks.append(dict(frame=i, achieved_actions=frame['keys']))
    (a.out/'RENDER_CHECKS.json').write_text(json.dumps(dict(status='reported',
        source_sha256=level.sha(samples), rows=checks), allow_nan=False))
    if inputs != {str(f.resolve()): level.sha(f) for f in files}:
        raise ValueError('Inputs changed during measurement')
    report = dict(status='reported', rows=[r for _, r in results], inputs=inputs,
        samples_sha256=level.sha(samples), skin_policy=curve.skin_policy,
        duration_s=curve.duration, thumb_delta_degrees=np.rad2deg(curve.thumb_delta).tolist(),
        scope='Finite-site proposed thumb redistribution ramp; no analytic joint or root dynamics certificate',
        continuous_clearance_proven=False, source_joins_validated=False,
        dynamics_validated=False, naturalness_accepted=False, promoted=False)
    with (a.out/'RESULT.json').open('x') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print('THUMB_CURVE_REPORTED', len(results), flush=True)


if __name__ == '__main__':
    main()
