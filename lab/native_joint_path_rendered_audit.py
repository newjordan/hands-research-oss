"""Audit actual independently exported Blender vertices, not merely CPU parity."""
import argparse
import json
import os
from pathlib import Path
import sys

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scipy.spatial import cKDTree
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.native_joint_path_audit import evaluate_vertices, summarize
from lab.native_joint_path_trial import publish, sha


def audit(directory):
    plan = json.loads((directory/'PROTOCOL.json').read_text())
    source_path = ROOT/plan['source']
    if sha(source_path) != plan['source_sha256']:
        raise ValueError('Frozen source changed')
    source = json.loads(source_path.read_text())
    animation_path = directory/'all_joint.anim.json'
    animation = json.loads(animation_path.read_text())
    parity_path = directory/'blender_level2.json'
    parity = json.loads(parity_path.read_text())
    if parity.get('passed') is not True or parity.get('validation') != 'complete':
        raise ValueError('Complete independent Blender topology parity required')
    native = json.loads((directory/'NATIVE_RESULT.json').read_text())
    if (Path(parity['source']).resolve() != animation_path.resolve() or
            native['treatments']['all_joint']['animation_sha256'] != sha(animation_path)):
        raise ValueError('Parity animation changed')
    skins = {side: Skin(side, scale=.7284) for side in ('L', 'R')}
    surfaces = {side: catmull_clark(len(k.vertices), k.faces, 2, limit=True) for side, k in skins.items()}
    inputs = {p.relative_to(ROOT).as_posix(): sha(p) for p in (source_path, animation_path, parity_path)}
    records = []
    for entry in parity['records']:
        path = Path(entry['data_file'])
        inputs[path.relative_to(ROOT).as_posix()] = sha(path)
        with np.load(path, allow_pickle=False) as data:
            cpu = np.concatenate([surfaces[side][0]@data[side] for side in skins])
            blender = data['blender'].copy()
        error, mapping = cKDTree(cpu).query(blender)
        if len(cpu) != len(blender) or len(np.unique(mapping)) != len(cpu) or np.max(error)*1000 > .01:
            raise ValueError('Actual Blender surface mapping is incomplete or differs by over .01mm')
        actual = np.empty_like(blender)
        actual[mapping] = blender
        offset = 0
        for side, skin in skins.items():
            count = surfaces[side][0].shape[0]
            vertices = actual[offset:offset+count]
            offset += count
            frame = animation['frames'][entry['frame']]
            row = dict(frame=entry['frame'], fraction=0., side=side, physical_time=frame['t'],
                actual_blender_vertices=True, **evaluate_vertices(source, frame, side, vertices, skin, surfaces[side]))
            records.append(row)
            print(json.dumps(dict(frame=entry['frame'], side=side, clear=row['geometry_clear'],
                intersections=row['self_intersections'], penetration_mm=row['instrument']['maximum_penetration_mm'])), flush=True)
    result = dict(schema='all-joint-actual-blender-action-audit/v1', status='reported',
        inputs=inputs, code_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in
            (Path(__file__), ROOT/'lab/native_joint_path_audit.py')},
        scope='Actual Blender level2 vertices at declared frames 30 and80, both hands',
        summary=summarize(records), records=records, continuous_time_certified=False,
        comfort_validated=False, performance_accepted=False, rig_promoted=False)
    publish(directory/'actual_blender.audit.json', result)
    print(json.dumps(result['summary']), flush=True)
    print('ACTUAL_BLENDER_SAMPLE_FAIL; PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    report = audit(args.directory.resolve())
    raise SystemExit(0 if all(r['sampled_action_clear'] for r in report['records']) else 2)
