"""Thumb-only static extension reduction with frozen wrist and other digits.

Uses unchanged lab axial skin, source duties/clock, finite key solids and native
bounds. Candidate lower-flex bounds are search restrictions, never anatomy edits.
A survivor is only a finite-site witness, not a naturalness or trajectory claim.
"""
import argparse
import copy
import hashlib
import json
import multiprocessing
from pathlib import Path

import numpy as np

from blockout.mesh_self import quad_self_intersections
from blockout.rig.playing_posture import audit_playing_posture
from blockout.rig.skin_contact import pose_vector
from lab import piano_phase_skin_refit as refit
from lab.piano_axial_level_curve import sha
from lab.piano_axial_skin import AxialSkin
from lab.piano_random_probe import piano
from lab.short_hand_continuous_skin_repair import surface_geometry

_STATE = None


def measure(job):
    source, index, max_nfev = _STATE
    label, lower_deg = job
    frame = copy.deepcopy(source['frames'][index])
    hand = copy.deepcopy(frame['hands']['R'])
    original_fit, original_skin = refit.least_squares, refit.Skin

    def bounded(fun, x0, *, bounds, **kw):
        lo, hi = (np.asarray(v).copy() for v in bounds)
        if len(x0) != 4:
            raise ValueError('Only thumb four-DOF search supported')
        lo[2:] = np.maximum(lo[2:], np.deg2rad(lower_deg))
        if np.any(lo >= hi):
            raise ValueError('Thumb search restrictions empty')
        return original_fit(fun, np.clip(x0, lo+1e-9, hi-1e-9), bounds=(lo, hi), **kw)

    try:
        refit.Skin, refit.least_squares = AxialSkin, bounded
        info, candidate = refit.solve_site(copy.deepcopy(source), index, 'R', max_nfev=max_nfev,
            self_rounds=2, initial_hand=copy.deepcopy(hand), free_digits=[0], free_root=False,
            guard_triangle_pitches=[70, 73, 75])
    finally:
        refit.Skin, refit.least_squares = original_skin, original_fit
    # Preserve every nonselected native and derived field bit-for-bit. Export only
    # thumb angles/FK from the solver, then independently measure this exact pose.
    changed = frame['hands']['R']
    for bone in ('finger1-1', 'finger1-2', 'finger1-3'):
        changed['angles'][bone] = candidate['angles'][bone]
    for field in ('fingers', 'pads'):
        changed[field][0] = candidate[field][0]
    skin = AxialSkin('R', scale=source['hand_scale'])
    surface, distal = surface_geometry(skin)
    vertices = surface[0]@skin.from_frame(changed)
    original_vertices = surface[0]@skin.from_frame(hand)
    if not all(np.array_equal(vertices[distal[d][0]], original_vertices[distal[d][0]])
               for d in (2, 3, 4, 5)):
        raise ValueError('A nonthumb support stencil changed')
    action = refit.evaluate(source, frame, 'R', changed, skin, surface, distal)
    frame['source_key_commands'] = copy.deepcopy(frame['keys'])
    frame['keys'] = action['actions']
    ss = quad_self_intersections(vertices, surface[1])
    required = refit.duties(source, source['start']+frame['t'], 'R')
    active = {str(p) for _, p in required}
    held = all(any(r['digit'] == f+1 and r['pitch'] == pitch and r['supported']
                   and r['depth'] >= .8 for r in action['per_digit']) for f, pitch in required)
    wrong = {k:v for k,v in action['actions'].items() if k not in active and v >= .5}
    posture = audit_playing_posture(dict(source, frames=[frame]))
    rig = piano._rig('R'); q = pose_vector(rig, changed)
    gates = dict(held_support=bool(required) and held, no_wrong_half=not wrong,
        self_clear=ss['surface_intersection_clear'], no_degenerate=ss['degenerate_triangles'] == 0,
        instrument_clear=action['achieved_scene']['triangle_box_pairs'] == 0
            and action['achieved_scene']['max_penetration_mm'] <= .01,
        native_bounds=bool(np.all(q[6:] >= rig.lo-1e-7) and np.all(q[6:] <= rig.hi+1e-7)),
        trial_lower_bounds=bool(np.all(np.isfinite(q[6:10]))
                               and np.all(q[8:10] >= np.deg2rad(lower_deg)-1e-7)),
        right_posture=not any(r['side'] == 'R' for r in posture['failures']))
    row = dict(label=label, lower_flex_degrees=lower_deg, thumb_angles_degrees=np.rad2deg(q[6:10]).tolist(),
        contacts=action, self=ss, posture=posture, gates=gates, all_static_gates=all(gates.values()),
        wrong_half=wrong, optimizer=info, nonthumb_distal_exact=True)
    print('THUMB_SITE', label, row['thumb_angles_degrees'], gates, flush=True)
    return row, frame


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--index', type=int, default=16)
    p.add_argument('--workers', type=int, default=3)
    p.add_argument('--nfev', type=int, default=80)
    p.add_argument('--case', choices=('all', 'mild', 'medium', 'nonextended'), default='all')
    a = p.parse_args()
    if not 1 <= a.workers <= 4 or a.nfev < 1:
        raise ValueError('1..4 workers, positive solve budget required')
    samples_raw = (a.directory/'samples.anim.json').read_bytes()
    report_raw = (a.directory/'RESULT.json').read_bytes()
    source, report = json.loads(samples_raw), json.loads(report_raw)
    if hashlib.sha256(samples_raw).hexdigest() != report['samples_sha256']:
        raise ValueError('Input samples changed')
    if not 0 <= a.index < len(source['frames']):
        raise ValueError('Source index out of range')
    a.out.mkdir(parents=True, exist_ok=False)
    files = [a.directory/'samples.anim.json', a.directory/'RESULT.json', Path(__file__),
        Path(refit.__file__), Path(__file__).with_name('piano_axial_skin.py')]
    inputs = {str(f.resolve()): sha(f) for f in files}
    inputs[str((a.directory/'samples.anim.json').resolve())] = hashlib.sha256(samples_raw).hexdigest()
    inputs[str((a.directory/'RESULT.json').resolve())] = hashlib.sha256(report_raw).hexdigest()
    global _STATE
    _STATE = source, a.index, a.nfev
    jobs = [('mild', [-8., -17.]), ('medium', [-5., -10.]), ('nonextended', [0., 0.])]
    jobs = [job for job in jobs if a.case == 'all' or job[0] == a.case]
    with multiprocessing.get_context('fork').Pool(a.workers) as pool:
        results = pool.map(measure, jobs)
    if inputs != {str(f.resolve()): sha(f) for f in files}:
        raise ValueError('Input changed during solve')
    for row, frame in results:
        candidate = copy.deepcopy(source)
        candidate['frames'] = [frame]
        for k in ('qa', 'validation', 'performance_accepted'):
            candidate.pop(k, None)
        candidate['lab_diagnostic'] = dict(production=False, static_only=True, source_joins_validated=False)
        (a.out/(row['label']+'.anim.json')).write_text(json.dumps(candidate))
    with (a.out/'RESULT.json').open('x') as stream:
        json.dump(dict(status='reported', rows=[r for r, _ in results], inputs=inputs,
            scope='Selected thumb-only extension-restriction trials at one pose', promoted=False,
            naturalness_accepted=False, trajectory_accepted=False), stream, indent=2)
    print('THUMB_TRIAL_REPORTED', [(r['label'], r['all_static_gates']) for r, _ in results], flush=True)


if __name__ == '__main__':
    main()
