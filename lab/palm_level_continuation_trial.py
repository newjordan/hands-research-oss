"""Use neighbouring clear level-palm seeds, preserving source roll/rate gates.

Tests initialization, not larger solver budgets or relaxed duties. Three formerly
rejected native sites only; static results are not a source-connected trajectory.
"""
import copy
import json
import multiprocessing
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab import palm_level_translation_trial as trial
from lab.native_joint_path_trial import publish, sha

OUT = trial.ROOT/'artifacts/realism/palm_level_continuation_20261014_v1'
PREVIOUS = trial.OUT
SEEDS = {64: (PREVIOUS/'site65.frame.json', 65),
         67: (trial.LEVEL/'level_bass_seeds_v1/site69.frame.json', 69),
         68: (PREVIOUS/'site70.frame.json', 70)}
STATE = None


def one(site):
    source, candidate = STATE
    seedpath, seedsite = SEEDS[site]
    trial.OUT = OUT
    trial.STATE = (source, candidate, {66: json.loads(seedpath.read_text())})
    result = trial.one(site)
    return dict(result, initialization_source_site=seedsite)


def main():
    global STATE
    OUT.mkdir(exist_ok=False)
    source = json.loads(trial.BASE.read_text())
    candidate_path = trial.LEVEL/'candidate.anim.json'
    candidate = json.loads(candidate_path.read_text())
    inputs = [trial.BASE, candidate_path, PREVIOUS/'RESULT.json',
        *[s[0] for s in SEEDS.values()], Path(__file__), Path(trial.__file__),
        trial.ROOT/'blockout/rig/skin_contact.py']
    pins = {str(p.relative_to(trial.ROOT)): sha(p) for p in inputs}
    publish(OUT/'PROTOCOL.json', dict(status='reported', sites=list(SEEDS),
        seeds={str(i): dict(path=str(p.relative_to(trial.ROOT)), site=s) for i,(p,s) in SEEDS.items()},
        input_sha256=pins, change='Only initialization: neighboring independently clear level-palm poses.',
        identical_source_neighbors_and_bounds=True, iterations=60, passes=4,
        feasibility_iterations=30, wrist_rotation_exactly_locked=True,
        original_holds=True, static_only=True, performance_accepted=False))
    (OUT/'BRIEF.md').write_text('''# Native level-palm continuation initialization
## Goal
Repair failed native64/67/68 using neighbouring clear level-palm seeds, not roll.
## Delivery/assets
Same .7284 source passage280–284s. Source native neighbors/rates and held bass44.
## Layout
Unchanged skin, piano, solids and original source duty. Static poses only.
## Timeline
Each native site independently solved. No interpolation or external join claim.
## Implementation/review
Same60 iterations,4 passes,30 feasibility evaluations and locked rotation as the
preceding translation freedom ablation. Changed initial basin only. Independent
full-skin/action audit required; actual Blender and connected path remain gates.
''')
    STATE = (source, candidate)
    with ProcessPoolExecutor(max_workers=3, mp_context=multiprocessing.get_context('fork')) as pool:
        rows = list(pool.map(one, SEEDS))
    if any(sha(trial.ROOT/p)!=h for p,h in pins.items()):
        raise ValueError('Inputs/producer changed')
    publish(OUT/'RESULT.json', dict(status='reported', rows=rows,
        independent_static_clear=sum(r['independent_static_clear'] for r in rows),
        sites=len(rows), connected_path_exported=False, performance_accepted=False))
    print('LOCKED_LEVEL_CONTINUATION_REPORTED; NOT_PLAYING_ACCEPTANCE', flush=True)


if __name__ == '__main__':
    main()
