"""Hash-bound actual Blender surface parity, self/key and section diagnostics.

The measured mesh is Blender's evaluated subdivision, never CPU coordinates
substituted after a nearest-neighbor match. Scope: named right-hand samples.
"""
import argparse
import hashlib
import json
import multiprocessing
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from blockout.mesh_self import quad_self_intersections
from blockout.piano_geometry import scene_from_animation
from blockout.skin import Skin
from lab.piano_joint_material_sections import station_frame
from lab.piano_joint_sections import section_loops
from lab.short_hand_continuous_skin_repair import surface_geometry

_STATE = None


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audit_actual(index):
    directory, render, animation, skins, surfaces, policy = _STATE
    basefile = directory/f'BASE_f{index}.npz'
    actualfile = render/f'ACTUAL_f{index}.npz'
    with np.load(basefile, allow_pickle=False) as data:
        base = data['corrected']
    predicted = np.concatenate([surfaces[s][0]@base[skins[s].vertex_ids] for s in 'LR'])
    with np.load(actualfile, allow_pickle=False) as data:
        actual, faces = data['vertices'], data['faces']
    if actual.shape != predicted.shape:
        raise ValueError('Actual topology vertex count differs')
    errors, mapping = cKDTree(predicted).query(actual)
    errors = np.r_[errors, cKDTree(actual).query(predicted)[0]]
    if errors.max() > .00001 or len(np.unique(mapping)) != len(predicted):
        raise ValueError('Actual surface does not map bijectively within .01 mm')
    remapped = np.empty_like(actual)
    remapped[mapping] = actual
    left_count = surfaces['L'][0].shape[0]
    right = remapped[left_count:]
    remapped_faces = mapping[faces]
    right_faces = remapped_faces[np.all(remapped_faces >= left_count, axis=1)]-left_count
    expected_faces = surfaces['R'][1]
    def face_set(fs):
        return {tuple(sorted(map(int, f))) for f in fs}
    if len(right_faces) != len(expected_faces) or face_set(right_faces) != face_set(expected_faces):
        raise ValueError('Actual evaluated right-hand quad topology differs')
    ss = quad_self_intersections(right, right_faces)
    # Use both quad diagonals, as in the CPU static geometry test.
    triangles = np.concatenate([right_faces[:, [0, 1, 2]], right_faces[:, [0, 2, 3]],
                                right_faces[:, [0, 1, 3]], right_faces[:, [1, 2, 3]]])
    frame = animation['frames'][index]
    scene = scene_from_animation(animation, frame)
    hits = scene.triangle_contacts(right, triangles, tolerance=1e-5)
    distances, _ = scene.closest(right, scene.candidates(right))
    skin = skins['R']
    op, _ = surfaces['R']
    hand = frame['hands']['R']
    neutral = json.loads(json.dumps(hand))
    neutral['angles'] = {}
    reference = op@skin.from_frame(neutral)
    section_tri = np.concatenate([right_faces[:, [0, 1, 2]], right_faces[:, [0, 2, 3]]])
    weights = op@skin.weights
    sections = []
    for digit in (3, 4):
        region = weights[:, [i for i, name in enumerate(skin.names)
                            if name.startswith(f'finger{digit}-')]].sum(1) > .99
        for station in np.linspace(-.006, .006, 13)+.000017:
            args = (digit, float(station), policy['width_m'], policy['center_m'])
            origin, normal, axis, stretch = station_frame(skin, hand, *args)
            o0, n0, a0, _ = station_frame(skin, neutral, *args)
            # Vertex-coincident cuts are inconclusive, not geometry failures
            # and not permission to silently shift the prescribed section.
            def cut_or_invalid(vertices, origin, normal, axis):
                try:
                    return section_loops(vertices, section_tri, origin, normal, axis,
                                         select_origin=True, vertex_region=region)
                except ValueError as error:
                    return dict(valid=False, area_mm2=None, error=str(error))
            rest = cut_or_invalid(reference, o0, n0, a0)
            cut = cut_or_invalid(right, origin, normal, axis)
            ratio = cut['area_mm2']/rest['area_mm2'] if cut['valid'] and rest['valid'] else None
            sections.append(dict(digit=digit, station_mm=float(station*1000),
                                 reference=rest, candidate=cut, area_ratio=ratio,
                                 axial_centerline_stretch=stretch,
                                 stretch_adjusted_ratio=ratio*stretch if ratio is not None else None))
    row = dict(index=index, maximum_parity_error_mm=float(errors.max()*1000),
               mapping_bijective=True, actual_quad_topology_matches=True,
               actual_self=ss, actual_key_triangle_pairs=sum(len(h) for _, h in hits),
               actual_max_penetration_mm=float(max(0., -distances.min())*1000),
               sections=sections, actual_sha256=sha(actualfile), base_sha256=sha(basefile))
    print('AXIAL_ACTUAL_SITE', index, 'self', ss['unexpected_surface_intersections'],
          'keys', row['actual_key_triangle_pairs'], 'parity_mm', row['maximum_parity_error_mm'],
          'sections_valid', sum(r['area_ratio'] is not None for r in sections), flush=True)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('render', type=Path)
    parser.add_argument('--frames', default='0,16,32')
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    indices = [int(i) for i in args.frames.split(',')]
    if (args.out.exists() or not indices or len(set(indices)) != len(indices)
            or not 1 <= args.workers <= 8):
        raise ValueError('Fresh output, distinct nonempty frame list and 1..8 workers required')
    samples = args.directory/'samples.anim.json'
    animation = json.loads(samples.read_bytes())
    report = json.loads((args.directory/'RESULT.json').read_bytes())
    exports = json.loads((args.render/'ACTUAL.json').read_bytes())
    if sha(samples) != report['samples_sha256'] or exports['source_sha256'] != sha(samples):
        raise ValueError('Actual exports are not the pinned samples')
    available = {r['frame'] for r in exports['records']}
    if exports['variant'] != 'corrected' or not set(indices) <= available:
        raise ValueError('Missing corrected actual samples')
    skins = {s: Skin(s, scale=animation['hand_scale']) for s in 'LR'}
    surfaces = {s: surface_geometry(sk)[0] for s, sk in skins.items()}
    global _STATE
    _STATE = args.directory, args.render, animation, skins, surfaces, report['skin_policy']
    with multiprocessing.get_context('fork').Pool(args.workers) as pool:
        rows = pool.map(audit_actual, indices)
    result = dict(status='reported', rows=rows, samples_sha256=sha(samples),
                  audit_sha256=sha(__file__),
                  actual_selected_geometry_clear=all(r['actual_self']['surface_intersection_clear']
                       and r['actual_self']['degenerate_triangles'] == 0
                       and r['actual_key_triangle_pairs'] == 0
                       and r['actual_max_penetration_mm'] <= .01 for r in rows),
                  scope='Actual Blender right-hand selected poses. Sections are shape proxies, not tissue volume.',
                  continuous_clearance_proven=False, naturalness_accepted=False, promoted=False)
    with args.out.open('x') as stream:
        json.dump(result, stream, indent=2)
    print('AXIAL_ACTUAL', result['actual_selected_geometry_clear'], flush=True)


if __name__ == '__main__':
    main()
