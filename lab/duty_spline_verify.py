"""Reconcile fixed-boundary rejection evidence, NOT accept a piano performance."""
import argparse
import json
import os
from pathlib import Path
import sys
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.native_joint_path_audit import evaluate_vertices
from lab.native_joint_path_trial import publish, sha


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_boundary(folder):
    protocol = json.loads((folder/'PROTOCOL.json').read_text())
    boundary = json.loads((folder/'BOUNDARY_CHECK.json').read_text())
    result = json.loads((folder/'RESULT.json').read_text())
    source = ROOT/protocol['source']
    require(sha(source) == protocol['source_sha256'], 'Input hash mismatch')
    pairs = 1
    differences=[]
    for file, digest in protocol['code_sha256'].items():
        frozen=folder/'source_snapshot'/file
        pinned=frozen if frozen.exists() else ROOT/file
        require(sha(pinned) == digest, 'Pinned source mismatch: '+file)
        if sha(ROOT/file)!=digest:
            differences.append(dict(path=file,pinned_sha256=digest,live_sha256=sha(ROOT/file)))
        pairs += 1
    animation = json.loads(source.read_text())
    require(animation['hand_scale'] == .7284, 'Hand dimensions changed')
    skin = Skin(protocol['side'], scale=.7284)
    surface = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    endpoints = [protocol['frames'][0], protocol['frames'][-1]]
    require([r['native_index'] for r in boundary['records']] == endpoints,
            'Endpoints omitted, reordered or redrawn')
    failed = []
    checks = 0
    for index, archived in zip(endpoints, boundary['records']):
        frame = animation['frames'][index]
        vertices = np.asarray(surface[0]@skin.from_frame(frame['hands'][protocol['side']]))
        reconstructed = dict(native_index=index, **evaluate_vertices(
            animation, frame, protocol['side'], vertices, skin, surface))
        require(reconstructed == archived, 'Independent endpoint reconciliation mismatch')
        checks += 1
        if not reconstructed['geometry_clear'] or any(not d['fulfilled'] for d in reconstructed['obligations']):
            failed.append(index)
    require(failed == boundary['failed_fixed_indices'] == result['failed_fixed_indices'],
            'Fixed boundary failure list mismatch')
    require(failed and result['reason'] == 'FIXED_BOUNDARY_INFEASIBLE',
            'Expected explicit fixed-boundary rejection')
    require(result['solver_started'] is False and result['candidate_emitted'] is False,
            'Failed boundary reached optimizer or emitted candidate')
    require(result['rig_promoted'] is False, 'False promotion')
    require(not (folder/'PARAMETERS.json').exists() and
            not (folder/'candidate.native.anim.json').exists(), 'Rejected proposal leaked')
    return dict(experiment=folder.relative_to(ROOT).as_posix(),
                endpoints_reconciled=checks, hash_pairs=pairs,
                fixed_boundary_failures=failed,live_source_differences=differences,
                evidence_consistency='MATCH', playing_verdict='FIXED_BOUNDARY_INFEASIBLE',
                rig_promoted=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--output',default='BOUNDARY_EVIDENCE_v2.json')
    args = parser.parse_args()
    root = args.root.resolve()
    root.relative_to(ROOT)
    records = [verify_boundary(root/name) for name in
               ('right_total_long_v5', 'hanon12_total_v5')]
    report = dict(schema='duty-spline-boundary-evidence/v1', status='reported',
                  records=records, endpoints_reconciled=sum(r['endpoints_reconciled'] for r in records),
                  hash_pairs=sum(r['hash_pairs'] for r in records),
                  evidence_consistency='MATCH', performance_accepted=False, rig_promoted=False)
    publish(root/args.output, report)
    print('EVIDENCE_MATCH', report['endpoints_reconciled'], 'endpoints;', report['hash_pairs'],
          'hash pairs; PLAYING_FIXED_BOUNDARY_INFEASIBLE; rig_promoted=false', flush=True)


if __name__ == '__main__':
    main()
