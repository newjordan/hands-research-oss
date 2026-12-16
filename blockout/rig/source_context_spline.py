"""Opt-in smooth source context; native geometry is retained, off-grid is new.

This does NOT preserve the legacy piecewise-linear/Slerp off-grid path. No
contact, entry/exit, skin clearance, comfort or natural-playing claim is made.
A shared calibration metric is retained instead of projecting wrist bases.
"""
import copy
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation
from .skin_contact import continuous_elbow
from .motion import interpolate_complete_frame


class SourceContextSpline:
    def __init__(self, frames, rigs):
        self.frames = copy.deepcopy(frames)
        self.rigs = rigs
        self.times = np.array([f['t'] for f in frames], float)
        if (len(frames) < 4 or not np.isfinite(self.times).all()
                or np.any(np.diff(self.times) <= 0) or not rigs
                or any(set(f['hands']) != set(rigs) for f in frames)):
            raise ValueError('Four or more finite ordered complete source frames required')
        self.fields = {}
        self.rotations = {}
        body = frames[0]['body']
        for field, value in body.items():
            if field in ('shoulders', 'elbows'):
                for side in value:
                    self._add(('body', field, side), [f['body'][field][side] for f in frames])
            elif field.endswith('_rot'):
                self._rotation(('body', field), [f['body'][field] for f in frames])
            elif isinstance(value, (list, tuple)):
                self._add(('body', field), [f['body'][field] for f in frames])
        for side in rigs:
            self._add(('root', side), [f['hands'][side]['root']['pos'] for f in frames])
            self._add(('elbow', side), [f['hands'][side]['elbow'] for f in frames])
            self._rotation(('rotation', side), [f['hands'][side]['root']['rot'] for f in frames])

    def _add(self, name, values):
        values = np.asarray(values, float)
        if values.shape[0] != len(self.times) or not np.isfinite(values).all():
            raise ValueError('Finite consistent context vectors required')
        self.fields[name] = CubicSpline(self.times, values, axis=0, extrapolate=False)

    def _rotation(self, name, values):
        values = np.asarray(values, float)
        reference = values[0]
        if reference.shape != (3, 3) or not np.isfinite(values).all():
            raise ValueError('Finite 3x3 bases required')
        relative = values @ np.linalg.inv(reference)
        if (np.max(abs(relative @ relative.transpose(0, 2, 1)-np.eye(3))) > 1e-10
                or np.max(abs(np.linalg.det(relative)-1)) > 1e-10):
            raise ValueError('Rotations must share one unchanged source calibration metric')
        vectors = Rotation.from_matrix(relative).as_rotvec()
        if np.max(np.linalg.norm(vectors, axis=1)) >= np.pi/2:
            raise ValueError('Bounded nonsingular rotation chart required')
        self.rotations[name] = (reference.copy(), CubicSpline(self.times, vectors,
                                                            axis=0, extrapolate=False))

    def at(self, t):
        if not np.isfinite(t) or not self.times[0] <= t <= self.times[-1]:
            raise ValueError('Finite source-domain time required')
        nearest = int(np.argmin(abs(self.times-t)))
        if abs(self.times[nearest]-t) < 1e-12:
            return copy.deepcopy(self.frames[nearest])
        index = int(np.searchsorted(self.times, t, side='right')-1)
        u = float((t-self.times[index])/(self.times[index+1]-self.times[index]))
        frame = interpolate_complete_frame(self.frames[index], self.frames[index+1], u, self.rigs)
        for name, spline in self.fields.items():
            if name[0] != 'body':
                continue
            if len(name) == 2:
                frame['body'][name[1]] = spline(t).tolist()
            else:
                frame['body'][name[1]][name[2]] = spline(t).tolist()
        for name, (reference, spline) in self.rotations.items():
            rotation = (Rotation.from_rotvec(spline(t)).as_matrix() @ reference).tolist()
            if name[0] == 'body':
                frame['body'][name[1]] = rotation
            else:
                frame['hands'][name[1]]['root']['rot'] = rotation
        for side, rig in self.rigs.items():
            hand = frame['hands'][side]
            root = self.fields[('root', side)](t)
            elbow = continuous_elbow(frame['body']['shoulders'][side], root,
                                     self.fields[('elbow', side)](t))
            hand['root']['pos'] = root.tolist()
            hand['wrist'] = root.tolist()
            hand['elbow'] = elbow.tolist()
            frame['body']['elbows'][side] = elbow.tolist()
            q = np.array([hand['angles'].get(bone, {}).get(dof, 0.)
                          for chain in rig.chains for bone, dof, *_ in chain.dofs])
            vector = np.r_[root, np.zeros(3), q]
            _, _, points = rig.points(vector, np.asarray(hand['root']['rot']))
            hand['fingers'] = np.asarray(points).tolist()
            hand['pads'] = np.asarray(rig.effectors(points, rig._rots)).tolist()
        return frame
