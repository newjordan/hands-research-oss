"""Opt-in window coordinates for repairing contacts *between* accepted poses.

An endpoint is not a motion certificate.  This module keeps original timestamps,
bounded joint coordinates, SO(3) wrist interpolation and exact-length elbows.
It does not move material skin independently or infer comfort from smoothness.
Production piano control does not import this experimental module.
"""
import copy

import numpy as np

from .motion import interpolate_frame
from .skin_contact import continuous_elbow, pose_vector


def uniform_timestep(frames):
    times = np.array([f['t'] for f in frames], dtype=float)
    if len(times) < 2 or not np.isfinite(times).all():
        raise ValueError('At least two finite original timestamps are required')
    differences = np.diff(times)
    if np.any(differences <= 0) or not np.allclose(differences, differences[0], rtol=1e-9, atol=1e-12):
        raise ValueError('Window frames must retain a uniform positive timestep')
    return float(differences[0])


def collocation_sites(count, substeps):
    if not isinstance(count, int) or count < 2 or not isinstance(substeps, int) or substeps < 2:
        raise ValueError('Need two native poses and at least one interior sample')
    return [(i, 0.) for i in range(count)] + [
        (i, step / substeps) for i in range(count - 1) for step in range(1, substeps)]


def translation_differences(wrists, dt):
    wrists = np.asarray(wrists, dtype=float)
    if (wrists.ndim != 2 or wrists.shape[1] != 3 or not np.isfinite(wrists).all()
            or not np.isfinite(dt) or dt <= 0):
        raise ValueError('Finite Nx3 wrists and a positive physical timestep required')
    return {name: np.diff(wrists, n=order, axis=0) / dt ** order
            for name, order in (('velocity', 1), ('acceleration', 2), ('jerk', 3))}


class ContactWindow:
    """Simultaneous native-pose coordinates, with immutable boundary poses.

    Free coordinates are wrist translation (mm), wrist rotation (rad), and the
    requested anatomical digits. Unselected digits keep their original angles,
    not their world-space skin positions. They remain full collision neighbors.
    """
    def __init__(self, rig, frames, side, free_frames, digits=(1, 2), wrist_range=.012):
        self.rig, self.side = rig, side
        self.frames = copy.deepcopy(frames)
        self.dt = uniform_timestep(frames)
        if rig.side != side or not np.isfinite(wrist_range) or wrist_range <= 0:
            raise ValueError('Matching hand and finite positive wrist range required')
        self.free_frames = tuple(free_frames)
        self.digits = tuple(digits)
        if (not self.free_frames or len(set(self.free_frames)) != len(self.free_frames)
                or any(type(i) is not int or not 0 < i < len(frames)-1 for i in self.free_frames)):
            raise ValueError('Distinct interior free poses and fixed window endpoints required')
        if (not self.digits or len(set(self.digits)) != len(self.digits)
                or any(type(d) is not int or not 1 <= d <= 5 for d in self.digits)):
            raise ValueError('Distinct anatomical digit indices 1..5 required')
        offsets = np.cumsum([0] + [len(chain.dofs) for chain in rig.chains])
        self.joints = np.concatenate([np.arange(offsets[d-1], offsets[d]) for d in self.digits])
        self.initial = [pose_vector(rig, frame['hands'][side]) for frame in frames]
        self.width = 6 + len(self.joints)
        self.bounds = [bound for _ in self.free_frames for bound in
            ([(-1000*wrist_range, 1000*wrist_range)]*3 + [(-.12, .12)]*3
             + [(rig.lo[j], rig.hi[j]) for j in self.joints])]
        self.seed = np.concatenate([np.r_[np.zeros(6), self.initial[i][6+self.joints]]
                                    for i in self.free_frames])

    def decode(self, coordinates):
        coordinates = np.asarray(coordinates, dtype=float)
        if coordinates.shape != self.seed.shape or not np.isfinite(coordinates).all():
            raise ValueError('Finite coordinates of the exact window shape required')
        lower, upper = np.array(self.bounds).T
        if np.any(coordinates < lower-1e-9) or np.any(coordinates > upper+1e-9):
            raise ValueError('Window coordinates exceed anatomical/search bounds')
        frames = copy.deepcopy(self.frames)
        for i, row in zip(self.free_frames, coordinates.reshape(-1, self.width)):
            old = self.frames[i]['hands'][self.side]
            x = self.initial[i].copy()
            x[:3] += row[:3] / 1000.
            x[3:6] = row[3:6]
            x[6+self.joints] = row[6:]
            rotation, root, points = self.rig.points(x, np.asarray(old['root']['rot']))
            elbow = continuous_elbow(frames[i]['body']['shoulders'][self.side], root, old['elbow'])
            hand = frames[i]['hands'][self.side]
            hand.update(wrist=root.tolist(), angles=self.rig.angles(x),
                        fingers=np.asarray(points).tolist(),
                        pads=np.asarray(self.rig.effectors(points, self.rig._rots)).tolist(),
                        elbow=elbow.tolist())
            hand['root'].update(pos=root.tolist(), rot=rotation.tolist())
            frames[i]['body']['elbows'][self.side] = elbow.tolist()
        return frames

    def at(self, frames, index, fraction):
        if fraction == 0:
            return frames[index]
        if not 0 < fraction < 1 or index+1 >= len(frames):
            raise ValueError('An interior sample must lie in a real native interval')
        return interpolate_frame(frames[index], frames[index+1], fraction, {self.side: self.rig})
