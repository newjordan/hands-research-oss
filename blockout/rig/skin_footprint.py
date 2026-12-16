"""Exact finite-footprint normal minima for experimental skin optimization.

This is a kinematic optimizer aid, not a force, comfort or playing certificate.
It clips ALL supplied material triangles (including both quad diagonals) against
all convex exposed key-top pieces. No witness subset is frozen by an earlier pose.
An empty footprint returns None, never a fictitious zero/contact. Complete solid,
self/interhand collision and independent skin_key_action remain separate checks.
"""
import numpy as np

from .skin_envelope import ExposedTopEnvelope


def _clipped_minimum(geometry, starts, edges, margin):
    """Minimum z of convex triangle/footprint intersections, or None.

    Batched Sutherland-Hodgman clipping; a triangle clipped by n halfplanes has
    at most 3+n vertices. Vertical/degenerate XY projections are not discarded.
    The same exact <= 0 halfspace sign as the independent clipper is retained.
    """
    if not len(geometry):
        return None
    lower, upper = starts.min(0), starts.max(0)
    eligible = (np.all(geometry[:, :, :2].max(1) >= lower, axis=1)
                & np.all(geometry[:, :, :2].min(1) <= upper, axis=1))
    geometry = geometry[eligible]
    if not len(geometry):
        return None
    capacity = 3 + len(edges)
    patches = np.zeros((len(geometry), capacity, 3))
    patches[:, :3] = geometry
    counts = np.full(len(geometry), 3, dtype=int)
    columns = np.arange(capacity)[None, :]
    rows = np.arange(len(geometry))[:, None]
    for start, edge in zip(starts, edges):
        normal = np.array([edge[1], -edge[0], 0.])
        bound = normal[:2] @ start - margin * np.linalg.norm(edge)
        valid = columns < counts[:, None]
        previous = patches[rows, np.where(columns == 0, np.maximum(counts[:, None]-1, 0), columns-1)]
        current = patches
        d0, d1 = previous @ normal - bound, current @ normal - bound
        inside0, inside1 = d0 <= 0., d1 <= 0.
        crossing = valid & (inside0 != inside1)
        alpha = np.divide(d0, d0-d1, out=np.zeros_like(d0), where=crossing)
        intersection = previous + alpha[:, :, None] * (current-previous)
        candidates = np.stack([intersection, current], axis=2).reshape(len(geometry), -1, 3)
        emit = np.stack([crossing, valid & inside1], axis=2).reshape(len(geometry), -1)
        positions = np.cumsum(emit, axis=1)-1
        new_counts = emit.sum(1)
        if np.any(new_counts > capacity):
            raise ArithmeticError('Convex clipped polygon capacity exceeded')
        output = np.zeros_like(patches)
        rr, cc = np.nonzero(emit)
        output[rr, positions[rr, cc]] = candidates[rr, cc]
        patches, counts = output, new_counts
        if not np.any(counts):
            return None
    heights = np.where(columns < counts[:, None], patches[:, :, 2], np.inf)
    return float(heights.min())


class FiniteSkinFootprint:
    """Exact signed normal height, with fixed anatomical triangle membership.

    At a FIXED command depth, positive gap means skin above that key plane;
    negative means skin crossing it inside its usable footprint. A held-contact
    optimization band [0, 2 micrometres] controls the lowest whole distal surface,
    not just a selected vertex. This does not imply independent hinge agreement
    if the finite footprint changes with depth; audit the hinge separately.
    """
    def __init__(self, scene, pitch, edge_margin=.000002):
        if not np.isfinite(edge_margin) or edge_margin < 0:
            raise ValueError('Finite nonnegative footprint inset required')
        self.top = ExposedTopEnvelope(scene, pitch, normal_offset=0.)
        self.edge_margin = float(edge_margin)

    def minimum(self, points, triangles):
        points = np.asarray(points, float)
        triangles = np.asarray(triangles)
        if (points.ndim != 2 or points.shape[1] != 3 or not len(points)
                or not np.isfinite(points).all() or triangles.ndim != 2
                or triangles.shape[1] != 3 or not np.issubdtype(triangles.dtype, np.integer)
                or np.any(triangles < 0) or np.any(triangles >= len(points))):
            raise ValueError('Finite nonempty Nx3 skin and valid Mx3 material triangles required')
        candidates = []
        for origin, rotation, height, starts, edges in self.top.components:
            local = (points-origin) @ rotation
            delta = local[:, None, :2]-starts
            cross = edges[None, :, 0]*delta[:, :, 1]-edges[None, :, 1]*delta[:, :, 0]
            inside = (cross/np.linalg.norm(edges, axis=1)).min(1) >= self.edge_margin
            if np.any(inside):
                candidates.append(float(local[inside, 2].min()-height))
            clipped = _clipped_minimum(local[triangles], starts, edges, self.edge_margin)
            if clipped is not None:
                candidates.append(clipped-height)
        return float(min(candidates)) if candidates else None

    def held_slacks(self, points, diagonals, band=.000002):
        """Two inequalities per diagonal; fixed size even when contact is absent.

        No-contact gets a negative finite approach penalty from point distances,
        NOT a contact value. This heuristic may stall and is never acceptance.
        """
        if not np.isfinite(band) or band <= 0:
            raise ValueError('Positive finite optimization contact band required')
        result = []
        for triangles in diagonals:
            gap = self.minimum(points, triangles)
            if gap is None:
                distance = float(self.top.distances(points)[0].min())
                result.extend([-(distance+self.edge_margin+band), -band])
            else:
                result.extend([gap, band-gap])
        return np.asarray(result)
