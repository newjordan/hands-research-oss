"""Opt-in static idle-hand seed; NOT continuous motion or collision acceptance.

Caller must reconstruct original MIDI held/released duties, not just filtered
finger targets. This seed changes joint coordinates only and requires a complete
independent skin/instrument audit before use. It is not wired into playback.
"""
import copy
import numpy as np


def static_idle_rest_seed(rig, frame, *, held_duties, release_duties, thumb_only=False):
    """Generate calibrated joint-rest seed; optionally replace only the thumb.

    thumb_only keeps four other digits exactly in their native coordinates.

    Explicit duty lists are mandatory: absence is not assumed to mean idle. The
    seed is refused for any musical obligation or nonzero emitted activation.
    """
    if held_duties is None or release_duties is None:
        raise ValueError('Original source duty/release lists required')
    if held_duties or release_duties:
        raise ValueError('Cannot replace a hand with original playing obligations')
    hand=frame['hands'][rig.side]
    activity=np.asarray(hand['activation'],float)
    if activity.shape!=(5,) or not np.isfinite(activity).all() or np.any(activity!=0):
        raise ValueError('Static rest requires a completely inactive hand')
    if len(hand['assigned_keys']) != 5 or any(p is not None for p in hand['assigned_keys']):
        raise ValueError('Assigned keys must not be discarded')
    root=np.asarray(hand['root']['pos'],float)
    rotation=np.asarray(hand['root']['rot'],float)
    wrist=np.asarray(hand['wrist'],float)
    if (root.shape != (3,) or wrist.shape != (3,) or rotation.shape != (3,3)
            or not np.isfinite(root).all() or not np.isfinite(wrist).all()
            or not np.isfinite(rotation).all()
            or np.max(abs(root-wrist)) > 1e-9
            or abs(np.linalg.det(rotation)-1.) > 1e-5
            or np.max(abs(rotation.T@rotation-np.eye(3))) > 1e-5):
        raise ValueError('Consistent finite wrist/root and near-rigid calibration required')
    q=np.asarray(rig.q_rest,float).copy()
    if thumb_only:
        source_q=np.asarray([hand['angles'][bone][dof] for chain in rig.chains
            for bone,dof,*_ in chain.dofs],float)
        q[rig.sl[1]:]=source_q[rig.sl[1]:]
    if (root.shape!=(3,) or rotation.shape!=(3,3) or not np.isfinite(root).all()
            or not np.isfinite(rotation).all() or not np.isfinite(q).all()
            or np.any(q<rig.lo) or np.any(q>rig.hi)):
        raise ValueError('Finite source root and bounded calibrated rest required')
    result=copy.deepcopy(frame)
    x=np.r_[root,np.zeros(3),q]
    _,_,points=rig.points(x,rotation)
    result['hands'][rig.side].update(angles=rig.angles(x),
        fingers=np.asarray(points).tolist(),
        pads=np.asarray(rig.effectors(points,rig._rots)).tolist())
    # No activation, assignment, keys, time, wrist/root, elbow or body edit.
    return result
