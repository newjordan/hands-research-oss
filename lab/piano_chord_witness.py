"""Bounded all-contact witness search; failure is NOT an impossibility proof.

This changes only a separate static diagnostic. No performance poses, scores,
controller defaults, collision thresholds, hand model or site are overwritten.
"""
import json
from pathlib import Path
from scipy.optimize import least_squares

from lab.piano_random_probe import ROOT, piano, np
from blockout.rig_qa import pad_on_key, key_surface


def main():
    root = ROOT / 'artifacts/realism'
    source = json.loads((root/'contact_trace_307_strict_timing.0.anim.json').read_text())
    frame = source['frames'][12]  # 306.5 + 12/24 = 307.0
    rig = piano._rig('R')
    rotation = np.asarray(frame['hands']['R']['root']['rot'])
    keyboard = {k['pitch']: k for k in source['keyboard']}
    assignments = {0: 80, 1: 84, 4: 92}
    depth = {pitch: .8 for pitch in assignments.values()}
    target = {}
    for finger, pitch in assignments.items():
        bounds = piano.hitpad(pitch, finger, True)
        point = np.array([keyboard[pitch]['x'], np.mean(bounds), 0.])
        point[2] = key_surface(keyboard[pitch], point[1], depth[pitch])
        target[finger] = point
    pressing = [f in assignments for f in range(5)]
    keys = [assignments.get(f) for f in range(5)]
    env = piano._key_env(depth, pressing, rig=rig, pressing_keys=keys)
    lo = np.r_[[.20, -.18, -.02], rig.lo]
    hi = np.r_[[.44, .02, .13], rig.hi]

    def geometry(z):
        x = np.r_[z[:3], np.zeros(3), z[3:]]
        rr, rp, points = rig.points(x, rotation)
        rots = rig._rots
        pads = np.asarray(rig.effectors(points, rots))
        samples = [ch.samples(p, r) for ch, p, r in zip(rig.chains, points, rots)]
        return x, rr, rp, points, rots, pads, samples

    def residual(z):
        x, rr, rp, points, rots, pads, samples = geometry(z)
        contacts = np.concatenate([pads[f] - point for f, point in target.items()])
        environment = np.asarray(env(samples, rr, rp)).ravel()
        self_gap = rig._skin_clearances(rig._skin_geometry(points, rots))
        return np.r_[contacts, 5.*environment, 5.*np.maximum(0., -.0005 - self_gap),
                     .0001*(z[3:] - rig.q_rest)]

    records = []
    # Two declared initializations, fixed resource cap. Not a random sweep.
    for start_x in (.31, .34):
        initial = np.clip(np.r_[[start_x, -.055, .045], rig.q_rest], lo, hi)
        fit = least_squares(residual, initial, bounds=(lo, hi), max_nfev=100,
                            x_scale='jac', ftol=1e-8, xtol=1e-8, gtol=1e-8)
        x, rr, rp, points, rots, pads, samples = geometry(fit.x)
        environment = np.asarray(env(samples, rr, rp)).ravel()
        contacts = [dict(finger=f+1, pitch=pitch, target=target[f].tolist(), pad=pads[f].tolist(),
                        error_mm=float(1000*np.linalg.norm(pads[f]-target[f])),
                        on_key=bool(pad_on_key(pads[f], keyboard[pitch], keyboard)),
                        gap_mm=float(1000*(pads[f, 2]-key_surface(keyboard[pitch], pads[f, 1], depth[pitch]))))
                    for f, pitch in assignments.items()]
        clearance = rig._skin_clearances(rig._skin_geometry(points, rots))
        record = dict(initial_x=start_x, nfev=fit.nfev, termination=fit.message,
                      cost=float(fit.fun@fit.fun), contacts=contacts,
                      maximum_environment_residual_mm=float(1000*environment.max(initial=0)),
                      minimum_self_clearance_mm=float(1000*clearance.min()),
                      root=rp.tolist(), rotation=rr.tolist(), angles=rig.angles(x),
                      joint_bounds_pass=bool(np.all(fit.x>=lo) and np.all(fit.x<=hi)),
                      contacts_pass=all(c['on_key'] and abs(c['gap_mm'])<=2. and c['error_mm']<=3. for c in contacts),
                      all_original_local_holds_included=True,
                      arm_workspace_checked=False, exact_skin_checked=False,
                      continuity_checked=False, performance_accepted=False)
        records.append(record)
        print(json.dumps(record), flush=True)
    path = root/'piano_307_three_hold_witness.json'
    path.write_text(json.dumps(dict(status='diagnostic_only', source_time=307.,
        assignment='thumb/index/pinky for 80/84/92; original baseline uses pinky for all',
        scope='Bounded static native skeleton with same pad/collision geometry. Failure is not infeasibility proof.',
        records=records, performance_accepted=False), indent=1))


if __name__ == '__main__':
    main()
