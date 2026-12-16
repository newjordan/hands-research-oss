"""Measure actual distal-skin support from Blender parity snapshots, not pad proxies."""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scipy.spatial import cKDTree
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.skin_contacts import key_support
from blockout.piano_geometry import scene_from_animation

REFERENCE = ROOT / 'lab/references/contact_priority_20261013'
ART = ROOT / 'artifacts/realism/contact_priority_20261013'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    cases = json.loads((REFERENCE / 'experiment.json').read_text())['cases']
    skins, operators, weights = {}, {}, {}
    for side in ('L','R'):
        skin = Skin(side, scale=.7284)
        op, _ = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
        skins[side], operators[side], weights[side] = skin, op, np.asarray(op @ skin.weights)
    results = []
    for case in cases:
        for mode in ('planned','locked'):
            directory = ART/case['id']
            source = directory/f'{mode}.anim.json'
            animation = json.loads(source.read_text())
            parity_path = directory/f'{mode}.surface_parity.json'
            parity = json.loads(parity_path.read_text())
            if not parity['passed'] or parity['validation']!='complete' or parity['hand_scale']!=.7284:
                raise ValueError('Actual complete normal-size level-2 parity required')
            record = dict(case=case['id'], treatment=mode, source_sha256=sha(source),
                          parity_sha256=sha(parity_path), observations=[])
            for item in parity['records']:
                index = item['frame']; fr = animation['frames'][index]
                mesh = Path(item['data_file'])
                with np.load(mesh,allow_pickle=False) as data:
                    expected = np.concatenate([operators[s]@data[s] for s in ('L','R')])
                    actual = data['blender']
                errors, mapping = cKDTree(expected).query(actual)
                if not np.array_equal(np.sort(mapping),np.arange(len(expected))):
                    raise ValueError('Nonbijective production mesh')
                if errors.max()*1000>parity['tolerance_mm']:
                    raise ValueError('Production mesh differs')
                inverse = np.argsort(mapping); offset = 0
                scene = scene_from_animation(animation,fr,music_desk=True)
                for side in ('L','R'):
                    skin, w = skins[side], weights[side]
                    count = len(w); vertices = actual[inverse[offset:offset+count]]; offset+=count
                    h = fr['hands'][side]
                    for f,pitch in enumerate(h['assigned_keys'],1):
                        if pitch is None:
                            continue
                        column = skin.bone_index[f'finger{f}-3']
                        distal = np.flatnonzero(w[:,column]>.2)
                        if not len(distal): raise ValueError('No distal surface points')
                        measure = key_support(vertices,distal,pitch,scene)
                        record['observations'].append(dict(frame=index,absolute_time=animation['start']+fr['t'],
                            hand=side,finger=f,pitch=pitch,activation=h['activation'][f-1],
                            solved_key_depth=fr['keys'].get(str(pitch),0.),
                            original_held_notes=[i for i,n in enumerate(json.loads(source.with_suffix('.notes.json').read_text()))
                                if n[2]==pitch and n[0]+.04<=animation['start']+fr['t']<n[1]-.02],
                            distal_vertices=len(distal),**measure))
            held=[o for o in record['observations'] if o['original_held_notes']]
            record.update(assigned_observations=len(record['observations']),
                supported_assigned_observations=sum(o['supported'] for o in record['observations']),
                original_held_observations=len(held),supported_original_held_observations=sum(o['supported'] for o in held))
            results.append(record)
    report = dict(schema='contact-priority-actual-distal-skin-support/v1',status='reported',records=results,
        measurement='Actual level-2 production Blender vertices; distal finger3 weight>0.2 region. Exposed finite moving notched key top, existing 0.1mm gap and 0.01mm tolerance.',
        exclusions=['Unsampled instants','No tactile/force data','Support does not excuse other skin collisions',
                    'No positive separation/containment or continuous-time proof'],
        code_sha256={p:sha(ROOT/p) for p in ('lab/contact_priority_support.py','blockout/skin_contacts.py',
                                             'blockout/key_shapes.py','blockout/piano_geometry.py')},
        performance_accepted=False)
    output=ROOT/'lab/realism_results/contact_priority_20261013.support.json'
    with output.open('x') as f: json.dump(report,f,indent=2); f.write('\n')
    print(json.dumps([{k:r[k] for k in ('case','treatment','assigned_observations','supported_assigned_observations',
                      'original_held_observations','supported_original_held_observations')} for r in results],indent=2))


if __name__=='__main__':
    main()
