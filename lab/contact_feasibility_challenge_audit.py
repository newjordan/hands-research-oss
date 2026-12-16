"""Check actual Blender mesh for the unchanged random repertoire challenge.

All original source holds, including missing finger assignments and released
source keys, remain failures. Static skin support is not musical completeness.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scipy.spatial import cKDTree
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.mesh_self import quad_self_intersections
from blockout.skin_contacts import triangle_key_support
from lab.skin_audit import hand_audit, quad_triangles
from lab.contact_feasibility_trial import save, sha


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    args = p.parse_args(); root = args.directory.resolve()
    report = json.loads((root/'report.json').read_text())
    manifest = json.loads((root/'manifest.json').read_text())
    animation = json.loads((root/'diagnostic.anim.json').read_text())
    parity = json.loads((root/'production.json').read_text())
    if parity['passed'] is not True or parity['validation'] != 'complete':
        raise ValueError('Complete full-topology parity is mandatory')
    skins = {s:Skin(s,scale=.7284) for s in ('L','R')}
    surface = {s:catmull_clark(len(k.vertices),k.faces,2,limit=True) for s,k in skins.items()}
    offsets = {'L':0,'R':surface['L'][0].shape[0]}
    inputs = {str((root/f).relative_to(ROOT)):sha(root/f) for f in
              ('report.json','diagnostic.anim.json','production.json','manifest.json')}
    for name in ('source','notes','challenge'):
        inputs[manifest[name]] = manifest[name+'_sha256']
        if sha(ROOT/manifest[name]) != manifest[name+'_sha256']:
            raise AssertionError('Frozen challenge input changed')
    rows = []
    for r in report['records']:
        frame = animation['frames'][r['frame']]; side = r['side']; hand = frame['hands'][side]
        record = next(p for p in parity['records'] if p['frame']==r['frame'])
        path = Path(record['data_file']); inputs[str(path.relative_to(ROOT))] = sha(path)
        with np.load(path,allow_pickle=False) as data:
            cpu = np.concatenate([surface[s][0] @ data[s] for s in ('L','R')]); blender=data['blender']
        _, mapping = cKDTree(cpu).query(blender)
        if len(np.unique(mapping)) != len(cpu):raise ValueError('Vertex mapping must be bijective')
        mapped=np.empty_like(blender);mapped[mapping]=blender
        op,faces=surface[side];v=mapped[offsets[side]:offsets[side]+op.shape[0]]
        scene=scene_from_animation(animation,frame,music_desk=True)
        instr=hand_audit(v,quad_triangles(faces),scene);mesh=quad_self_intersections(v,faces)
        weights=np.asarray(op @ skins[side].weights)
        diagonals=[np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
                   np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
        contacts=[]
        for duty in r['before']['contacts']:
            finger=duty['finger'];pitch=duty['pitch']
            ids=np.flatnonzero(weights[:,skins[side].bone_index[f'finger{finger}-3']]>.2)
            supported=all(triangle_key_support(v,tr,ids,pitch,scene)['supported'] for tr in diagonals)
            contacts.append(dict(finger=finger,pitch=pitch,supported_both=supported,
                source_key_command=float(frame['keys'].get(str(pitch),0.)),
                original_held_notes=duty['original_held_notes']))
        original_complete=not r['before']['unassigned_original_held_notes'] and all(
            c['supported_both'] and c['source_key_command']>=.9 for c in contacts if c['original_held_notes'])
        rows.append(dict(frame=r['frame'],side=side,numerical_accepted=r['restoration']['accepted'],
            contacts=contacts,unassigned_original_held_notes=r['before']['unassigned_original_held_notes'],
            original_held_complete=original_complete,instrument=instr,
            self_intersections=mesh['unexpected_surface_intersections'],
            static_skin_clear=bool(instr['instrument_clear'] and mesh['surface_intersection_clear'])))
    result=dict(schema='piano-hard-contact-challenge-rendered/v1',status='reported',inputs=inputs,
        code_sha256=sha(Path(__file__)),records=rows,validation='complete',
        performance_accepted=False,rig_promoted=False)
    save(root/'challenge_rendered_audit.json',result)
    print(json.dumps(result,indent=2));print('CHALLENGE_MEASURED; PERFORMANCE_NOT_ACCEPTED')


if __name__=='__main__':main()
