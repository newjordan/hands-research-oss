"""Opt-in C2 duty-window paths in native anatomical coordinates.

Unlike post-filtering angles, these shared spline coefficients can participate
in finite-skin/contact constraints. A correction has zero position, velocity
and acceleration at the window ends. The TOTAL path is C2 only because its base
is C2; a correction must never be attached to piecewise-linear source motion.
The ``total`` mode instead fits a coarse cubic TOTAL hand path, not an additive
smooth patch over native chatter. Both modes have diagnostic rest endpoints,
NOT certified joins to the surrounding source. No production controller imports
this module. Geometry, original physical note duty and comfort are separate.
"""
import math

import numpy as np
from scipy.interpolate import BSpline
from scipy.spatial.transform import Rotation

from .c2_path import C2HandPath, hull_distance_lower
from .skin_contact import continuous_elbow
from ..performer import UPPER_ARM, FOREARM


class DutySpline:
    """Low-dimensional all-digit/root correction, with exact base endpoint jets.

    Cubic B-spline end coefficients 0..2 and -3..-1 are identically zero. Free
    coefficients use mm for root translation and radians for rotation/joints.
    One fixed raw calibration basis is retained, never normalized/resized.
    Shoulder, elbow bend reference, activations, assignments and clock come from
    the base. All material vertices still move only through anatomical skinning.
    """
    def __init__(self, rig, frames, controls=9, mode='correction'):
        if type(controls) is not int or controls < 7:
            raise ValueError('At least seven controls and one free coefficient required')
        self.base = C2HandPath(rig, frames)
        self.rig = rig
        self.times = self.base.curve.times
        self.start, self.end = self.times[[0, -1]]
        self.width = self.base.q_end
        self.controls = controls
        self.free = np.arange(3, controls-3)
        internal = np.linspace(self.start, self.end, controls-2)[1:-1]
        self.knots = np.r_[np.repeat(self.start, 4), internal, np.repeat(self.end, 4)]
        coefficients = np.eye(controls)[:, self.free]
        self.basis = BSpline(self.knots, coefficients, 3, extrapolate=False)
        self.scale = np.r_[np.full(3, .001), np.ones(self.width-3)]
        self.seed = np.zeros((len(self.free), self.width)).ravel()
        self.breaks = np.unique(np.r_[self.times, internal])
        if mode not in ('correction', 'total'):
            raise ValueError('Known total/correction parameterization required')
        self.mode = mode
        self.guide = None
        if mode == 'total':
            # TOTAL coordinates, not a smooth patch over a jagged native base.
            # This rest boundary is a diagnostic, NOT a certified source join.
            greville = np.array([self.knots[i+1:i+4].mean() for i in range(controls)])
            values = np.array([self.base.curve.at(float(t))[:self.width] for t in greville])
            values[:3] = self.base.curve.at(self.start)[:self.width]
            values[-3:] = self.base.curve.at(self.end)[:self.width]
            self.guide = BSpline(self.knots, values, 3, extrapolate=False)

    def coefficients(self, parameters):
        z = np.asarray(parameters, float)
        if z.shape != self.seed.shape or not np.isfinite(z).all():
            raise ValueError('Finite spline coordinates of the exact shape required')
        return z.reshape(len(self.free), self.width)*self.scale

    def coordinates(self, time, parameters, derivative=0):
        if type(derivative) is not int or not 0 <= derivative <= 3:
            raise ValueError('Derivative order 0..3 required')
        y = self.base.curve.at(time, derivative).copy()
        if self.guide is not None:
            y[:self.width] = self.guide(time, nu=derivative)
        y[:self.width] += self.basis(time, nu=derivative)@self.coefficients(parameters)
        return y

    def bounds(self):
        """Hard coefficient anatomy for total cubic; no anatomical clamping."""
        budget = np.r_[np.full(3,20.), np.full(3,.3), np.full(self.width-6,.6)]
        lo = np.tile(-budget, (len(self.free),1))
        hi = np.tile(budget, (len(self.free),1))
        if self.guide is not None:
            values = self.guide.c[self.free]
            # A coordinate box inside the guarded SO(3) chart ball. This is a
            # parameterization validity condition, not a comfort threshold.
            chart = (.5-1e-8)/np.sqrt(3.)
            lo[:,3:6] = np.maximum(lo[:,3:6], -chart-values[:,3:6])
            hi[:,3:6] = np.minimum(hi[:,3:6], chart-values[:,3:6])
            lo[:,6:] = np.maximum(lo[:,6:], self.rig.lo-values[:,6:])
            hi[:,6:] = np.minimum(hi[:,6:], self.rig.hi-values[:,6:])
        if np.any(lo >= hi):
            raise ValueError('No nonempty hard native coefficient interval')
        return lo.ravel(), hi.ravel()

    def at(self, time, parameters):
        # The base supplies the complete source context, including discrete note
        # identities, rather than interpolating identity as a numeric channel.
        frame = self.base.at(time)
        y = self.coordinates(time, parameters)
        if time in (self.start, self.end):
            if np.any(self.basis(time) != 0.):
                raise AssertionError('Endpoint position changed')
            return frame
        q = y[6:self.width]
        if np.any(q < self.rig.lo-1e-8) or np.any(q > self.rig.hi+1e-8):
            raise ValueError('Emitted joints exceed native anatomy')
        if np.linalg.norm(y[3:6]) >= .5:
            raise ValueError('Emitted rotation leaves the guarded chart')
        rotation = Rotation.from_rotvec(y[3:6]).as_matrix()@self.base.reference
        x = np.r_[y[:3], np.zeros(3), q]
        _, _, points = self.rig.points(x, rotation)
        reference = y[self.width+3:self.width+6]
        shoulder = y[self.width:self.width+3]
        delta = y[:3]-shoulder
        reach = np.linalg.norm(delta)
        if not abs(UPPER_ARM-FOREARM)+1e-8 < reach < UPPER_ARM+FOREARM-1e-8:
            raise ValueError('Emitted arm leaves fixed two-bone reach')
        axis = delta/reach
        radial = reference-shoulder
        if np.linalg.norm(radial-axis*(radial@axis)) <= 1e-8:
            raise ValueError('Emitted elbow bend plane is singular')
        elbow = continuous_elbow(shoulder, y[:3], reference)
        side = self.rig.side
        hand = frame['hands'][side]
        hand.update(wrist=y[:3].tolist(), angles=self.rig.angles(x),
                    fingers=np.asarray(points).tolist(),
                    pads=np.asarray(self.rig.effectors(points, self.rig._rots)).tolist(),
                    elbow=elbow.tolist())
        hand['root'].update(pos=y[:3].tolist(), rot=rotation.tolist())
        frame['body']['elbows'][side] = elbow.tolist()
        return frame

    def bezier_hulls(self, parameters):
        """Exact degree-5 control hulls of TOTAL coordinates on union intervals.

        The base is quintic and correction is cubic. Splitting at both sets of
        knots makes Taylor-to-Bernstein conversion exact, not dense sampling.
        """
        coefficients = self.coefficients(parameters)
        hulls = []
        for left, right in zip(self.breaks, self.breaks[1:]):
            midpoint = (left+right)/2
            index = min(int(np.searchsorted(self.times, midpoint, side='right')-1), len(self.times)-2)
            native_left, native_right = self.times[index:index+2]
            h = native_right-native_left
            fraction = (left-native_left)/h
            power = self.base.curve.coefficients[index]
            shifted = []
            for order in range(6):
                derivative = np.zeros(power.shape[1])
                for degree in range(order, 6):
                    derivative += (math.factorial(degree)/math.factorial(degree-order)
                                   *power[degree]*fraction**(degree-order)/h**order)
                if self.guide is not None:
                    derivative[:self.width] = self.guide(left, nu=order) if order <= 3 else 0.
                if order <= 3:
                    derivative[:self.width] += self.basis(left, nu=order)@coefficients
                shifted.append(derivative*(right-left)**order/math.factorial(order))
            shifted = np.array(shifted)
            hulls.append(np.array([sum(shifted[j]*math.comb(k,j)/math.comb(5,j)
                                            for j in range(k+1)) for k in range(6)]))
        return np.array(hulls)

    def endpoint_jet_residuals(self, parameters):
        return {str(order): float(max(np.max(abs(self.coordinates(t, parameters, order)
                                                  -self.base.curve.at(t, order)))
                                      for t in (self.start, self.end))) for order in range(3)}

    def certificate(self, parameters):
        """Sufficient continuous joint/chart/arm bounds; NOT skin clearance."""
        controls = self.bezier_hulls(parameters)
        q = controls[:, :, 6:self.width]
        q_slack = min(float(np.min(q-self.rig.lo)), float(np.min(self.rig.hi-q)))
        chart = float(np.linalg.norm(np.max(abs(controls[:, :, 3:6]), axis=(0,1))))
        d = controls[:, :, :3]-controls[:, :, self.width:self.width+3]
        e = controls[:, :, self.width+3:self.width+6]-controls[:, :, self.width:self.width+3]
        lower = hull_distance_lower(d)
        upper = np.linalg.norm(d, axis=2).max(axis=1)
        cross = np.zeros((len(d), 11, 3))
        for i in range(6):
            for j in range(6):
                cross[:, i+j] += (math.comb(5,i)*math.comb(5,j)/math.comb(10,i+j)
                                     *np.cross(d[:,i],e[:,j]))
        bend = hull_distance_lower(cross)/upper
        jets = self.endpoint_jet_residuals(parameters)
        velocity = 5*np.diff(controls,axis=1)/np.diff(self.breaks)[:,None,None]
        rate = float(np.max(abs(velocity[:,:,6:self.width])))
        passed = bool(q_slack >= -1e-8 and chart < .5
                      and np.all(lower > abs(UPPER_ARM-FOREARM)+1e-8)
                      and np.all(upper < UPPER_ARM+FOREARM-1e-8) and np.all(bend > 1e-8)
                      and max(jets.values()) < 1e-9)
        return dict(continuous_sufficient_kinematic_bounds=passed,
            joint_hull_slack_rad=q_slack, rotation_chart_norm_bound_rad=chart,
            reach_lower_m=lower.tolist(), reach_upper_m=upper.tolist(),
            elbow_radial_lower_m=bend.tolist(), endpoint_correction_jet_residuals=jets,
            base_join_residuals=self.base.curve.join_residuals(),
            continuous_joint_rate_bound=bool(rate <= 12.+1e-8),
            joint_velocity_hull_max_rad_s=rate,
            total_selected_hand_c2_interior=passed, fixed_limb_lengths_m=[UPPER_ARM,FOREARM],
            rest_boundary_diagnostic_only=True, source_joins_certified=False,
            skin_clearance_certified=False, comfort_validated=False)
