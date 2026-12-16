"""Opt-in finite-skin hinge bracket constraints, not a playing certificate.

A near-zero gap at the commanded plane alone need not provide robust agreement
with independently inferred key travel. Evaluate the SAME material at two nearby
hinge depths instead. No key command or material vertex is changed by this aid.
Complete geometry and independent skin_key_action must still be audited.
"""
import numpy as np
from .skin_footprint import FiniteSkinFootprint


class SkinActuationBracket:
    """Necessary signed gaps bracketing a held command with an inner margin.

    The lower plane must intersect material by at least normal_margin, and the
    upper plane must clear it by at least normal_margin, on BOTH supplied quad
    diagonalizations. A changing/empty footprint fails closed. These sampled
    signs do not prove continuity, uniqueness, or a physical force law.
    """
    def __init__(self, scene_at_depth, pitch, command_depth, *,
                 depth_radius=.0004, normal_margin=.0000005, edge_margin=.000002):
        if (not np.isfinite(command_depth) or not 0 <= command_depth <= 1
                or not np.isfinite(depth_radius) or not 0 < depth_radius < .001
                or not np.isfinite(normal_margin) or normal_margin <= 0):
            raise ValueError('Finite physical command, inner depth radius and positive margin required')
        # This aid deliberately refuses stop-adjacent commands: clipping the
        # bracket would silently change its interpretation and claimed radius.
        if not depth_radius <= command_depth <= 1-depth_radius:
            raise ValueError('A two-sided hinge bracket must remain inside physical stops')
        self.lower_depth = float(command_depth-depth_radius)
        self.upper_depth = float(command_depth+depth_radius)
        self.margin = float(normal_margin)
        self.lower = FiniteSkinFootprint(scene_at_depth(self.lower_depth), pitch, edge_margin)
        self.upper = FiniteSkinFootprint(scene_at_depth(self.upper_depth), pitch, edge_margin)

    def slacks(self, points, diagonals):
        result = []
        for triangles in diagonals:
            low = self.lower.minimum(points, triangles)
            high = self.upper.minimum(points, triangles)
            if low is None or high is None:
                # An approach heuristic, explicitly NOT invented contact.
                distance = max(float(top.top.distances(points)[0].min())
                               for top in (self.lower, self.upper))
                result.extend([-max(distance, self.margin), -self.margin])
            else:
                result.extend([-low-self.margin, high-self.margin])
        return np.asarray(result)
