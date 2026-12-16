"""Independent FK check of piano wrist attitude and anatomical thumb contact side.

Engineering bounds, not clinical limits. This checks exported rotations and
joint angles, not stored pads/targets/QA labels. It does not certify skin
separation, key contact, score accuracy, force, or natural movement.
"""
import math

import numpy as np

from .skeleton import Skeleton


def audit_playing_posture(animation, roll_limit_deg=3., pitch_limit_deg=15.,
                          outward_roll_limit_deg=0.):
    frames = animation.get('frames', [])
    if not frames:
        raise ValueError('No frames to audit')
    scale = animation.get('hand_scale')
    if scale is None or not math.isfinite(float(scale)) or float(scale) <= 0:
        raise ValueError('Explicit finite hand scale required')
    if (not math.isfinite(roll_limit_deg) or not 0 <= roll_limit_deg < 90
            or not math.isfinite(pitch_limit_deg) or not 0 <= pitch_limit_deg < 90
            or not math.isfinite(outward_roll_limit_deg)
            or not 0 <= outward_roll_limit_deg <= roll_limit_deg):
        raise ValueError('Finite non-inverting posture limits required')
    rigs = {side: Skeleton(side, scale=float(scale)) for side in ('L', 'R')}
    rows = []
    for index, frame in enumerate(frames):
        if set(frame.get('hands', {})) != set(rigs):
            raise ValueError('Both hands must be present for posture review')
        for side, sk in rigs.items():
            hand = frame['hands'][side]
            root = hand['root']
            rotation, position = np.asarray(root['rot'], float), np.asarray(root['pos'], float)
            angles = hand['angles']
            if (rotation.shape != (3, 3) or position.shape != (3,)
                    or not np.isfinite(rotation).all() or not np.isfinite(position).all()
                    or not all(math.isfinite(float(v)) for values in angles.values() for v in values.values())
                    or not np.allclose(rotation @ rotation.T, np.eye(3), atol=1e-5, rtol=0)
                    or np.linalg.det(rotation) <= 0):
                raise ValueError('Invalid exported hand transform/angles')
            # Invert the exported rest basis; do not count its precision error
            # as a physical wrist roll.
            world = rotation @ np.linalg.inv(sk.R0['wrist'])
            across, forward, up = [world @ axis for axis in sk.rest_frame]
            roll = math.degrees(math.atan2(across[2], up[2]))
            pitch = math.degrees(math.atan2(-forward[2], np.linalg.norm(forward[:2])))
            # Across points thumb->little on BOTH hands. Positive roll lifts
            # that edge and exposes the palm outward, regardless of L/R/yaw.
            outward = roll > outward_roll_limit_deg + 1e-3
            rotations, _, _ = sk.fk(rotation, position, angles)
            bone = 'finger1-3'
            sign = 1. if sk.R0[bone][:, 2] @ -sk.rest_frame[2] > 0 else -1.
            pad_direction = sign * rotations[bone][:, 2]
            pad_up = float(pad_direction[2] / np.linalg.norm(pad_direction))
            activation = hand['activation'][0]
            if not math.isfinite(activation) or not 0 <= activation <= 1:
                raise ValueError('Invalid thumb contact activation')
            active = hand['assigned_keys'][0] is not None and activation > .05
            rows.append(dict(frame=index, side=side, time=float(frame['t']),
                roll_deg=roll, pitch_deg=pitch, thumb_pad_up=pad_up, thumb_active=active,
                outward_roll_invalid=outward,
                wrist_invalid=outward or abs(roll) > roll_limit_deg + 1e-3 or abs(pitch) > pitch_limit_deg + 1e-3,
                thumb_invalid=active and pad_up > -.05 + 1e-6))
    bad = [r for r in rows if r['wrist_invalid'] or r['thumb_invalid']]
    return dict(passed=not bad, frames=len(frames), hand_frames=len(rows),
        wrist_violations=sum(r['wrist_invalid'] for r in rows),
        outward_roll_frames=sum(r['outward_roll_invalid'] for r in rows),
        nail_side_thumb_frames=sum(r['thumb_invalid'] for r in rows),
        active_thumb_frames=sum(r['thumb_active'] for r in rows),
        max_abs_roll_deg=max(abs(r['roll_deg']) for r in rows),
        max_outward_roll_deg=max(0., max(r['roll_deg'] for r in rows)),
        max_abs_pitch_deg=max(abs(r['pitch_deg']) for r in rows),
        max_active_thumb_pad_up=max((r['thumb_pad_up'] for r in rows if r['thumb_active']), default=None),
        limits=dict(roll_deg=roll_limit_deg, outward_roll_deg=outward_roll_limit_deg,
                    pitch_deg=pitch_limit_deg, thumb_pad_up_max=-.05),
        failures=bad[:40], performance_accepted=False,
        scope='Exported wrist/thumbnail-side check only; skin contact, clipping and naturalness are not accepted')
