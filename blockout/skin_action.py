"""Opt-in unilateral, finite-key actuation from evaluated fingertip skin.

This is a kinematic hinge/stop model, not a hammer, spring or force simulation.
A score assignment is never itself permission to move a key. The scene factory
must preserve the caller's keyboard geometry and other key depths. Complete
instrument, triangle-contact and self/interhand audits remain separate gates.
"""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

from .rig.skin_envelope import ExposedTopEnvelope
from .skin_contacts import _clip_patch


@dataclass(frozen=True)
class SkinKeyAction:
    depth: float
    supported: bool
    reason: str
    gap: float | None
    vertex: int | None


def _lowest_exposed(points, scene, pitch, edge_margin, triangles=None):
    """Lowest clipped material point on each exact convex exposed footprint.

    Linear triangle height reaches its minimum at a clipped patch corner,
    including edge/footprint intersections not present in the mesh vertices.
    """
    top = ExposedTopEnvelope(scene, pitch, normal_offset=0.)
    candidates = []
    for origin, rotation, height, starts, edges in top.components:
        local = (points - origin) @ rotation
        delta = local[:, None, :2] - starts
        cross = edges[None, :, 0] * delta[:, :, 1] - edges[None, :, 1] * delta[:, :, 0]
        inside = (cross / np.linalg.norm(edges, axis=1)).min(axis=1) >= edge_margin
        ids = np.flatnonzero(inside)
        if len(ids):
            vertex = int(ids[np.argmin(local[ids, 2])])
            candidates.append((float(local[vertex, 2] - height), vertex))
        if triangles is not None:
            geometry = local[triangles]
            lower, upper = starts.min(0), starts.max(0)
            eligible = np.flatnonzero(np.all(geometry[:, :, :2].max(1) >= lower, axis=1)
                & np.all(geometry[:, :, :2].min(1) <= upper, axis=1))
            for index in eligible:
                patch = np.column_stack([geometry[index], np.eye(3)])
                for start, edge in zip(starts, edges):
                    normal = np.array([edge[1], -edge[0], 0.])
                    bound = normal[:2] @ start - edge_margin * np.linalg.norm(edge)
                    patch = _clip_patch(patch, normal, bound)
                    if not len(patch):
                        break
                if len(patch):
                    candidates.append((float(patch[:, 2].min() - height), None))
    return min(candidates, key=lambda c:c[0]) if candidates else (None, None)


def skin_key_action(points, scene_at_depth, pitch, *, offset=0.,
                    tolerance=1e-7, edge_margin=.000002, triangles=None):
    """Infer a bracketed hinge depth that supports fixed distal material skin.

    ``scene_at_depth(d)`` builds the SAME keyboard at normalized key depth d.
    Off-key or hovering skin leaves the key at rest. Skin beyond the lower stop
    is reported as overtravel, never concealed by clipping a depth to one. The
    final root must still have actual finite-top support; a footprint change
    cannot turn a sign discontinuity into a fictitious key press.

    The lowest clipped material point supplies a no-penetration condition over
    the supplied distal surface (vertices only if triangles are omitted). No
    contact point is moved independently of the skin. An assigned pitch, force,
    note gate or proxy pad is not an input. Complete solid clearance is separate.
    """
    points = np.asarray(points, float)
    if (points.ndim != 2 or points.shape[1] != 3 or not len(points)
            or not np.isfinite(points).all() or not isinstance(pitch, (int, np.integer))
            or isinstance(pitch, (bool, np.bool_)) or not np.isfinite(offset) or offset < 0
            or not np.isfinite(tolerance) or tolerance <= 0
            or not np.isfinite(edge_margin) or edge_margin < 0):
        raise ValueError('Finite nonempty Nx3 skin, integer pitch and valid tolerances required')

    if triangles is not None:
        triangles = np.asarray(triangles)
        if (triangles.ndim != 2 or triangles.shape[1] != 3 or not len(triangles)
                or not np.issubdtype(triangles.dtype, np.integer)
                or np.any(triangles < 0) or np.any(triangles >= len(points))):
            raise ValueError('Actuation triangles require valid indices into material skin')

    def evaluate(depth):
        return _lowest_exposed(points, scene_at_depth(float(depth)), int(pitch), edge_margin, triangles)

    rest_gap, rest_vertex = evaluate(0.)
    if rest_gap is None:
        return SkinKeyAction(0., False, 'outside finite exposed top', None, None)
    if rest_gap >= offset - tolerance:
        supported = abs(rest_gap - offset) <= tolerance
        return SkinKeyAction(0., supported, 'rest contact' if supported else 'released',
                             rest_gap, rest_vertex)
    stop_gap, stop_vertex = evaluate(1.)
    if stop_gap is None:
        return SkinKeyAction(0., False, 'lost finite footprint during travel', None, None)
    if stop_gap < offset - tolerance:
        return SkinKeyAction(1., False, 'overtravel below key stop', stop_gap, stop_vertex)
    if abs(stop_gap - offset) <= tolerance:
        return SkinKeyAction(1., True, 'key-stop contact', stop_gap, stop_vertex)

    def residual(depth):
        gap, _ = evaluate(depth)
        if gap is None:
            raise ValueError('Finite footprint disappeared inside travel bracket')
        return gap - offset

    try:
        depth = float(brentq(residual, 0., 1., xtol=1e-11))
    except ValueError:
        return SkinKeyAction(0., False, 'no continuous finite contact root', None, None)
    gap, vertex = evaluate(depth)
    supported = gap is not None and abs(gap - offset) <= tolerance
    return SkinKeyAction(depth, supported,
                         'skin-derived contact' if supported else 'discontinuous footprint root',
                         gap, vertex)
