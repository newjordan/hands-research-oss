"""Opt-in contact envelopes on the *actual* finite exposed distal skin.

A single material vertex is not a permanent fingertip contact: skin contact may
roll while a key remains held. The residual below is the continuous minimum of
finite-top distances over a FIXED anatomical vertex set. No vertex is invented,
no topology or note gate is edited, and no per-frame selector is substituted.

These are optimization penalties, NOT support, clearance, actuation or comfort
certificates. Triangle interiors and complete instrument/self clearance must be
independently checked. The conservative downward-column penalty is stronger
than the key solid and is not an independent physical collision model.
"""
import numpy as np

from ..skin_contacts import _black_shadows, _subtract_shadow, _clip_patch
from .hand import rotvec
from .skin_contact import continuous_elbow


class ExposedTopEnvelope:
    """Exact point distances to a finite key's exposed top union.

    Black-key shadows use the SAME clipping implementation as the independent
    support audit. The normal offset moves only the optimization target plane,
    not the geometry, footprint, exposure test or acceptance tolerances.
    """
    def __init__(self, scene, pitch, normal_offset=.00005, depth_range=None):
        if not np.isfinite(normal_offset) or normal_offset < 0.:
            raise ValueError('A finite nonnegative normal target offset is required')
        self.components = []
        self.normal_offset = float(normal_offset)
        self.depth_range = None
        if depth_range is not None:
            depth_range = np.asarray(depth_range, float)
            if (depth_range.shape != (2,) or not np.isfinite(depth_range).all()
                    or depth_range[0] >= depth_range[1]):
                raise ValueError('Contact depth range must be two finite increasing world-Y bounds')
            self.depth_range = tuple(depth_range)
        for box, spec in enumerate(scene.specs):
            if spec.pitch != int(pitch):
                continue
            lo, hi = scene.lower[box], scene.upper[box]
            # CCW polygons; last three columns preserve the clipping API's
            # barycentric layout but are unused in this optimization envelope.
            polygon = np.array([[lo[0], lo[1], hi[2], 0., 0., 0.],
                                [hi[0], lo[1], hi[2], 0., 0., 0.],
                                [hi[0], hi[1], hi[2], 0., 0., 0.],
                                [lo[0], hi[1], hi[2], 0., 0., 0.]])
            if self.depth_range is not None:
                # Clip world Y, including depressed keys; solids stay unchanged.
                axis = scene.rotations[box][1]
                origin_y = scene.origins[box, 1] + self.normal_offset * scene.rotations[box][1, 2]
                polygon = _clip_patch(polygon, axis, self.depth_range[1] - origin_y)
                polygon = _clip_patch(polygon, -axis, origin_y - self.depth_range[0])
            pieces = [polygon]
            if spec.material == 'white':
                for shadow in _black_shadows(scene, box, 1e-5):
                    pieces = [part for p in pieces for part in _subtract_shadow(p, shadow)]
            for p in pieces:
                xy = p[:, :2]
                edges = np.roll(xy, -1, axis=0) - xy
                valid = np.einsum('ij,ij->i', edges, edges) > 1e-24
                if np.count_nonzero(valid) < 3:
                    continue
                xy, edges = xy[valid], edges[valid]
                area = np.sum(xy[:, 0] * np.roll(xy[:, 1], -1)
                              - xy[:, 1] * np.roll(xy[:, 0], -1))
                if area <= 1e-24:
                    continue
                self.components.append((scene.origins[box], scene.rotations[box],
                                        float(hi[2]), xy, edges))
        if not self.components:
            raise ValueError(f'Pitch {pitch} has no finite exposed key top')

    def distances(self, points):
        """Return top distance and conservative downward-column signed distance.

        Each component is convex. Outside XY distances use exact edge projections,
        not a sampled ray or bounding rectangle. Minimum distances preserve the
        exposed union. Internal union seams can weaken the column penalty; hence
        it remains an optimizer aid and NEVER a clearance certificate.
        """
        points = np.asarray(points, float)
        if points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all():
            raise ValueError('Envelope positions must be finite Nx3 coordinates')
        top, column = [], []
        for origin, rotation, height, starts, edges in self.components:
            local = (points - origin) @ rotation
            delta = local[:, None, :2] - starts
            length2 = np.einsum('ij,ij->i', edges, edges)
            fraction = np.clip(np.einsum('nij,ij->ni', delta, edges) / length2, 0., 1.)
            edge_distance = np.linalg.norm(delta - fraction[:, :, None] * edges, axis=2).min(1)
            cross = edges[None, :, 0] * delta[:, :, 1] - edges[None, :, 1] * delta[:, :, 0]
            inside = np.all(cross >= 0., axis=1)
            signed_xy = np.where(inside, -edge_distance, edge_distance)
            gap = local[:, 2] - height
            top.append(np.hypot(np.maximum(signed_xy, 0.), gap - self.normal_offset))
            q = np.column_stack([signed_xy, gap])
            column.append(np.linalg.norm(np.maximum(q, 0.), axis=1) + np.minimum(q.max(1), 0.))
        return np.min(top, axis=0), np.min(column, axis=0)

    def support_slack(self, points, radius=.00004, edge_margin=.000002):
        """Best EXACT-footprint contact slack in a conservative inner band.

        Distance to a finite polygon alone permits a point just OUTSIDE its
        edge, even if its normal gap is small. Max over points/components of
        min(normal-band slack, convex-footprint halfspace slack) requires one
        actual material point to satisfy both. The footprint is never expanded.
        A tiny positive inset excludes black-shadow silhouettes and key edges;
        this is an optimizer condition, not the independent triangle audit.
        """
        points = np.asarray(points, float)
        if (points.ndim != 2 or points.shape[1] != 3 or not len(points)
                or not np.isfinite(points).all() or not np.isfinite(radius) or radius <= 0
                or not np.isfinite(edge_margin) or edge_margin < 0):
            raise ValueError('Finite nonempty Nx3 skin points and positive contact radius required')
        slacks = []
        for origin, rotation, height, starts, edges in self.components:
            local = (points - origin) @ rotation
            delta = local[:, None, :2] - starts
            cross = edges[None, :, 0] * delta[:, :, 1] - edges[None, :, 1] * delta[:, :, 0]
            footprint = (cross / np.linalg.norm(edges, axis=1)).min(axis=1) - edge_margin
            normal = radius - np.abs(local[:, 2] - height - self.normal_offset)
            slacks.append(np.minimum(footprint, normal))
        return float(np.max(slacks))


class RenderedContactEnvelope:
    """Production skin stencils fixed by anatomy, with freely rolling support.

    Distal membership is identical to the audit's >.2 terminal-bone definition.
    All mixed bone weights and dynamic exact-length elbow skinning are retained.
    Only geometric support LOCATION may change; material skin motion remains
    governed by the caller's joint/root history and separately measured.
    """
    def __init__(self, skin, operator, scene, pitches, elbow, shoulder, lifts=None,
                 depth_ranges=None):
        if len(pitches) != 5:
            raise ValueError('Exactly five digit pitches are required')
        depth_ranges = {} if depth_ranges is None else dict(depth_ranges)
        if any(type(f) is not int or not 1 <= f <= 5 or pitches[f - 1] is None
               for f in depth_ranges):
            raise ValueError('Depth regions require assigned one-based integer digits')
        self.skin = skin
        self.elbow, self.shoulder = np.asarray(elbow, float), np.asarray(shoulder, float)
        if any(p.shape != (3,) or not np.isfinite(p).all() for p in (self.elbow, self.shoulder)):
            raise ValueError('Finite shoulder and elbow references are required')
        lifts = [0.] * 5 if lifts is None else lifts
        if len(lifts) != 5 or not np.isfinite(lifts).all() or np.any(np.asarray(lifts) < 0.):
            raise ValueError('Five finite nonnegative target lifts are required')
        weights = np.asarray(operator @ skin.weights)
        self.ids, self.tops, self.stencils = {}, {}, {}
        for f, pitch in enumerate(pitches):
            if pitch is None:
                continue
            ids = np.flatnonzero(weights[:, skin.bone_index[f'finger{f+1}-3']] > .2)
            if not len(ids):
                raise ValueError(f'Digit {f+1} has no distal production vertices')
            rows = operator[ids]
            self.ids[f] = ids
            self.tops[f] = ExposedTopEnvelope(scene, pitch, .00005 + lifts[f],
                                              depth_ranges.get(f + 1))
            self.stencils[f] = (np.asarray(rows @ skin.weights),
                np.asarray(rows @ skin.weighted_local.reshape(len(skin.vertices), -1))
                .reshape(len(ids), len(skin.names), 3))

    def points(self, rig, x, ref_rot):
        if rig.sk.side != self.skin.side or rig.sk.scale != self.skin.sk.scale:
            raise ValueError('Contact envelope and rig dimensions must match')
        elbow = continuous_elbow(self.shoulder, x[:3], self.elbow)
        matrices = self.skin.transforms(rotvec(x[3:6]) @ ref_rot, x[:3], rig.angles(x), elbow)
        return {f: np.einsum('bij,nbj->ni', matrices[:, :3, :3], local)
                + weights @ matrices[:, :3, 3]
                for f, (weights, local) in self.stencils.items()}

    def residuals(self, rig, x, ref_rot, gains, clearance_gain=100.):
        if (len(gains) != 5 or not np.isfinite(gains).all()
                or np.any(np.asarray(gains) < 0.) or not np.isfinite(clearance_gain)
                or clearance_gain < 0.):
            raise ValueError('Finite nonnegative envelope gains are required')
        result = []
        for f, points in self.points(rig, x, ref_rot).items():
            distance, column = self.tops[f].distances(points)
            # min of continuous distances: fixed-length, piecewise smooth scalar,
            # not a vector to a discontinuously reselected vertex.
            result.append(np.array([gains[f] * distance.min()]))
            if clearance_gain:
                result.append(clearance_gain * np.maximum(-column, 0.))
        return np.concatenate(result) if result else np.empty(0)
