"""Opt-in exact-real quintic position/velocity/acceleration hard subgrade.

No geometry or synthesis. Input binary64 endpoints, duration and limits are
frozen exact reals; subsequent arithmetic is outward rounded. Root coordinates
are translations, not Euler angles. Never substitutes numerical root finding.
"""
import math

import numpy as np
from mpmath.ctx_iv import MPIntervalContext

from .interval_contact import ContactIntervals


class KinematicIntervals(ContactIntervals):
    def __init__(self, limits, *, dps=30):
        if type(dps) is not int or not 20 <= dps <= 100:
            raise ValueError('integer precision in [20,100] required')
        self.iv = MPIntervalContext()
        self.iv.dps = dps
        self.limits = limits
        self.lower, self.upper, self.speed, self.acceleration = (
            np.asarray(x, float) for x in
            (limits.lower, limits.upper, limits.speed, limits.acceleration))
        arrays = (self.lower, self.upper, self.speed, self.acceleration)
        if (any(x.ndim != 1 or len(x) < 3 or not np.isfinite(x).all() for x in arrays)
                or len({x.shape for x in arrays}) != 1
                or np.any(self.lower >= self.upper)
                or np.any(self.speed <= 0) or np.any(self.acceleration <= 0)
                or not all(math.isfinite(x) and x > 0 for x in
                           (limits.root_speed, limits.root_acceleration))):
            raise ValueError('finite ordered bounds and positive rates required')

    def derivative(self, controls, duration):
        h = duration if hasattr(duration, '_mpi_') else self.s(duration)
        return [[(len(row)-1)*(b-a)/h for a, b in zip(row, row[1:])]
                for row in controls]

    def margins(self, controls, duration):
        q = self.box(controls)
        velocities = self.derivative(controls, duration)
        v = self.box(velocities)
        a = self.box(self.derivative(velocities, duration))
        result = {}
        for j, (pos, speed, acceleration) in enumerate(zip(q, v, a)):
            result[f'position_lower:{j}'] = pos-self.s(self.lower[j])
            result[f'position_upper:{j}'] = self.s(self.upper[j])-pos
            for name, value, bound in (('speed', speed, self.speed[j]),
                                       ('acceleration', acceleration, self.acceleration[j])):
                result[f'{name}_lower:{j}'] = self.s(bound)+value
                result[f'{name}_upper:{j}'] = self.s(bound)-value
        for name, values, bound in (('root_speed_squared', v, self.limits.root_speed),
                                    ('root_acceleration_squared', a, self.limits.root_acceleration)):
            result[name] = self.s(bound)**2-sum(x**2 for x in values[:3])
        return result

    def classify(self, controls, duration, *, max_depth=24, max_cells=8191):
        if (not math.isfinite(duration) or duration <= 0
                or type(max_depth) is not int or not 0 <= max_depth <= 40
                or type(max_cells) is not int or max_cells < 1
                or len(controls) != len(self.lower)
                or any(len(row) != 6 for row in controls)):
            raise ValueError('full finite quintic, positive duration and valid budget required')
        try:
            if not all(math.isfinite(float(v.a)) and math.isfinite(float(v.b))
                       for row in controls for v in row):
                raise ValueError('finite interval controls required')
        except (AttributeError, TypeError, OverflowError) as e:
            raise ValueError('interval controls required') from e
        stack, leaves, evaluated = [(controls, 0., 1., 0)], [], 0
        while stack:
            c, lo, hi, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='cell_budget'))
                continue
            evaluated += 1
            # Subcurve derivatives use its physical duration, not the full h.
            h = self.s(duration)*self.s(hi-lo)
            margins = self.margins(c, h)
            if all(v.a >= 0 for v in margins.values()):
                leaves.append(dict(start=lo, end=hi, status='certified', reason='all_kinematic_gates'))
                continue
            # Midpoint position, first derivative and second derivative need
            # their respective control nets. Repeated constant position controls
            # would wrongly erase derivatives at a witness.
            nets = [c]
            for _ in range(2):
                nets.append(self.derivative(nets[-1], h))
            midpoint = [self.midpoint(net) for net in nets]
            failed = {}
            for j in range(len(self.lower)):
                pos, vel, acc = (x[j] for x in midpoint)
                point_margins = {
                    f'position_lower:{j}': pos-self.s(self.lower[j]),
                    f'position_upper:{j}': self.s(self.upper[j])-pos,
                    f'speed_lower:{j}': self.s(self.speed[j])+vel,
                    f'speed_upper:{j}': self.s(self.speed[j])-vel,
                    f'acceleration_lower:{j}': self.s(self.acceleration[j])+acc,
                    f'acceleration_upper:{j}': self.s(self.acceleration[j])-acc}
                for name, v in point_margins.items():
                    if v.b < 0:
                        failed[name] = [math.nextafter(float(v.a), -math.inf),
                                        math.nextafter(float(v.b), math.inf)]
            for name, values, bound in (
                    ('root_speed_squared', midpoint[1], self.limits.root_speed),
                    ('root_acceleration_squared', midpoint[2], self.limits.root_acceleration)):
                v = self.s(bound)**2-sum(x**2 for x in values[:3])
                if v.b < 0:
                    failed[name] = [math.nextafter(float(v.a), -math.inf),
                                    math.nextafter(float(v.b), math.inf)]
            if failed:
                leaves.append(dict(start=lo, end=hi, status='witnessed_violation',
                    reason='kinematic_gate', witness_fraction=(lo+hi)/2, failing_margins=failed))
            elif depth >= max_depth:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='depth_budget'))
            else:
                left, right = self.split(c)
                mid = (lo+hi)/2
                stack.extend([(right, mid, hi, depth+1), (left, lo, mid, depth+1)])
        fractions = {s: sum(c['end']-c['start'] for c in leaves if c['status'] == s)
                     for s in ('certified', 'witnessed_violation', 'unresolved')}
        status = ('witnessed_violation' if fractions['witnessed_violation'] else
                  'unresolved' if fractions['unresolved'] else 'certified')
        return dict(status=status, evaluated_cells=evaluated,
                    cells=sorted(leaves, key=lambda c: c['start']), partition_fraction=fractions)
