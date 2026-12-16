"""Freeze and execute planned / unlocked-two-stage / locked-two-stage diagnostics.

Immutable raw repertoire draws and a matched code manifest precede any solving.
Generation runs in separate Python processes, never mutating global flags across
trials. Exit status is not performance acceptance; use independent report/audits.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.repertoire_challenge import freeze

REFERENCE = ROOT / 'lab/references/contact_priority_20261013'
ART = ROOT / 'artifacts/realism/contact_priority_20261013'
FLAGS = {
    'planned': ['--formation'],
    'unlocked': ['--formation', '--solved-carry', '--fixed-wrist-carry',
                 '--contact-first-carry', '--unlocked-contact-control'],
    'locked': ['--formation', '--solved-carry', '--fixed-wrist-carry', '--contact-first-carry'],
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exclusive(path, value):
    payload = json.dumps(value, indent=2) + '\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        stream.write(payload)


def freeze_experiment():
    mozart = freeze(REFERENCE / 'draw_candidate6_validation.json', 6)
    suite = freeze(REFERENCE / 'draw_candidate3_development.json', 3, split='development')
    # Keep the previously selected failing Brahms passage; no redraw or edits to
    # its old freeze. New code is separately pinned in this episode manifest.
    old_path = ROOT / 'lab/references/normal_hand_20261013/challenge_3_uncued_fixed.json'
    brahms = json.loads(old_path.read_text())
    cases = []
    for name, draw, path, reason in (
        ('brahms_regression', brahms, old_path, 'Previously inspected concrete regression; same passage'),
        ('mozart_challenge6', mozart, REFERENCE / 'draw_candidate6_validation.json', 'Next seeded validation epoch position'),
        ('development_draw3', suite, REFERENCE / 'draw_candidate3_development.json', 'Seeded development-composition draw, not a chosen favorable pose'),
    ):
        if draw['status'] != 'selected':
            raise ValueError('Retain empty draw as failure; cannot execute a replacement')
        cases.append(dict(id=name, draw=str(path.relative_to(ROOT)), draw_sha256=sha(path),
            reason=reason, song=draw['song'], start=draw['start'], seconds=draw['duration_seconds'],
            hand_scale=draw['hand_scale'], fps=draw['fps']))
    tracked = list((ROOT / 'blockout').rglob('*.py')) + list((ROOT / 'blockout/rig').glob('*.json'))
    tracked += [ROOT / 'blockout/hand_model/skeleton.json', ROOT / 'blockout/hand_model/mpfb_hands.blend',
        ROOT / 'blockout/hand_model/skin_bind.npz', ROOT / 'lab/composure_trial.py',
        Path(__file__), ROOT / 'lab/repertoire_challenge.py', ROOT / 'lab/rig_repertoire.json',
        REFERENCE / 'PROTOCOL.md']
    for case in cases:
        tracked.append(ROOT / case['song']['midi'])
        if case['song'].get('feeling'):
            tracked.append(ROOT / case['song']['feeling'])
    value = dict(schema='contact-priority-experiment/v1', status='frozen', cases=cases, treatments=FLAGS,
        input_sha256={str(p.relative_to(ROOT)): sha(p) for p in sorted(set(tracked))},
        protocol='lab/references/contact_priority_20261013/PROTOCOL.md',
        extra_primary_stage_in_unlocked_and_locked=True, no_equal_total_compute_claim=True,
        performance_accepted=False, hierarchy_promoted=False)
    exclusive(REFERENCE / 'experiment.json', value)
    print(json.dumps(value, indent=2))


def run():
    manifest = REFERENCE / 'experiment.json'
    experiment = json.loads(manifest.read_text())
    if not all(sha(ROOT / p) == h for p, h in experiment['input_sha256'].items()):
        raise ValueError('Pinned generation sources changed; freeze a new episode explicitly')
    for case in experiment['cases']:
        if sha(ROOT / case['draw']) != case['draw_sha256']:
            raise ValueError('Composition draw changed')
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    def solve(item):
        case, mode, flags = item
        directory = ART / case['id']; directory.mkdir(parents=True, exist_ok=True)
        output = directory / f'{mode}.anim.json'
        log = REFERENCE / f'{case["id"]}_{mode}_generation.log'
        if output.exists() or log.exists():
            raise ValueError('Refusing to overwrite any completed or failed trial; new identity needed')
        cmd = [sys.executable, 'lab/composure_trial.py', str(output.relative_to(ROOT)),
            '--midi', case['song']['midi'], '--start', str(case['start']), '--seconds', str(case['seconds']),
            '--hand-scale', str(case['hand_scale']), '--full-score', *flags]
        if case['song'].get('feeling'):
            cmd += ['--feeling', case['song']['feeling']]
        with log.open('x') as stream:
            stream.write(json.dumps(dict(argv=cmd, experiment_sha256=sha(manifest))) + '\n'); stream.flush()
            result = subprocess.run(cmd, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
        receipt = dict(case=case['id'], treatment=mode, exit_code=result.returncode,
            output=str(output.relative_to(ROOT)), log=str(log.relative_to(ROOT)),
            log_sha256=sha(log), performance_accepted=False)
        print(json.dumps(receipt), flush=True)
        return receipt
    # Each case's treatments run concurrently, but three CPU-bound processes
    # maximum. A failure never causes a new song/passage draw.
    tasks = [(c, m, f) for c in experiment['cases'] for m, f in experiment['treatments'].items()]
    with ThreadPoolExecutor(max_workers=3) as pool:
        receipts = list(pool.map(solve, tasks))
    unchanged = all(sha(ROOT / p) == h for p, h in experiment['input_sha256'].items())
    exclusive(REFERENCE / 'generation_receipts.json', dict(schema='contact-priority-generation-receipts/v1',
        status='reported', experiment_sha256=sha(manifest), receipts=receipts,
        code_unchanged_during_run=unchanged, performance_accepted=False))
    if not unchanged or any(r['exit_code'] for r in receipts):
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['freeze', 'run'])
    args = parser.parse_args()
    freeze_experiment() if args.action == 'freeze' else run()
