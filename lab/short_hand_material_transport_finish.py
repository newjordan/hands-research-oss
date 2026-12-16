"""Finish the frozen transport experiment without changing its fit or tolerances.

Interrupted directories are preserved, not treated as verified checkpoints.
Only complete, source-pinned passing receipts may be reused. The final exact
reconstruction gate remains authoritative; no whole-performance promotion.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = Path('artifacts/realism')
FIT = BASE / 'short_hand_material_transport_fit_v1/FIT.json'
MOTION = BASE / 'short_hand_material_transport_motion_v1.json'
FINAL = BASE / 'short_hand_material_transport_evidence_v1/EVIDENCE.json'


@dataclass(frozen=True)
class Stage:
    name: str
    module: str
    args: tuple
    receipt: Path
    pass_key: str | None = None
    replace_incomplete_directory: bool = False
    required_status: str | None = 'reported'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_pinned(root, path):
    data = json.loads((root / path).read_text())
    pins = data.get('input_sha256')
    if not isinstance(pins, dict) or not pins:
        raise ValueError(f'Missing provenance: {path}')
    for name, expected in pins.items():
        source = (root / name).resolve()
        if not source.is_relative_to(root.resolve()):
            raise ValueError(f'Provenance escapes project: {name}')
        if digest(source) != expected:
            raise ValueError(f'Stale evidence input: {name}')
    return data


def validate_receipt(root, stage):
    data = read_pinned(root, stage.receipt)
    if stage.required_status and data.get('status') != stage.required_status:
        raise ValueError(f'Incomplete receipt: {stage.name}')
    if stage.pass_key and data.get(stage.pass_key) is not True:
        raise ValueError(f'Failed receipt: {stage.name}')
    if data.get('performance_accepted') is not False or data.get('rig_promoted') is not False:
        raise ValueError(f'Unexpected performance promotion: {stage.name}')
    return data


def run_stage(root, stage, logs):
    receipt = root / stage.receipt
    if receipt.exists():
        validate_receipt(root, stage)
        print(f'{stage.name}: REUSED_SOURCE_PINNED_RECEIPT', flush=True)
        return
    directory = receipt.parent
    if stage.replace_incomplete_directory and directory.exists():
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        archive = directory.with_name(directory.name + '.interrupted-' + stamp)
        directory.rename(archive)
        print(f'{stage.name}: PRESERVED_INTERRUPTED_FILES {archive.relative_to(root)}', flush=True)
    logs.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, HAND_SCALE='.7284', OPENBLAS_NUM_THREADS='1',
               OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    command = [sys.executable, '-u', '-m', stage.module, *map(str, stage.args)]
    log_path = logs / (stage.name + '.log')
    with log_path.open('a', encoding='utf-8') as log:
        subprocess.run(command, cwd=root, env=env, stdout=log,
                       stderr=subprocess.STDOUT, check=True)
    validate_receipt(root, stage)
    print(f'{stage.name}: SOURCE_PINNED_PASS', flush=True)


def stages(include_visual):
    result = []
    for name, lo, hi in [('a', 0, 24), ('b', 24, 48), ('c', 48, 71)]:
        folder = BASE / f'short_hand_material_transport_cpu_{name}_v1'
        result.append(Stage('cpu_' + name, 'lab.short_hand_material_transport',
                            ('--fit', FIT, '--site-range', f'{lo}:{hi}', '--out', folder),
                            folder / 'RESULT.json', 'selected_sites_pass', True))
    actual = BASE / 'short_hand_material_transport_actual_v1'
    result.append(Stage('actual', 'lab.short_hand_clearance_actual',
                        (actual, '--parity', actual / 'PARITY.json', '--animation',
                         actual / 'display.anim.json', '--out', actual / 'ACTUAL.json'),
                        actual / 'ACTUAL.json', 'actual_left_geometry_and_duties_clear'))
    if include_visual:
        folder = BASE / 'short_hand_material_transport_visual_v1'
        result.append(Stage('visual', 'lab.short_hand_material_transport_visual',
                            ('--fit', FIT, '--out', folder), folder / 'EXPORT.json',
                            replace_incomplete_directory=True, required_status=None))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--visual', action='store_true', help='Finish matched actual-Blender review exports too')
    parser.add_argument('--workers', type=int, choices=range(1, 5), default=4)
    args = parser.parse_args()
    read_pinned(ROOT, FIT)
    motion = read_pinned(ROOT, MOTION)
    if motion.get('material_jerk_reduced_on_both_grids') is not True:
        raise ValueError('Frozen motion improvement absent')
    logs = ROOT / BASE / 'short_hand_material_transport_finish_logs_v1'
    # A failed worker is not success. Keep its log and incomplete work; a later
    # invocation archives incomplete output rather than blessing partial rows.
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run_stage, ROOT, stage, logs) for stage in stages(args.visual)]
        for future in futures:
            future.result()
    final = Stage('evidence', 'lab.short_hand_material_transport_evidence',
                  ('--out', FINAL), FINAL, 'geometry_and_original_duties_at_declared_sites_pass')
    run_stage(ROOT, final, logs)
    evidence = validate_receipt(ROOT, final)
    if evidence.get('material_jerk_reduced_on_two_grids') is not True:
        raise ValueError('Exact evidence did not establish local motion improvement')
    print(json.dumps({key: evidence[key] for key in
                     ('summary', 'actual_summary', 'matched_motion', 'maximum_root_translation_mm')}), flush=True)
    print('TRANSPORT_FINISH_LOCAL_SAMPLED_PASS; NOT_PERFORMANCE_ACCEPTANCE', flush=True)


if __name__ == '__main__':
    main()
