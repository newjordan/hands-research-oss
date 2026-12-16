"""Directly audit Blender-evaluated triangles, not just CPU/Blender proximity.

Mapped actual evaluated coordinates retain Blender float rounding. Key scenes
come from unchanged serialized animation states; this is geometry, not actuation.
Both quad diagonals and mixed self-surface audit are mandatory.
"""
import argparse
import hashlib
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
from blockout.skin_contacts import triangle_key_support
from blockout.mesh_self import quad_self_intersections
from lab.skin_audit import hand_audit, quad_triangles
from lab.contact_feasibility_trial import save, sha


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    p.add_argument('--source-baseline', action='store_true',
                   help='Audit unchanged paired source, never assert candidate acceptance')
    args = p.parse_args(); directory = args.directory.resolve()
    parity_path = (directory.parent/'source_transition_production.json' if args.source_baseline
                   else directory/'production.json')
    parity = json.loads(parity_path.read_text())
    if parity['passed'] is not True or parity['validation'] != 'complete':
        raise ValueError('Independent full-topology parity is required first')
    report = json.loads((directory/'report.json').read_text())
    animation_path = ROOT/report['source'] if args.source_baseline else directory/'diagnostic.anim.json'
    animation = json.loads(animation_path.read_text())
    skins = {s: Skin(s, scale=.7284) for s in ('L','R')}
    surfaces = {s: catmull_clark(len(k.vertices), k.faces, 2, limit=True) for s,k in skins.items()}
    offsets = {'L':0, 'R':surfaces['L'][0].shape[0]}
    side = report['side']; op, faces = surfaces[side]
    weights = np.asarray(op @ skins[side].weights)
    rows = []
    inputs = {str(f.relative_to(ROOT)):sha(f) for f in
              (directory/'report.json',animation_path,parity_path)}
    for rec in parity['records']:
        index = rec['frame']; frame = animation['frames'][index]
        saved = next(r for r in report['records'] if r['frame']==index)
        path = Path(rec['data_file']); inputs[str(path.relative_to(ROOT))] = sha(path)
        with np.load(path, allow_pickle=False) as d:
            cpu = np.concatenate([surfaces[s][0] @ d[s] for s in ('L','R')])
            blender = d['blender']
        _, mapping = cKDTree(cpu).query(blender)
        if len(np.unique(mapping)) != len(cpu):
            raise ValueError('A bijective Blender vertex mapping is mandatory')
        actual = np.empty_like(blender); actual[mapping] = blender
        start = offsets[side]; actual = actual[start:start+op.shape[0]]
        scene = scene_from_animation(animation,frame,music_desk=True)
        instrument = hand_audit(actual, quad_triangles(faces), scene)
        self_mesh = quad_self_intersections(actual, faces)
        diagonals = [np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
                     np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
        contacts = []
        for event in saved['original_duties']:
            digit = event['suggested_finger']; pitch = event['pitch']
            ids = np.flatnonzero(weights[:,skins[side].bone_index[f'finger{digit}-3']]> .2)
            tests = [triangle_key_support(actual,tr,ids,pitch,scene) for tr in diagonals]
            contacts.append(dict(finger=digit,pitch=pitch,role=event['role'],
                diagonal_support=[t['supported'] for t in tests],
                supported_both=bool(all(t['supported'] for t in tests))))
        clear = instrument['instrument_clear'] and self_mesh['surface_intersection_clear']
        geometric = bool(clear and all(c['supported_both'] for c in contacts))
        if saved['accepted'] and not geometric and not args.source_baseline:
            raise AssertionError('CPU acceptance disagrees with actual rendered-mesh audit')
        row = dict(frame=index,accepted_candidate=None if args.source_baseline else saved['accepted'],
            actual_rendered_geometry_feasible=geometric,instrument=instrument,
            self_intersections=self_mesh['unexpected_surface_intersections'], contacts=contacts)
        rows.append(row); print(json.dumps(row),flush=True)
    result = dict(schema='hard-contact-actual-rendered-audit/v1',status='reported',
        code_sha256=sha(Path(__file__)),inputs=inputs,side=side,records=rows,
        source_baseline=args.source_baseline,
        validation='complete', performance_accepted=False,rig_promoted=False,
        support_band_mm=[-.01,.11],instrument_tolerance_mm=.01,
        exclusions=['force','actuation','interhand','continuous time','positive self separation','clinical comfort'])
    save(directory/('source_rendered_mesh_audit.json' if args.source_baseline else 'rendered_mesh_audit.json'),result)


if __name__=='__main__':
    main()
