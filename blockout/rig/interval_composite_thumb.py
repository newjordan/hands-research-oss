"""Saved polynomial thumb / nonlinear compensated wrist continuous subgrades.

Opt-in frozen-binary64 exact-real research. Never fits a polynomial to wrist.
All position/velocity/acceleration nets originate in EXACT saved coefficients.
Interval boxes may lose dependencies; poles and exhausted budgets stay unresolved.
This does not grade upper surfaces, ownership, joins, other digits or a passage.
"""
from fractions import Fraction as F
import math
from .interval_pad_acceleration import PadAccelerationIntervals
from .interval_keybed import KeybedIntervals


def exact(x):
    return F.from_float(float(x))


def derivative(c, h):
    return [i*c[i]/h for i in range(1, len(c))]


def power_bernstein(c):
    n = len(c)-1
    return [sum((c[k]*F(math.comb(i, k), math.comb(n, k)) for k in range(i+1)), F(0)) for i in range(n+1)]


class CompositeThumbIntervals:
    def __init__(self, graph, inp, *, dps=50):
        if (inp.get('depth_model') != 'dimensionless_depth_times_actual_y_lever'
                or inp.get('wrist_xy_model') != 'constant_xy_from_entry_pad_offset'
                or graph.by_id[15].pitch != 69 or inp['travel'] <= 0):
            raise ValueError('only the declared variable-lever constant-wrist-XY model is supported')
        self.g, self.inp = graph, inp
        self.pad = PadAccelerationIntervals(graph.rig, graph.rotation, graph.keyboard, dps=dps)
        self.bed = KeybedIntervals(graph.rig, graph.rotation, graph.keyboard, graph.piano, dps=dps)
        self.iv = self.pad.iv
        self.key = graph.keyboard[69]
        self.anchor = None

    def rat(self, x):
        return self.iv.mpf(x.numerator)/self.iv.mpf(x.denominator)

    def controls(self, angular, depth, h):
        h = exact(h)
        if h <= 0 or len(angular) != 6 or any(len(r) != 4 for r in angular) or len(depth) != 6:
            raise ValueError('four quintic angle channels and a quintic depth channel required')
        channels = [list(map(exact, row)) for row in zip(*angular)] + [list(map(exact, depth))]
        result = []
        for row in channels:
            for _ in range(3):
                result.append([self.rat(x) for x in power_bernstein(row)])
                row = derivative(row, h)
        return result

    def set_anchor(self, first_angular):
        q = [self.pad.s(x) for x in self.inp['reference']]
        q[:3] = [self.pad.s(0)]*3
        q[3:7] = [self.pad.s(x) for x in first_angular[0]]
        zero = [self.pad.s(0)]*len(q)
        p = self.pad.pad_jet(q, zero, zero, 0)
        self.anchor = [self.pad.s(self.inp['pad_xy'][i])-p[i].x for i in range(2)]

    def evaluate(self, controls, *, mechanical_bed=True):
        if self.anchor is None:
            raise ValueError('entry anchor must be bound first')
        ci, iv, s = self.pad, self.iv, self.pad.s
        boxes = ci.box(controls)
        q = [s(x) for x in self.inp['reference']]; q[:3] = [s(0)]*3
        v = [s(0)]*len(q); a = v.copy()
        for j in range(4):
            q[3+j], v[3+j], a[3+j] = boxes[3*j:3*j+3]
        p = ci.pad_jet(q, v, a, 0)
        d, dv, da = [x/s(self.inp['travel']) for x in boxes[12:15]]
        wx, wy = self.anchor
        lever = s(.010)*(s(self.key['y0'])+s(self.key['l'])-p[1].x-wy)/s(self.key['l'])
        ly = s(.010)/s(self.key['l'])
        wp = [wx, wy, s(self.key['top'])-d*lever-p[2].x]
        wv = -dv*lever+d*ly*p[1].v-p[2].v
        wa = -da*lever+2*dv*ly*p[1].v+d*ly*p[1].a-p[2].a
        # Only wrist z moves; x/y are fixed by the bound declared family.
        margins = dict(wrist_speed=s(self.g.spec.wrist_speed)-abs(wv),
                       wrist_acceleration=s(self.g.spec.wrist_acceleration)-abs(wa))
        if mechanical_bed:
            q[:3] = wp
            margins.update({'bed:'+name: value for name, value in
                            self.bed.margins(q, 0, self.g.spec.environment_tolerance).items()})
        return margins

    def classify(self, controls, *, max_cells=2047, max_depth=24, mechanical_bed=True):
        if type(max_cells) is not int or max_cells < 1 or type(max_depth) is not int or not 0 <= max_depth <= 40:
            raise ValueError('positive cell budget and bounded depth required')
        # Dyadic rational endpoints are exact binary64 throughout this depth.
        stack = [(controls, 0., 1., 0)]; leaves = []; evaluated = 0
        while stack:
            net, lo, hi, depth = stack.pop()
            if evaluated >= max_cells:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason='cell_budget')); continue
            evaluated += 1
            try:
                values = self.evaluate(net, mechanical_bed=mechanical_bed)
                if all(x.a >= 0 for x in values.values()):
                    leaves.append(dict(start=lo, end=hi, status='certified',
                        lower_margins={k: math.nextafter(float(x.a), -math.inf) for k, x in values.items()})); continue
                if depth >= max_depth:
                    leaves.append(dict(start=lo, end=hi, status='unresolved', reason='depth_budget')); continue
                left, right = self.pad.split(net)
                midvalues = self.evaluate([[x] for x in self.pad.midpoint(net)], mechanical_bed=mechanical_bed)
                failed = {k: [math.nextafter(float(x.a), -math.inf), math.nextafter(float(x.b), math.inf)]
                          for k, x in midvalues.items() if x.b < 0}
                if failed:
                    leaves.append(dict(start=lo, end=hi, status='witnessed_violation',
                                       witness_fraction=(lo+hi)/2, failed_margins=failed)); continue
                mid = (lo+hi)/2
                stack.extend([(right, mid, hi, depth+1), (left, lo, mid, depth+1)])
            except (ValueError, ZeroDivisionError, OverflowError) as exc:
                leaves.append(dict(start=lo, end=hi, status='unresolved', reason=type(exc).__name__, detail=str(exc)))
        leaves.sort(key=lambda row: row['start'])
        if not leaves or leaves[0]['start'] != 0 or leaves[-1]['end'] != 1 or any(a['end'] != b['start'] for a, b in zip(leaves, leaves[1:])):
            raise ValueError('invalid covering partition')
        fractions = {status: sum(row['end']-row['start'] for row in leaves if row['status'] == status)
                     for status in ('certified', 'unresolved', 'witnessed_violation')}
        status = 'witnessed_violation' if fractions['witnessed_violation'] else 'unresolved' if fractions['unresolved'] else 'certified'
        return dict(status=status, evaluated_cells=evaluated, partition_fraction=fractions, cells=leaves)
