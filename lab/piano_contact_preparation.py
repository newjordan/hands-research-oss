"""Reproducible lab-only held-digit/future-REST contact search.

This searches fixed source times, not an admitted song controller. Proposed rest
contact cannot count as a played note, and this command does not relax any audit.
Run piano_phase_skin_audit independently on the resulting complete animation.
"""
import argparse
import copy
import hashlib
import json
import time
from pathlib import Path

from lab.piano_phase_skin_refit import solve_site


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--seed', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--frame', type=int, default=18)
    p.add_argument('--digit', type=int, default=4, help='one-based preparing digit')
    p.add_argument('--pitch', type=int, default=76)
    p.add_argument('--max-nfev', type=int, default=160)
    p.add_argument('--rotation', action='store_true')
    p.add_argument('--preparing-digit-only', action='store_true',
                   help='freeze root and every other digit at the seed')
    p.add_argument('--free-thumb-and-root', action='store_true',
                   help='free only thumb, preparing digit and native root pose')
    p.add_argument('--triangle-guard-pitch', type=int, action='append', default=None,
                   help='exact fixed L2 distal triangle/SAT clearance, repeatable')
    p.add_argument('--mcp-max-deg', type=float, default=60.)
    p.add_argument('--pip-max-deg', type=float, default=30.)
    p.add_argument('--dip-max-deg', type=float, default=30.)
    p.add_argument('--thumb-min-y', type=float, default=.003)
    p.add_argument('--thumb-max-y', type=float, default=.030)
    p.add_argument('--prepare-min-y', type=float, default=.010)
    p.add_argument('--prepare-max-y', type=float, default=.045)
    a = p.parse_args()
    source = json.loads(a.source.read_text())
    seed = json.loads(a.seed.read_text())
    if not 1 <= a.digit <= 5 or a.max_nfev < 1:
        p.error('Digit must be 1..5 and max-nfev positive')
    if a.preparing_digit_only and a.free_thumb_and_root:
        p.error('Choose digit-only or thumb/root search, not both')
    if source['hand_scale'] != seed['hand_scale'] or source['keyboard'] != seed['keyboard']:
        raise ValueError('Seed and source must use exactly the same skin/keyboard')
    a.out.mkdir(parents=True, exist_ok=False)
    clock = time.time()
    ranges = {a.digit-1:(a.prepare_min_y,a.prepare_max_y)}
    if not a.preparing_digit_only:
        ranges[0] = (a.thumb_min_y,a.thumb_max_y)
    result, hand = solve_site(source, a.frame, 'R', initial_hand=seed['frames'][a.frame]['hands']['R'],
        max_nfev=a.max_nfev, self_rounds=2, allow_rotation=a.rotation,
        pip_max_deg=a.pip_max_deg, mcp_max_deg=a.mcp_max_deg, dip_max_deg=a.dip_max_deg,
        rest_preparations=[(a.digit-1,a.pitch)],
        contact_depth_ranges=ranges,
        free_digits=([a.digit-1] if a.preparing_digit_only else
                     [0,a.digit-1] if a.free_thumb_and_root else None),
        free_root=a.free_thumb_and_root,
        guard_triangle_pitches=a.triangle_guard_pitch)
    candidate = copy.deepcopy(source)
    candidate['frames'][a.frame]['hands']['R'] = hand
    candidate['frames'][a.frame]['body']['elbows']['R'] = hand['elbow']
    result.update(elapsed_s=time.time()-clock,
        inputs={k:dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                for k,path in [('source',a.source),('seed',a.seed)]},
        solver_sha256=hashlib.sha256(Path(__file__).with_name('piano_phase_skin_refit.py').read_bytes()).hexdigest(),
        cli={k:str(v) if isinstance(v,Path) else v for k,v in vars(a).items()},
        selected_hand_static_admission=None,
        limitation='Independent static, boundary, motion and visual gates still required')
    (a.out/'candidate.anim.json').write_text(json.dumps(candidate))
    (a.out/'RESULT.json').write_text(json.dumps(result,indent=2))
    print('CONTACT_PREPARATION_REPORTED',result['optimizer'],result['candidate']['per_digit'],flush=True)


if __name__ == '__main__':
    main()
