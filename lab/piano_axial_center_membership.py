"""Read-only transported-center containment on exact saved Blender geometry.

No new section planes or origin-selection tolerance. Ray parity uses seven
predeclared deterministic directions. Open-surface parity does not establish
solid membership, which remains indeterminate. No cap is introduced. Reports nearest-surface distance and
origin-containing loops both with and without existing region filtering.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from blockout.skin import Skin
from lab.piano_axial_level_curve import sha
from lab.piano_joint_material_sections import station_frame
from lab.piano_joint_sections import section_loops
from lab.short_hand_continuous_skin_repair import surface_geometry

DIRECTIONS = np.array([[1., .231, .417], [-.316, 1., .127], [.172, -.421, 1.],
                       [-1., -.271, .613], [.431, -1., -.193], [-.193, .337, -1.],
                       [.643, .719, .269]])
DIRECTIONS /= np.linalg.norm(DIRECTIONS, axis=1)[:, None]


def point_triangle_distance(point, triangles):
    """Float64 cross-product face barycentrics or closest point on three edges."""
    triangles = np.asarray(triangles, dtype=np.float64)
    point = np.asarray(point, dtype=np.float64)
    a, b, c = triangles.transpose(1, 0, 2)
    ab, ac, ap = b-a, c-a, point-a
    n = np.cross(ab, ac)
    nsq = np.einsum('ij,ij->i', n, n)
    if np.any(nsq < 1e-24):
        raise ValueError('Degenerate measurement triangle')
    height = np.einsum('ij,ij->i', ap, n)/nsq
    projected = point-height[:, None]*n
    q = projected-a
    u = np.einsum('ij,ij->i', np.cross(q, ac), n)/nsq
    v = np.einsum('ij,ij->i', np.cross(ab, q), n)/nsq
    distance = np.where((u >= 0) & (v >= 0) & (u+v <= 1),
                        np.abs(height)*np.sqrt(nsq), np.inf)
    for x, y in ((a, b), (b, c), (c, a)):
        edge = y-x
        t = np.clip(np.einsum('ij,ij->i', point-x, edge)
                    / np.einsum('ij,ij->i', edge, edge), 0., 1.)
        distance = np.minimum(distance, np.linalg.norm(x+t[:, None]*edge-point, axis=1))
    return distance


def ray_parity(point, direction, triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    ab, ac = b-a, c-a
    p = np.cross(direction, ac)
    det = np.einsum('ij,ij->i', ab, p)
    valid = np.abs(det) > 1e-14
    inv = np.divide(1., det, out=np.zeros_like(det), where=valid)
    tvec = point-a
    u = np.einsum('ij,ij->i', tvec, p)*inv
    q = np.cross(tvec, ab)
    v = q@direction*inv
    t = np.einsum('ij,ij->i', ac, q)*inv
    near = valid & (u >= -1e-10) & (v >= -1e-10) & (u+v <= 1+1e-10) & (np.abs(t) <= 1e-8)
    if np.any(near):
        return dict(classification='indeterminate_near_origin', intersections=None, raw_parity=None)
    hit = valid & (u >= -1e-10) & (v >= -1e-10) & (u+v <= 1+1e-10) & (t > 1e-8)
    if np.any(hit & ((u < 1e-7) | (v < 1e-7) | (1-u-v < 1e-7))):
        return dict(classification='indeterminate_edge_hit', intersections=int(hit.sum()), raw_parity=None)
    return dict(classification='indeterminate_open_surface',
                raw_parity='odd' if int(hit.sum()) % 2 else 'even', intersections=int(hit.sum()))


def cyclic_face_key(face):
    face = tuple(map(int, face))
    return min(cycle[i:]+cycle[:i] for cycle in (face, face[::-1]) for i in range(len(cycle)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('render', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--frames', default='0,8,16')
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError('Fresh output required')
    samples = args.directory/'samples.anim.json'
    animation = json.loads(samples.read_bytes())
    report = json.loads((args.directory/'RESULT.json').read_bytes())
    exported = json.loads((args.render/'ACTUAL.json').read_bytes())
    if sha(samples) != report['samples_sha256'] or sha(samples) != exported['source_sha256']:
        raise ValueError('Actual exports not pinned samples')
    if exported['variant'] != 'corrected':
        raise ValueError('Corrected actual exports required')
    skins = {s: Skin(s, scale=animation['hand_scale']) for s in 'LR'}
    surfaces = {s: surface_geometry(skins[s])[0] for s in 'LR'}
    skin = skins['R']
    op, faces = surfaces['R']
    # Fixed production diagonal; repeat both triangulations, not their doubled
    # overlapping union (which would make every parity artificially even).
    split = [np.concatenate([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]]),
             np.concatenate([faces[:, [0, 1, 3]], faces[:, [1, 2, 3]]])]
    weights = op @ skin.weights
    rows = []
    from blockout import skin as skin_module
    from lab import piano_joint_material_sections as station_module, piano_joint_sections as section_module
    inputs = {str(p.resolve()): sha(p) for p in (samples, Path(__file__),
        args.directory/'RESULT.json', args.render/'ACTUAL.json', Path(skin_module.__file__),
        Path(station_module.__file__), Path(section_module.__file__))}
    for index in map(int, args.frames.split(',')):
        hand = animation['frames'][index]['hands']['R']
        with np.load(args.directory/f'BASE_f{index}.npz', allow_pickle=False) as data:
            base = data['corrected']
        inputs[str((args.directory/f'BASE_f{index}.npz').resolve())] = sha(args.directory/f'BASE_f{index}.npz')
        predicted = np.concatenate([surfaces[s][0] @ base[skins[s].vertex_ids] for s in 'LR'])
        path = args.render/f'ACTUAL_f{index}.npz'
        inputs[str(path.resolve())] = sha(path)
        with np.load(path, allow_pickle=False) as data:
            actual = data['vertices']
            actual_faces = data['faces']
        if (actual_faces.ndim != 2 or actual_faces.shape[1] != 4
                or not np.issubdtype(actual_faces.dtype, np.integer)
                or actual_faces.min() < 0 or actual_faces.max() >= len(actual)):
            raise ValueError('Actual export requires in-range integer quads')
        errors, mapping = cKDTree(predicted).query(actual)
        if len(actual) != len(predicted) or errors.max() > 1e-5 or len(np.unique(mapping)) != len(actual):
            raise ValueError('Actual correspondence failed')
        remapped = np.empty_like(actual)
        remapped[mapping] = actual
        left_count = surfaces['L'][0].shape[0]
        vertices = remapped[left_count:]
        mapped_faces = mapping[actual_faces]
        right_mask = mapped_faces >= left_count
        if np.any(right_mask.any(axis=1) & ~right_mask.all(axis=1)):
            raise ValueError('Actual export has cross-hand faces')
        right_faces = mapped_faces[right_mask.all(axis=1)]-left_count
        if Counter(map(cyclic_face_key, right_faces)) != Counter(map(cyclic_face_key, faces)):
            raise ValueError('Actual right topology mismatch')
        edges = np.sort(np.concatenate([right_faces[:, [i, (i+1)%4]] for i in range(4)]), axis=1)
        _, multiplicities = np.unique(edges, axis=0, return_counts=True)
        if np.any(multiplicities > 2):
            raise ValueError('Nonmanifold actual surface')
        boundary_edges = int(np.count_nonzero(multiplicities == 1))
        for digit in (3, 4):
            region = weights[:, [i for i, name in enumerate(skin.names)
                                  if name.startswith(f'finger{digit}-')]].sum(1) > .99
            # Exact pre-existing middle station, fixed before inspecting results.
            origin, normal, axis, _ = station_frame(skin, hand, digit, .000017,
                report['skin_policy']['width_m'], report['skin_policy']['center_m'])
            records = []
            for diagonal, tri in enumerate(split):
                geometry = vertices[tri]
                distances = point_triangle_distance(origin, geometry)
                nearest = int(np.argmin(distances))
                parity = [ray_parity(origin, direction, geometry) for direction in DIRECTIONS]
                raw = section_loops(vertices, tri, origin, normal, axis, select_origin=True)
                filtered = section_loops(vertices, tri, origin, normal, axis,
                                         select_origin=True, vertex_region=region)
                records.append(dict(diagonal=diagonal, minimum_surface_distance_mm=float(distances.min()*1000),
                    closest_triangle_digit_weight=float(weights[tri[nearest]][:, [i for i,n in enumerate(skin.names)
                        if n.startswith(f'finger{digit}-')]].sum(1).mean()),
                    rays=parity, unfiltered_section=raw, original_filtered_section=filtered))
            row = dict(frame=index, digit=digit, station_mm=.017, records=records,
                       boundary_edges=boundary_edges, membership='indeterminate_open_surface')
            rows.append(row)
            print('CENTER_MEMBERSHIP', index, digit,
                  [(r['minimum_surface_distance_mm'], [p['raw_parity'] for p in r['rays']],
                    r['unfiltered_section']['selected_origin_loops'],
                    r['original_filtered_section']['selected_origin_loops']) for r in records], flush=True)
    with args.out.open('x') as stream:
        json.dump(dict(status='reported', rows=rows, inputs=inputs,
            ray_directions=DIRECTIONS.tolist(), scope='Actual vertices under both quad diagonals, not exported Blender tessellation; open wrist prevents solid membership certification',
            no_cap_added=True, anatomical_volume_accepted=False, promoted=False), stream, indent=2)


if __name__ == '__main__':
    main()
