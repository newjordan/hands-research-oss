"""Independent selected-pose actual Blender right-hand self and key audit.

Pass a checked PARITY.json and completed nine-site curve audit directory.
No whole-hand, other-hand, continuous-time or naturalness admission is implied.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from blockout.skin import Skin
from blockout.rig.pose_io import require_current_hand_model, animation_hand_scale
from blockout.mesh_self import self_intersections
from blockout.piano_geometry import scene_from_animation
from lab.short_hand_continuous_skin_repair import surface_geometry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parity', type=Path)
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError('Fresh output required')
    report = json.loads(args.parity.read_text())
    if report.get('passed') is not True:
        raise ValueError('Independent parity checker must pass first')
    raw = Path(report['source']).read_bytes()
    if hashlib.sha256(raw).hexdigest() != report['source_sha256']:
        raise ValueError('Animation changed')
    animation = json.loads(raw)
    require_current_hand_model(animation)
    trial = args.audit.parent
    audit = json.loads((args.audit/'RESULT.json').read_text())
    curve_raw = (trial/'curve.json').read_bytes()
    solver_raw = (trial/'solver.py').read_bytes()
    if (hashlib.sha256(curve_raw).hexdigest() != audit['input_sha256']['curve']
            or hashlib.sha256(solver_raw).hexdigest() != audit['input_sha256']['solver']):
        raise ValueError('Pinned curve/solver differs from completed audit')
    curve_data = json.loads(curve_raw)
    spec = importlib.util.spec_from_file_location('actual_checked_curve', trial/'solver.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    curve = module.Curve(curve_data['source'], curve_data['first'], curve_data['second'])
    skin = Skin('R', scale=animation_hand_scale(animation))
    surface, _ = surface_geometry(skin)
    records = []
    for row in report['records']:
        frame = animation['frames'][row['frame']]
        sample = json.loads((args.audit/f"sample_{row['frame']:03d}.json").read_text())
        if abs(sample['score_time']-(animation['start']+frame['t'])) > 1e-8:
            raise ValueError('Audit frame time differs')
        if sample != audit['rows'][row['frame']]:
            raise ValueError('Sample differs from completed audit')
        expected = curve.frame(sample['fraction'], np.asarray(curve_data['controls']))
        if expected['hands']['R'] != frame['hands']['R']:
            raise ValueError('Rendered hand differs from pinned native curve')
        data_path = Path(row['data_file'])
        with np.load(data_path) as data:
            actual = data['blender']
            cpu = surface[0]@skin.from_frame(frame['hands']['R'])
            distances, mapping = cKDTree(actual).query(cpu)
            if distances.max() > .00001 or len(np.unique(mapping)) != len(cpu):
                raise ValueError('Right-hand mapping not bijective within .01 mm')
            reverse = np.full(len(actual), -1)
            reverse[mapping] = np.arange(len(cpu))
            triangles = reverse[data['blender_triangles']]
            triangles = triangles[np.all(triangles >= 0, axis=1)]
            vertices = actual[mapping]
            crossings = self_intersections(vertices, triangles)
            scene = scene_from_animation(animation, dict(frame, keys=sample['action']['actions']))
            hits = scene.triangle_contacts(vertices, triangles, tolerance=1e-5)
            ds, _ = scene.closest(vertices, scene.candidates(vertices))
            records.append(dict(frame=row['frame'],
                maximum_mapping_error_mm=float(distances.max()*1000),
                right_self_crossings=crossings['unexpected_surface_intersections'],
                achieved_scene_key_triangle_pairs=sum(len(h) for _, h in hits),
                maximum_penetration_mm=float(max(0., -ds.min())*1000),
                actual_sha256=hashlib.sha256(data_path.read_bytes()).hexdigest()))
    result = dict(status='reported', records=records, continuous_time_checked=False,
                  interhand_checked=False, naturalness_accepted=False, promoted=False)
    with args.out.open('x') as output:
        json.dump(result, output, indent=2)
    print('ACTUAL_SELECTED_POSES_REPORTED', json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
