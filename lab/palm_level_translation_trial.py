"""Discriminating level-palm experiment: bounded translation, rotation LOCKED.

Compare against fixed-root native bass seeds. Original source duties, timing,
scale and key solids retained. Each result is a static pose, never a playback
splice. Independent full-skin/key-action audit remains mandatory.
"""
import copy
import json
import multiprocessing
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import restore_key_action_pose, pose_vector
from blockout.rig.playing_posture import audit_playing_posture
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from lab.skin_action_trial import original_duties, original_releases
from lab.native_joint_path_audit import evaluate_vertices
from lab.native_joint_path_trial import publish, sha
from lab.palm_inward_repair import BASE, OUT as LEVEL

OUT = ROOT / 'artifacts/realism/palm_level_translation_20261014_v1'
SITES = (64, 65, 67, 68, 70)
STATE = None


def one(site):
    source, candidate, seeds = STATE
    frame = copy.deepcopy(candidate['frames'][site])
    hand = frame['hands']['L']
    duties = original_duties(source, frame, 'L')
    if (len(duties) != 1 or (duties[0]['digit'], duties[0]['pitch']) != (5, 44)
            or original_releases(source, frame, 'L')):
        raise ValueError('Unchanged original held little-finger bass44 required')
    rig, skin = HandRig('L'), Skin('L', scale=.7284)
    surface = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    previous_hand = candidate['frames'][site-1]['hands']['L']
    following_hand = candidate['frames'][site+1]['hands']['L']
    # Same seeds as the fixed-root family: native66 static level-palm angles.
    # A rotated old mesh/pose is never used; source rotation stays the reference.
    seed = np.r_[np.zeros(6), pose_vector(rig, seeds[66]['hands']['L'])[6:]]
    def scene(depths):
        return scene_from_animation(source, dict(frame, keys={str(k):v for k,v in depths.items()}), music_desk=True)
    tick = time.monotonic()
    report, restored, depths = restore_key_action_pose(rig, skin, surface, hand,
        scene, frame['keys'], frame['body']['shoulders']['L'],
        pose_vector(rig, previous_hand), pose_vector(rig, following_hand), 1/24., [(5,44)],
        proposed_depth=.95, minimum_depth=.9, maximum_release_depth=.1,
        allow_wrist=True, allow_rotation=False, wrist_range=.012,
        max_wrist_speed=.2, max_joint_speed=12., iterations=60, passes=4,
        feasibility_iterations=30, skin_pair_mode='complete_interior', initial_seed=seed,
        previous_hand=previous_hand, following_hand=following_hand)
    publish(OUT/f'site{site}.RESTORATION.json', dict(status='reported', site=site,
        seconds=time.monotonic()-tick, restoration=report, performance_accepted=False))
    clear = False
    delta = None
    if report['accepted']:
        if not np.array_equal(restored['root']['rot'], hand['root']['rot']):
            raise ValueError('Locked wrist rotation changed')
        frame['hands']['L'] = restored
        frame['keys'] = {str(k):v for k,v in depths.items()}
        delta = (np.asarray(restored['root']['pos'])-hand['root']['pos'])*1000
        record = evaluate_vertices(source, frame, 'L', surface[0]@skin.from_frame(restored), skin, surface)
        posture = audit_playing_posture(dict(candidate, frames=[frame]))
        clear = bool(record['sampled_action_clear'] and posture['passed'])
        publish(OUT/f'site{site}.AUDIT.json', dict(status='reported', record=record,
            posture=posture, translation_mm=delta.tolist(), wrist_rotation_exact=True,
            right_hand_unchanged=frame['hands']['R']==candidate['frames'][site]['hands']['R'],
            performance_accepted=False))
        if clear:
            publish(OUT/f'site{site}.frame.json', frame)
    print('LOCKED_LEVEL_TRANSLATION', site, clear, 'seconds', round(time.monotonic()-tick,3), flush=True)
    return dict(site=site, independent_static_clear=clear,
        translation_mm=None if delta is None else delta.tolist(), static_only=True)


def main():
    global STATE
    OUT.mkdir(exist_ok=False)
    source = json.loads(BASE.read_text())
    candidate_path = LEVEL/'candidate.anim.json'
    candidate = json.loads(candidate_path.read_text())
    seed_path = LEVEL/'static_level_bass_v2/accepted_static.frame.json'
    fixed_result = LEVEL/'level_bass_seeds_v1/RESULT.json'
    paths = (BASE, candidate_path, seed_path, fixed_result, Path(__file__),
        ROOT/'blockout/rig/skin_contact.py')
    pins = {str(p.relative_to(ROOT)):sha(p) for p in paths}
    publish(OUT/'PROTOCOL.json', dict(status='reported', sites=list(SITES), input_sha256=pins,
        change='Allow <=12mm wrist translation with exported rotation exactly locked; native neighbour speed <=.2m/s.',
        joint_rate_limit_rad_s=12., dt=1/24., iterations=60, passes=4, feasibility_iterations=30,
        preserve=['original bass44 owner/duration', 'normal .7284 skeleton and skin', 'source time',
            'source root rotation', 'other hand', 'key solids', 'full skin/diagonal audit'],
        independent_key_depth_min=.9, command_agreement=.001, positive_clearance_certificate=False,
        static_only=True, connected_path_exported=False, performance_accepted=False))
    (OUT/'BRIEF.md').write_text('''# Level palm, arm translation instead of roll
## Goal
Test whether small wrist translation repairs the five native bass poses rejected
by fixed-root finger-only restoration. No outward-roll freedom.
## Delivery/assets
Native sites64,65,67,68,70 in the exact 280–284s passage, .7284 hands, 24Hz.
Static native66 level-palm angles seed every solve. Existing fixed-root control
used identical iterations/passes/feasibility budgets, source and finger-rate bound.
Translation bounds make this a freedom ablation, not a naturalness claim.
## Layout
Unchanged piano/key solids and material. No resizing, camera hiding or warping.
## Timeline
Each static native site is solved against its original neighbours. These are
NOT jointly compatible temporal coefficients and must not be spliced to playback.
## Implementation/review
Lock rotation in optimizer bounds, recompute native FK/arm circle, then check
original held bass, inferred key depth, complete self-intersection and instrument
geometry. Actual Blender and other-hand/context audits required for any seed
before trajectory work. No C2, external joins, force or performance acceptance.
''')
    STATE = (source, candidate, {66:json.loads(seed_path.read_text())})
    with ProcessPoolExecutor(max_workers=3, mp_context=multiprocessing.get_context('fork')) as pool:
        rows = list(pool.map(one, SITES))
    if any(sha(ROOT/p)!=h for p,h in pins.items()):
        raise ValueError('Producer/input changed during experiment')
    publish(OUT/'RESULT.json', dict(status='reported', rows=rows,
        independent_static_clear=sum(r['independent_static_clear'] for r in rows), sites=len(rows),
        connected_path_exported=False, performance_accepted=False,
        scope='Static freedom ablation only; independently checked CPU skin/held action and exact locked wrist rotation.'))
    print('STATIC_LEVEL_TRANSLATION_COMPLETE; NOT_PLAYING_ACCEPTANCE', flush=True)


if __name__ == '__main__':
    main()
