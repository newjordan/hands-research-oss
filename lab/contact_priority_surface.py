"""Matched sampled production-surface audits for the frozen contact-priority study.

Audit targets are fixed before scoring: baseline and locked treatments, old
Brahms witnesses plus begin/middle/end for the new Mozart and Debussy draws.
Actual Blender triangles and independent NumPy instrument clearance are used.
No sampled result is a continuous-time/full-performance acceptance certificate.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'lab/references/contact_priority_20261013'
ART = ROOT / 'artifacts/realism/contact_priority_20261013'
PYTHON = '/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python'
FRAME_IDS = {'brahms_regression': [0, 13, 14, 32, 60, 83],
             'mozart_challenge6': [0, 42, 83], 'development_draw3': [0, 42, 83]}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(argv, log):
    with log.open('x') as stream:
        stream.write(json.dumps({'argv': argv}) + '\n'); stream.flush()
        result = subprocess.run(argv, cwd=ROOT, env={**os.environ,
            'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1'}, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f'command exit {result.returncode}; retained log {log}')


def run_one(item):
    case, treatment = item
    directory = ART / case
    animation = directory / f'{treatment}.anim.json'
    # Wait-free invocation: generation must already be complete for this case.
    if not animation.is_file():
        raise FileNotFoundError(animation)
    indices = ','.join(map(str, FRAME_IDS[case]))
    parity = directory / f'{treatment}.surface_parity.json'
    skin = directory / f'{treatment}.surface_skin.json'
    manifest = directory / f'{treatment}.surface_manifest.json'
    mesh = directory / f'{treatment}.surface_actual_mesh.json'
    prefix = f'{case}_{treatment}'
    commands = [
        (['blender', '-b', '--factory-startup', '-t', '2', '-P', 'lab/skin_parity.py', '--',
          str(animation), str(parity), '--frames', indices, '--levels', '2'], 'parity_blender'),
        ([PYTHON, 'lab/skin_parity_check.py', str(parity)], 'parity_check'),
        ([PYTHON, 'lab/skin_audit.py', str(animation), str(skin), '--frames', indices,
          '--levels', '2', '--scale', '.7284'], 'instrument'),
        ([PYTHON, 'lab/prepare_skin_mesh_audit.py', str(parity), str(manifest)], 'mesh_prepare'),
        (['blender', '-b', '--factory-startup', '-t', '2', '-P', 'lab/skin_mesh_audit.py', '--',
          str(manifest), str(mesh)], 'actual_triangles'),
    ]
    for argv, suffix in commands:
        command(argv, REF / f'{prefix}_{suffix}.log')
    data = {key: json.loads(path.read_text()) for key, path in
            [('parity', parity), ('skin', skin), ('mesh', mesh)]}
    if not data['parity']['passed'] or data['parity']['validation'] != 'complete':
        raise ValueError('Incomplete production parity cannot support a skin comparison')
    if data['mesh']['status'] != 'complete':
        raise ValueError('Incomplete actual-mesh audit')
    return {'case': case, 'treatment': treatment, 'frames': FRAME_IDS[case],
            'animation': str(animation.relative_to(ROOT)), 'animation_sha256': sha(animation),
            'reports': {key: {'source': str(path.relative_to(ROOT)), 'sha256': sha(path)} for key, path in
                        [('parity', parity), ('skin', skin), ('mesh', mesh)]},
            'parity_maximum_error_mm': max(r['maximum_error_mm'] for r in data['parity']['records']),
            'instrument': data['skin'], 'actual_triangles': data['mesh'],
            'performance_accepted': False}


def main():
    output = REF / 'surface_results.json'
    if output.exists():
        raise ValueError('Use a fresh identity, not a replacement for the measured surface results')
    records = []
    # Caller may select one finished case while other generation cases run.
    cases = sys.argv[1:] or list(FRAME_IDS)
    if not set(cases).issubset(FRAME_IDS):
        raise ValueError('Unknown frozen case')
    suffix = '_'.join(cases) if len(cases) != len(FRAME_IDS) else 'all'
    output = REF / f'surface_results_{suffix}.json'
    if output.exists():
        raise ValueError('Surface result already exists')
    with ThreadPoolExecutor(max_workers=2) as pool:
        for record in pool.map(run_one, [(c, t) for c in cases for t in ('planned', 'locked')]):
            records.append(record)
            print(json.dumps({k: record[k] for k in ('case', 'treatment', 'frames',
                             'parity_maximum_error_mm', 'performance_accepted')}), flush=True)
    result = dict(schema='contact-priority-sampled-production-surface/v1', status='reported',
                  records=records, frame_selection='Fixed before scored motion; no post-result cherry picking',
                  limits=['Sampled poses only', 'No positive volume-distance/containment gate',
                          'No continuous-time, force, full-body or comfort acceptance'],
                  performance_accepted=False)
    with output.open('x') as stream:
        json.dump(result, stream, indent=2); stream.write('\n')


if __name__ == '__main__':
    main()
