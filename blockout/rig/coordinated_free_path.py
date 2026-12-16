"""Opt-in native-joint laboratory path; no production controller imports this.

Serializes an actual C2 *joint* interpolant, not merely a smooth sampled pulse.
A bounded source-free thumb/middle correction is zero with two zero derivatives
at the source splice. Source wrist/arm/key/body context is unmodified. Those
context channels retain their existing interpolation and are NOT claimed C2.
"""
import copy
import numpy as np
from scipy.interpolate import make_interp_spline
from .motion import interpolate_complete_frame


def joint_vector(rig, hand):
    return np.asarray([hand['angles'][b][d]
                       for chain in rig.chains for b, d, *_ in chain.dofs], float)


def smoothstep5(x):
    return x*x*x*(10-15*x+6*x*x)


def correction_gate(site, start=61., plateau_start=64., plateau_end=70., end=73.):
    if site <= start or site >= end:
        return 0.
    if site < plateau_start:
        return smoothstep5((site-start)/(plateau_start-start))
    if site > plateau_end:
        return smoothstep5((end-site)/(end-plateau_end))
    return 1.


class CoordinatedFreePath:
    """C2 internal thumb/middle joint path with linear-source boundary jets.

    Caller MUST independently establish these digits have no source obligation
    throughout the correction support, and audit joint bounds/geometry/contact.
    The constructor refuses a visible native assignment/activation but cannot
    infer missing source ledger duties. Not a naturalness or contact certificate.
    """
    def __init__(self, animation, rigs, side='L', digits=(1, 3), begin=61, end=73):
        if len(set(digits)) != len(digits) or not digits or any(d not in range(1, 6) for d in digits):
            raise ValueError('Distinct anatomical digits required')
        if begin < 1 or end+1 >= len(animation['frames']) or end-begin < 4:
            raise ValueError('Need source context on both sides of splice')
        self.animation, self.rigs, self.side = animation, rigs, side
        self.rig = rigs[side]
        self.begin, self.end = begin, end
        self.digits = tuple(digits)
        self.indices = np.concatenate([np.arange(self.rig.sl[d-1], self.rig.sl[d]) for d in digits])
        for frame in animation['frames'][61:74]:
            hand = frame['hands'][side]
            if any(hand['assigned_keys'][d-1] is not None or hand['activation'][d-1] != 0 for d in digits):
                raise ValueError('Cannot relax an assigned/active digit')
        self.q = np.array([joint_vector(self.rig, f['hands'][side]) for f in animation['frames']])
        x = np.arange(begin, end+1, dtype=float)
        y = self.q[begin:end+1, self.indices]
        left = self.q[begin, self.indices]-self.q[begin-1, self.indices]
        right = self.q[end+1, self.indices]-self.q[end, self.indices]
        zero = np.zeros(len(self.indices))
        self.spline = make_interp_spline(x, y, k=5, bc_type=([(1, left), (2, zero)], [(1, right), (2, zero)]))

    def source_frame(self, site):
        i = int(np.floor(site))
        if abs(site-i) < 1e-12:
            return copy.deepcopy(self.animation['frames'][i])
        return interpolate_complete_frame(*self.animation['frames'][i:i+2], float(site-i), self.rigs)

    def at(self, site, offset):
        offset = np.asarray(offset, float)
        if offset.shape != (len(self.indices),) or not np.isfinite(offset).all():
            raise ValueError('Finite selected-joint offset required')
        frame = self.source_frame(site)
        if site <= self.begin or site >= self.end:
            return frame
        hand = frame['hands'][self.side]
        q = joint_vector(self.rig, hand)
        q[self.indices] = self.spline(site)+correction_gate(site)*offset
        if np.any(q < self.rig.lo-1e-9) or np.any(q > self.rig.hi+1e-9):
            raise ValueError('Candidate violates native joint bounds')
        x = np.r_[hand['root']['pos'], np.zeros(3), q]
        _, _, points = self.rig.points(x, np.asarray(hand['root']['rot']))
        hand.update(angles=self.rig.angles(x), fingers=np.asarray(points).tolist(),
                    pads=np.asarray(self.rig.effectors(points, self.rig._rots)).tolist())
        return frame

    def descriptor(self, offset):
        return dict(schema='coordinated-free-joint-spline/v1', side=self.side,
                    digits=list(self.digits), begin=self.begin, end=self.end,
                    offset_rad=np.asarray(offset).tolist(),
                    spline_knots=self.spline.t.tolist(), spline_coefficients=self.spline.c.tolist(),
                    spline_degree=int(self.spline.k), joint_indices=self.indices.tolist(),
                    correction_gate_sites=[61, 64, 70, 73],
                    joint_path_C2_inside_splice=True, full_skin_motion_C2=False,
                    continuous_clearance_certified=False, performance_accepted=False)
