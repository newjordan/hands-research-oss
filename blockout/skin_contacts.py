"""Independent support measurements on the rendered distal finger surface.

These are geometric contact tolerances, not force or hammer-action simulation.
Collision clearance is a separate mandatory gate: finding a point at the top
does not excuse another part of the finger passing through the instrument.
"""
import numpy as np


def _clip_patch(polygon, normal, bound):
    """Clip xyz+barycentric rows to a halfspace, preserving surface witnesses."""
    if not len(polygon):
        return polygon
    result = []
    previous = polygon[-1]
    d_previous = previous[:3] @ normal - bound
    for current in polygon:
        d_current = current[:3] @ normal - bound
        if (d_current <= 0.) != (d_previous <= 0.):
            fraction = d_previous / (d_previous - d_current)
            result.append(previous + fraction * (current - previous))
        if d_current <= 0.:
            result.append(current)
        previous, d_previous = current, d_current
    return np.asarray(result, float).reshape(-1, 6)


def _convex_outline(points):
    """Counterclockwise hull of projected solid corners (no sampled rays)."""
    points = sorted(set(map(tuple, np.asarray(points, float))))
    if len(points) < 3:
        return np.empty((0, 2))
    def half(sequence):
        out = []
        for point in sequence:
            while len(out) >= 2:
                a, b = np.asarray(out[-2]), np.asarray(out[-1])
                u, v = b - a, np.asarray(point) - b
                if u[0] * v[1] - u[1] * v[0] > 0.:
                    break
                out.pop()
            out.append(point)
        return out
    return np.asarray(half(points)[:-1] + half(points[::-1])[:-1])


def _black_shadows(scene, box, tolerance):
    """Exact convex shadows along the assigned top's normal, above its plane."""
    corners = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    edges = [(a, b) for a in range(8) for b in range(a + 1, 8)
             if np.count_nonzero(corners[a] != corners[b]) == 1]
    shadows = []
    for other, spec in enumerate(scene.specs):
        if spec.material != 'black':
            continue
        local = scene.lower[other] + corners * (scene.upper[other] - scene.lower[other])
        world = local @ scene.rotations[other].T + scene.origins[other]
        projected = (world - scene.origins[box]) @ scene.rotations[box]
        height = projected[:, 2] - scene.upper[box, 2] - tolerance
        points = list(projected[height > 0., :2])
        for a, b in edges:
            if (height[a] > 0.) != (height[b] > 0.):
                fraction = height[a] / (height[a] - height[b])
                points.append((projected[a] + fraction * (projected[b] - projected[a]))[:2])
        if len(points) >= 3:
            outline = _convex_outline(points)
            if len(outline) >= 3:
                shadows.append(outline)
    return shadows


def _subtract_shadow(polygon, outline):
    """Partition a patch into pieces outside a convex blocking shadow."""
    outside = []
    remainder = polygon
    for start, end in zip(outline, np.roll(outline, -1, axis=0)):
        edge = end - start
        normal = np.array([edge[1], -edge[0], 0.])
        bound = normal[:2] @ start
        # Inside is n.p <= b. Strictly outside witnesses exclude the silhouette
        # boundary, which is blocked too; no tolerance widens the exposed top.
        piece = _clip_patch(remainder, -normal, -bound)
        if len(piece) and np.any(piece[:, :3] @ normal > bound + 1e-15):
            outside.append(piece)
        remainder = _clip_patch(remainder, normal, bound)
        if not len(remainder):
            break
    return outside


def triangle_key_support(vertices, triangles, distal_indices, pitch, scene,
                         contact_gap=.0001, tolerance=1e-5, depth_range=None):
    """Find a finite exposed distal *surface* patch, including triangle interiors.

    Only triangles whose three vertices are in the declared distal region are
    included. The clipped patch must intersect the same top-gap band used by
    ``key_support``. A barycentric witness is returned; penetration elsewhere,
    forces and contact between sampled frames are deliberately NOT accepted.
    """
    if (not np.isfinite(contact_gap) or contact_gap < 0
            or not np.isfinite(tolerance) or tolerance < 0):
        raise ValueError('Contact tolerances must be finite and nonnegative')
    vertices = np.asarray(vertices, float)
    triangles = np.asarray(triangles)
    distal = np.asarray(distal_indices)
    if vertices.ndim != 2 or vertices.shape[1] != 3 or not np.isfinite(vertices).all():
        raise ValueError('Skin positions must be finite Nx3 coordinates')
    if (triangles.ndim != 2 or triangles.shape[1] != 3
            or not np.issubdtype(triangles.dtype, np.integer)
            or np.any(triangles < 0) or np.any(triangles >= len(vertices))):
        raise ValueError('Triangles must contain valid integer vertex indices')
    if (distal.ndim != 1 or (len(distal) and not np.issubdtype(distal.dtype, np.integer))
            or np.any(distal < 0) or np.any(distal >= len(vertices))):
        raise ValueError('Distal region must contain valid integer vertex indices')
    if depth_range is not None:
        depth_range = np.asarray(depth_range, float)
        if (depth_range.shape != (2,) or not np.isfinite(depth_range).all()
                or depth_range[0] >= depth_range[1]):
            raise ValueError('Contact depth range must be two finite increasing world-Y bounds')
    eligible = np.flatnonzero(np.isin(triangles, distal).all(axis=1))
    empty = dict(supported=False, triangle=None, barycentric=None, point=None,
                 top_gap_mm=None, box=None, eligible_triangles=int(len(eligible)))
    boxes = [i for i, spec in enumerate(scene.specs) if spec.pitch == int(pitch)]
    for box in boxes:
        shadows = _black_shadows(scene, box, tolerance) if scene.specs[box].material == 'white' else []
        local = (vertices - scene.origins[box]) @ scene.rotations[box]
        for index in eligible:
            patch = np.column_stack([local[triangles[index]], np.eye(3)])
            for axis in (0, 1):
                normal = np.eye(3)[axis]
                patch = _clip_patch(patch, normal, scene.upper[box, axis])
                patch = _clip_patch(patch, -normal, -scene.lower[box, axis])
            patch = _clip_patch(patch, np.array([0., 0., 1.]), scene.upper[box, 2] + contact_gap + tolerance)
            patch = _clip_patch(patch, np.array([0., 0., -1.]), -scene.upper[box, 2] + tolerance)
            pieces = [patch] if len(patch) else []
            if depth_range is not None:
                axis = scene.rotations[box][1]
                origin_y = scene.origins[box, 1]
                patch = _clip_patch(patch, axis, depth_range[1] - origin_y)
                patch = _clip_patch(patch, -axis, origin_y - depth_range[0])
                pieces = [patch] if len(patch) else []
            for shadow in shadows:
                pieces = [piece for part in pieces for piece in _subtract_shadow(part, shadow)]
            if pieces:
                witness = pieces[0].mean(axis=0)
                world = witness[:3] @ scene.rotations[box].T + scene.origins[box]
                return dict(supported=True, triangle=int(index), barycentric=witness[3:].tolist(),
                            point=world.tolist(), top_gap_mm=float((witness[2]-scene.upper[box, 2])*1000.),
                            box=scene.specs[box].name, eligible_triangles=int(len(eligible)))
    return empty


class KeyTop:
    """Finite connected key-top union; internal head/stem seams are not edges.

    Signed distance is in the moving key's top plane, with positive values
    inside the physical outline. This does not establish exposed support or
    skin/instrument clearance; those remain independent requirements.
    """
    def __init__(self, scene, pitch):
        from .key_shapes import key_outline
        ids = [i for i, spec in enumerate(scene.specs) if spec.pitch == int(pitch)]
        if not 1 <= len(ids) <= 2:
            raise ValueError('A finite single-head or connected head/stem key is required')
        first = ids[0]
        self.origin, self.rotation = scene.origins[first], scene.rotations[first]
        self.lower, self.upper = scene.lower[ids, :2], scene.upper[ids, :2]
        if (not np.allclose(scene.origins[ids], self.origin, atol=1e-12, rtol=0.)
                or not np.allclose(scene.rotations[ids], self.rotation, atol=1e-12, rtol=0.)
                or not np.allclose(scene.upper[ids, 2], scene.upper[first, 2], atol=1e-12, rtol=0.)):
            raise ValueError('Key components must share one moving top plane')
        if len(ids) == 2:
            head, stem = (scene.specs[i] for i in ids)
            if (abs(head.upper[1] - stem.lower[1]) > 1e-12
                    or stem.lower[0] < head.lower[0] or stem.upper[0] > head.upper[0]):
                raise ValueError('Unsupported disconnected key components')
        polygon = key_outline([scene.specs[i] for i in ids]) - self.origin[:2]
        self.starts, self.edges = polygon, np.roll(polygon, -1, axis=0) - polygon
        self.squared_length = np.einsum('ij,ij->i', self.edges, self.edges)
        if np.any(self.squared_length <= 0):
            raise ValueError('Physical key boundary must have nonzero edges')

    def margin(self, point):
        point = np.asarray(point, float)
        if point.shape != (3,) or not np.isfinite(point).all():
            raise ValueError('A finite world point is required')
        local = ((point - self.origin) @ self.rotation)[:2]
        inside = bool(np.any(np.all((local >= self.lower) & (local <= self.upper), axis=1)))
        delta = local - self.starts
        fraction = np.clip(np.einsum('ij,ij->i', delta, self.edges) / self.squared_length, 0., 1.)
        distance = float(np.linalg.norm(delta - fraction[:, None] * self.edges, axis=1).min())
        return distance if inside else -distance


def key_support(vertices, distal_indices, pitch, scene, contact_gap=.0001, tolerance=1e-5):
    """Find actual distal skin near the exposed, moving top of an assigned key.

    A black solid blocks the white top where a ray along the white key's normal
    crosses it. All transforms use the actual hinged geometry. Skin below the
    key's underside or outside its finite footprint cannot count as support.
    """
    if (not np.isfinite(contact_gap) or contact_gap < 0
            or not np.isfinite(tolerance) or tolerance < 0):
        raise ValueError('Contact tolerances must be finite and nonnegative')
    points = np.asarray(vertices, float)[np.asarray(distal_indices, int)]
    if not np.isfinite(points).all():
        raise ValueError('Skin positions must be finite')
    boxes = [i for i, spec in enumerate(scene.specs) if spec.pitch == int(pitch)]
    best = None
    for box in boxes:
        local = (points - scene.origins[box]) @ scene.rotations[box]
        inside = np.all((local[:, :2] >= scene.lower[box, :2])
                        & (local[:, :2] <= scene.upper[box, :2]), axis=1)
        ids = np.flatnonzero(inside)
        if not len(ids):
            continue
        if scene.specs[box].material == 'white':
            top = local[ids].copy()
            top[:, 2] = scene.upper[box, 2]
            world = top @ scene.rotations[box].T + scene.origins[box]
            normal = scene.rotations[box][:, 2]
            exposed = np.ones(len(ids), bool)
            for other, spec in enumerate(scene.specs):
                if spec.material != 'black':
                    continue
                ray_origin = (world - scene.origins[other]) @ scene.rotations[other]
                direction = normal @ scene.rotations[other]
                near, far = np.full(len(ids), -np.inf), np.full(len(ids), np.inf)
                possible = np.ones(len(ids), bool)
                for axis in range(3):
                    if abs(direction[axis]) < 1e-12:
                        possible &= ((ray_origin[:, axis] >= scene.lower[other, axis])
                                     & (ray_origin[:, axis] <= scene.upper[other, axis]))
                    else:
                        a = (scene.lower[other, axis] - ray_origin[:, axis]) / direction[axis]
                        b = (scene.upper[other, axis] - ray_origin[:, axis]) / direction[axis]
                        near = np.maximum(near, np.minimum(a, b))
                        far = np.minimum(far, np.maximum(a, b))
                exposed &= ~(possible & (far >= np.maximum(near, 0.)) & (far > tolerance))
            ids = ids[exposed]
        if not len(ids):
            continue
        gaps = local[ids, 2] - scene.upper[box, 2]
        valid = (gaps >= -tolerance) & (gaps <= contact_gap + tolerance)
        # Prefer an actual supported point; otherwise retain the closest gap
        # as diagnostic evidence rather than inventing a contact.
        chosen = np.flatnonzero(valid)
        chosen = chosen[np.argmin(np.abs(gaps[chosen]))] if len(chosen) else int(np.argmin(np.abs(gaps)))
        candidate = dict(supported=bool(valid[chosen]), vertex=int(np.asarray(distal_indices)[ids[chosen]]),
                         top_gap_mm=float(gaps[chosen] * 1000.), box=scene.specs[box].name)
        if best is None or (candidate['supported'], -abs(candidate['top_gap_mm'])) > (best['supported'], -abs(best['top_gap_mm'])):
            best = candidate
    return best if best is not None else dict(supported=False, vertex=None, top_gap_mm=None, box=None)
