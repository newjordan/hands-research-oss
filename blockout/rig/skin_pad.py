"""Opt-in exact rendered-skin target points for HandRig least-squares solves.

A fixed production vertex is a feasible *witness*, not a force/patch-size model.
Selection is outside the optimizer so its finite-difference residual never jumps
between vertices. Other bone weights, thumb geometry and arm skinning are retained.
"""
import numpy as np

from ..skin import Skin
from ..subdivision import catmull_clark
from .hand import rotvec


class RenderedPadModel:
    def __init__(self, skin, operator, selections, elbow, shoulder=None):
        if len(selections) != 5:
            raise ValueError('Five digit selections are required')
        self.skin = skin
        self.selections = tuple(selections)
        self.elbow = np.asarray(elbow, float)
        if self.elbow.shape != (3,) or not np.isfinite(self.elbow).all():
            raise ValueError('Finite arm reference required')
        self.shoulder = None if shoulder is None else np.asarray(shoulder, float)
        if self.shoulder is not None and (self.shoulder.shape != (3,) or not np.isfinite(self.shoulder).all()):
            raise ValueError('Finite shoulder reference required')
        self.fingers = tuple(f for f, i in enumerate(selections) if i is not None)
        for i in selections:
            if i is not None and (not isinstance(i, (int, np.integer)) or isinstance(i, (bool, np.bool_))
                                  or not 0 <= i < operator.shape[0]):
                raise ValueError('Skin witness must be a valid integer vertex')
        rows = operator[[selections[f] for f in self.fingers]]
        self.weights = np.asarray(rows @ skin.weights)
        self.weighted_local = np.asarray(rows @ skin.weighted_local.reshape(len(skin.vertices), -1))
        self.weighted_local = self.weighted_local.reshape(len(self.fingers), len(skin.names), 3)

    def points(self, rig, x, ref_rot):
        if rig.sk.side != self.skin.side or rig.sk.scale != self.skin.sk.scale:
            raise ValueError('Target skin and rig dimensions must match')
        if not self.fingers:
            return {}
        elbow = self.elbow
        if self.shoulder is not None:
            from .skin_contact import continuous_elbow
            elbow = continuous_elbow(self.shoulder, x[:3], self.elbow)
        matrices = self.skin.transforms(rotvec(x[3:6]) @ ref_rot, x[:3], rig.angles(x), elbow)
        points = (np.einsum('bij,nbj->ni', matrices[:, :3, :3], self.weighted_local)
                  + self.weights @ matrices[:, :3, 3])
        return dict(zip(self.fingers, points))


def select_rendered_pads(rig, hand, scene, pitches, radius=.008, margin=.001, level=2, shoulder=None):
    """Select exact underside vertices in the declared distal skin regions.

    No pitch, joint, scale, source command or free-digit target is changed. Off-key
    anchors use a nearby underside rather than a dorsal point; later finite-key
    feasibility is measured separately. Missing selections fail explicitly.
    """
    if len(pitches) != 5 or not np.isfinite(radius) or radius <= 0 or margin < 0:
        raise ValueError('Five pitches and a positive finite selection radius required')
    skin = Skin(rig.sk.side, scale=rig.sk.scale)
    operator, faces = catmull_clark(len(skin.vertices), skin.faces, level, limit=True)
    vertices = np.asarray(operator @ skin.from_frame(hand))
    weights = np.asarray(operator @ skin.weights)
    selections, metadata = [], []
    for f, pitch in enumerate(pitches):
        if pitch is None:
            selections.append(None)
            continue
        boxes = [i for i, spec in enumerate(scene.specs) if spec.pitch == int(pitch)]
        if not boxes:
            raise ValueError('Assigned pitch has no physical key')
        pad = np.asarray(hand['pads'][f], float)
        # White tops can be split into multiple finite notch solids.
        box = min(boxes, key=lambda i: float(np.linalg.norm(np.clip(
            (pad-scene.origins[i]) @ scene.rotations[i], scene.lower[i], scene.upper[i])
            - (pad-scene.origins[i]) @ scene.rotations[i])))
        ids = np.flatnonzero(weights[:, skin.bone_index[f'finger{f+1}-3']] > .2)
        local = (vertices[ids]-scene.origins[box]) @ scene.rotations[box]
        pad_local = (pad-scene.origins[box]) @ scene.rotations[box]
        nearby = np.linalg.norm(local[:, :2]-pad_local[:2], axis=1) <= radius
        footprint = np.all((local[:, :2] >= scene.lower[box, :2]+margin)
                           & (local[:, :2] <= scene.upper[box, :2]-margin), axis=1)
        candidates = np.flatnonzero(nearby & footprint)
        fallback = not len(candidates)
        if fallback:
            candidates = np.flatnonzero(nearby)
        if not len(candidates):
            raise ValueError(f'No distal underside near digit {f+1} target; do not fabricate a contact')
        chosen = int(candidates[np.argmin(local[candidates, 2])])
        vertex = int(ids[chosen])
        selections.append(vertex)
        metadata.append(dict(finger=f+1, pitch=int(pitch), vertex=vertex,
            source_point=vertices[vertex].tolist(), proxy_point=pad.tolist(),
            source_skin_minus_proxy_mm=((vertices[vertex]-pad)*1000.).tolist(),
            fallback_off_footprint=fallback, box=scene.specs[box].name))
    model = RenderedPadModel(skin, operator, selections, hand['elbow'], shoulder)
    return model, metadata, operator, faces
