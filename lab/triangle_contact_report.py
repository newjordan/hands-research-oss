"""Re-audit unchanged normal-size production meshes for finite triangle support.

Vertex and triangle tests have identical gap/penetration tolerances and exposed
moving-key outlines. Both quad triangulations are measured separately; this
report is not a collision, force, trajectory or comfortable-playing certificate.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

for variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[variable] = '1'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scipy.spatial import cKDTree
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.skin_contacts import key_support, triangle_key_support
from blockout.piano_geometry import scene_from_animation

REFERENCE = ROOT / 'lab/references/contact_priority_20261013'
ART = ROOT / 'artifacts/realism/contact_priority_20261013'
OUT = ROOT / 'lab/realism_results/triangle_contact_20261013.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if OUT.exists():
        raise FileExistsError('Do not replace prior measured evidence')
    cases = json.loads((REFERENCE / 'experiment.json').read_text())['cases']
    surfaces, skins, weights = {}, {}, {}
    for side in ('L', 'R'):
        skin = Skin(side, scale=.7284)
        op, faces = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
        surfaces[side] = (op, faces)
        skins[side] = skin
        weights[side] = np.asarray(op @ skin.weights)
    records, inputs = [], {}
    began = time.monotonic()
    for case in cases:
        for mode in ('planned', 'locked'):
            directory = ART / case['id']
            source = directory / f'{mode}.anim.json'
            animation = json.loads(source.read_text())
            notes_path = source.with_suffix('.notes.json')
            notes = json.loads(notes_path.read_text())
            parity_path = directory / f'{mode}.surface_parity.json'
            parity = json.loads(parity_path.read_text())
            if (not parity['passed'] or parity['validation'] != 'complete'
                    or parity['hand_scale'] != .7284 or parity['subdivision_levels'] != 2):
                raise ValueError('Complete actual normal-size level-2 production parity required')
            for path in (source, notes_path, parity_path):
                inputs[str(path.relative_to(ROOT))] = sha(path)
            record = dict(case=case['id'], treatment=mode, observations=[])
            for item in parity['records']:
                index = item['frame']
                frame = animation['frames'][index]
                mesh = Path(item['data_file'])
                inputs[str(mesh.relative_to(ROOT))] = sha(mesh)
                with np.load(mesh, allow_pickle=False) as data:
                    expected = np.concatenate([surfaces[s][0] @ data[s] for s in ('L', 'R')])
                    actual = data['blender']
                    production_faces = data['blender_faces']
                errors, mapping = cKDTree(expected).query(actual)
                if not np.array_equal(np.sort(mapping), np.arange(len(expected))):
                    raise ValueError('Nonbijective actual production mesh')
                if errors.max() * 1000 > parity['tolerance_mm']:
                    raise ValueError('Production vertex geometry differs')
                def ordered(polygons):
                    polygons = np.sort(polygons, axis=1)
                    return polygons[np.lexsort(polygons.T[::-1])]
                offset = surfaces['L'][0].shape[0]
                combined = np.concatenate([surfaces['L'][1], surfaces['R'][1] + offset])
                if not np.array_equal(ordered(combined), ordered(mapping[production_faces])):
                    raise ValueError('Actual production face connectivity differs')
                inverse, offset = np.argsort(mapping), 0
                scene = scene_from_animation(animation, frame, music_desk=True)
                absolute = animation['start'] + frame['t']
                for side in ('L', 'R'):
                    skin, w = skins[side], weights[side]
                    count = len(w)
                    vertices = actual[inverse[offset:offset + count]]
                    offset += count
                    faces = surfaces[side][1]
                    diagonals = [np.concatenate([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]]),
                                 np.concatenate([faces[:, [1, 2, 3]], faces[:, [1, 3, 0]]])]
                    hand = frame['hands'][side]
                    for finger, pitch in enumerate(hand['assigned_keys'], 1):
                        if pitch is None:
                            continue
                        distal = np.flatnonzero(w[:, skin.bone_index[f'finger{finger}-3']] > .2)
                        vertex = key_support(vertices, distal, pitch, scene)
                        patches = [triangle_key_support(vertices, tris, distal, pitch, scene)
                                   for tris in diagonals]
                        for diag, patch in enumerate(patches):
                            if patch['supported']:
                                point = np.asarray(patch['point'])
                                tri = diagonals[diag][patch['triangle']]
                                reconstructed = np.asarray(patch['barycentric']) @ vertices[tri]
                                if np.linalg.norm(reconstructed - point) > 1e-12:
                                    raise ValueError('Barycentric witness does not lie on actual surface')
                                if not key_support(np.array([point]), [0], pitch, scene)['supported']:
                                    raise ValueError('Triangle witness violates exposed finite support policy')
                                patch['triangle_vertices'] = tri.tolist()
                                patch['pad_to_witness_mm'] = float(np.linalg.norm(point-hand['pads'][finger-1]) * 1000)
                        record['observations'].append(dict(
                            frame=index, absolute_time=absolute, hand=side, finger=finger, pitch=pitch,
                            activation=hand['activation'][finger - 1],
                            solved_key_depth=frame['keys'].get(str(pitch), 0.),
                            original_held_notes=[i for i, n in enumerate(notes)
                                                 if n[2] == pitch and n[0] + .04 <= absolute < n[1] - .02],
                            distal_vertices=int(len(distal)), vertex=vertex, diagonal_02=patches[0],
                            diagonal_13=patches[1],
                            both_diagonals_supported=all(p['supported'] for p in patches),
                            either_diagonal_supported=any(p['supported'] for p in patches)))
            observations = record['observations']
            held = [o for o in observations if o['original_held_notes']]
            depressed = [o for o in observations if o['solved_key_depth'] >= .5]
            def counts(rows):
                return dict(observations=len(rows), vertex=sum(o['vertex']['supported'] for o in rows),
                            triangle_02=sum(o['diagonal_02']['supported'] for o in rows),
                            triangle_13=sum(o['diagonal_13']['supported'] for o in rows),
                            both_diagonals=sum(o['both_diagonals_supported'] for o in rows),
                            either_diagonal=sum(o['either_diagonal_supported'] for o in rows))
            record.update(assigned=counts(observations), original_held=counts(held),
                          controller_depressed=counts(depressed))
            records.append(record)
            print(json.dumps({k: record[k] for k in ('case', 'treatment', 'assigned', 'original_held',
                                                    'controller_depressed')}), flush=True)
    code = ('lab/triangle_contact_report.py', 'blockout/skin_contacts.py',
            'blockout/piano_geometry.py', 'blockout/key_shapes.py')
    report = dict(schema='actual-distal-triangle-contact/v1', status='reported', hand_scale=.7284,
                  subdivision=2, unchanged_prior_animations=True, inputs_sha256=inputs,
                  code_sha256={p: sha(ROOT/p) for p in code}, records=records,
                  seconds=time.monotonic() - began,
                  gap_mm=.1, penetration_tolerance_mm=.01,
                  distal_policy='All three triangle vertices have distal-bone weight > 0.2',
                  both_quad_diagonals_separately_measured=True,
                  exclusions=['Contact elsewhere in mixed-influence boundary triangles', 'Force and hammer action',
                              'Collision clearance', 'Unsampled instants', 'Physiological comfort'],
                  performance_accepted=False, rig_style_promoted=False)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open('x') as stream:
        json.dump(report, stream, indent=2)
        stream.write('\n')


if __name__ == '__main__':
    main()
