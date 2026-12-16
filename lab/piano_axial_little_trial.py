"""Lab-only little-finger posture sweep; every other native DOF is immutable.

No axial reblend is added for digit5. Survey finite sites on an existing native
corridor, preserving its source clock/duties and testing complete L2 self/key
geometry. A survivor is not an anatomical, temporal or visual approval.
"""
import argparse
import copy
import hashlib
import json
import multiprocessing
from pathlib import Path

import numpy as np

from blockout.mesh_self import quad_self_intersections
from blockout.rig.skin_contact import pose_vector
from lab.piano_axial_skin import AxialSkin
from lab.piano_phase_skin_refit import duties, evaluate, export_hand
from lab.piano_random_probe import piano
from lab.short_hand_continuous_skin_repair import surface_geometry

_STATE = None


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def change_little(frame, rig, target_degrees):
    """Change only digit5 native angles and its two derived FK fields."""
    frame = copy.deepcopy(frame)
    hand = frame['hands']['R']
    q = pose_vector(rig, hand)
    q[22:26] = np.deg2rad(target_degrees)  # abd, MCP, PIP, DIP
    if np.any(q[6:] < rig.lo-1e-9) or np.any(q[6:] > rig.hi+1e-9):
        raise ValueError('Candidate outside existing native joint limits')
    derived = export_hand(rig, hand, q, np.asarray(hand['root']['rot']),
                          frame['body']['shoulders']['R'])
    for bone in ('finger5-1', 'finger5-2', 'finger5-3'):
        hand['angles'][bone] = derived['angles'][bone]
    for name in ('fingers', 'pads'):
        hand[name][4] = derived[name][4]
    # No root/rotation/elbow, contact assignments or other fingers reserialized.
    return frame


def measure(job):
    label, target = job
    animation, sites, skin, surface, distal, rig = _STATE
    rows = []
    for index in sites:
        original = animation['frames'][index]
        frame = change_little(original, rig, target)
        hand = frame['hands']['R']
        # Exact invariant on every other digit's evaluated support surface.
        v0 = surface[0] @ skin.from_frame(original['hands']['R'])
        v1 = surface[0] @ skin.from_frame(hand)
        invariant = all(np.array_equal(v0[distal[d][0]], v1[distal[d][0]])
                        for d in (1, 2, 3, 4))
        if not invariant:
            raise ValueError('A frozen digit support stencil moved')
        action = evaluate(animation, frame, 'R', hand, skin, surface, distal)
        ss = quad_self_intersections(v1, surface[1])
        required = duties(animation, animation['start']+frame['t'], 'R')
        held_ok = all(any(r['digit'] == f+1 and r['pitch'] == pitch
                         and r['supported'] and r['depth'] >= .8
                         for r in action['per_digit']) for f, pitch in required)
        active = {str(p) for _, p in required}
        wrong = {k:v for k,v in action['actions'].items() if k not in active and v >= .5}
        row = dict(index=index, score_time=animation['start']+frame['t'], contacts=action,
                   frozen_distal_exact=invariant, crossings=ss['unexpected_surface_intersections'],
                   degenerate=ss['degenerate_triangles'], held_ok=held_ok, wrong_half=wrong,
                   sampled_geometry_clear=bool(ss['surface_intersection_clear']
                       and ss['degenerate_triangles'] == 0 and held_ok and not wrong
                       and action['achieved_scene']['triangle_box_pairs'] == 0
                       and action['achieved_scene']['max_penetration_mm'] <= .01))
        rows.append(row)
        print('LITTLE_SITE', label, index, row['sampled_geometry_clear'],
              row['crossings'], action['achieved_scene']['triangle_box_pairs'], wrong, flush=True)
    return dict(label=label, target_deg=target, rows=rows,
                all_sampled_geometry_clear=all(r['sampled_geometry_clear'] for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--sites', default='0,8,16')
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    if not 1 <= args.workers <= 8:
        raise ValueError('1..8 workers required')
    samples = args.directory/'samples.anim.json'
    animation = json.loads(samples.read_bytes())
    report = json.loads((args.directory/'RESULT.json').read_bytes())
    if sha(samples) != report['samples_sha256']:
        raise ValueError('Input samples changed')
    sites = list(map(int, args.sites.split(',')))
    if not sites or len(set(sites)) != len(sites) or any(i < 0 or i >= len(animation['frames']) for i in sites):
        raise ValueError('Distinct in-range sites required')
    args.out.mkdir(parents=True, exist_ok=False)
    skin = AxialSkin('R', scale=animation['hand_scale'])
    if skin.lab_policy != report['skin_policy']:
        raise ValueError('Pinned skin policy differs')
    surface, distal = surface_geometry(skin)
    rig = piano._rig('R')
    global _STATE
    _STATE = animation, sites, skin, surface, distal, rig
    # Modest relaxed arches, bounded below the previously observed LBS fold
    # range. This is a proposed visual prior, NOT an anatomical dataset claim.
    jobs = [(f'a{abd}_m{mcp}_p{pip}_d{dip}', [abd, mcp, pip, dip])
            for abd in (-20., -10.)
            for mcp, pip, dip in ((0., 20., 10.), (10., 20., 10.),
                                  (0., 30., 15.), (10., 30., 15.),
                                  (20., 25., 12.))]
    with multiprocessing.get_context('fork').Pool(args.workers) as pool:
        rows = pool.map(measure, jobs)
    result = dict(status='reported', rows=rows, samples_sha256=sha(samples),
                  source_report_sha256=sha(args.directory/'RESULT.json'),
                  solver_sha256=sha(__file__), skin_policy=skin.lab_policy,
                  scope='Finite-site little-only posture sweep; no motion or naturalness admission',
                  duties_changed=False, source_clock_changed=False,
                  promoted=False, naturalness_accepted=False)
    with (args.out/'RESULT.json').open('x') as stream:
        json.dump(result, stream, indent=2)
    print('LITTLE_SURVIVORS', [(r['label'], r['target_deg']) for r in rows
                               if r['all_sampled_geometry_clear']], flush=True)


if __name__ == '__main__':
    main()
