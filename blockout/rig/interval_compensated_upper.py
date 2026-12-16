"""Continuous upper-key subgrade for the saved compensated thumb family.

Research only. Reuses native QA ownership/give/heightfield predicates, NEVER
assumes that an allowed pitch is owned. Other digits/keys are absent in this
local isolated-thumb policy. No production admission, dynamics or roundoff proof.
"""
from .interval_centered_thumb import CenteredThumbIntervals
from .interval_upper import UpperKeyIntervals
from .interval_taylor import intersect


class CompensatedUpperIntervals(CenteredThumbIntervals):
    def __init__(self, graph, inp, *, dps=35):
        super().__init__(graph, inp, dps=dps)
        self.upper = UpperKeyIntervals(graph.rig, graph.rotation, graph.keyboard,
                                       graph.piano, dps=dps)
        # All operations, including the inherited heightfield, use one context.
        self.upper.iv = self.iv
        self.permitted = None

    def pad_xy(self, boxes):
        s = self.pad.s
        q = [s(x) for x in self.inp['reference']]
        q[:3] = [s(0)]*3
        v, a = [s(0)]*len(q), [s(0)]*len(q)
        for j in range(4):
            q[3+j], v[3+j], a[3+j] = boxes[5*j:5*j+3]
        return self.pad.pad_jet(q, v, a, 0)[:2]

    def state(self, controls):
        if self.anchor is None or len(controls) != 26:
            raise ValueError('bound anchor and 26 derivative/time nets required')
        s = self.pad.s
        boxes, center = self.pad.box(controls), self.pad.midpoint(controls)
        radius = (boxes[-1].b-boxes[-1].a)/2
        tau = self.iv.mpf([-radius.b, radius.b])
        full_pad, mid_pad = self.pad_xy(boxes), self.pad_xy(center)
        xy = [intersect(self.iv, p.x, m.x+m.v*tau+p.a*tau**2/2)+anchor
              for p, m, anchor in zip(full_pad, mid_pad, self.anchor)]
        # Algebraic compensation identity, with the SAME actual-Y lever.
        # Do not divide two independently boxed top-minus-pad/travel values.
        nominal = boxes[20]/s(self.inp['travel'])
        lever = s(.010)*(s(self.key['y0'])+s(self.key['l'])-xy[1])/s(self.key['l'])
        pad = xy+[s(self.key['top'])-nominal*lever]
        own = self.upper.qa_ownership(pad, 69) if self.permitted else (False, False)
        depths = {}
        if own[1]:
            if lever.a >= s(1e-9).b and lever.b <= s(.010).a:
                depth = self.upper.clip(nominal, 0., 1.)
            else:
                # General QA denominator, including clipping and its 1nm floor.
                clipped = self.upper.clip((s(self.key['y0'])+s(self.key['l'])-xy[1])/s(self.key['l']), 0., 1.)*s(.010)
                denom = self.iv.mpf([max(s(1e-9).a, clipped.a), max(s(1e-9).b, clipped.b)])
                depth = self.upper.clip((s(self.key['top'])-pad[2])/denom, 0., 1.)
            depths[69] = depth if own[0] else self.upper.hull([s(0), depth])
        return boxes, center, radius, pad, depths, own

    def evaluate(self, controls, *, mechanical_bed=False):
        if type(self.permitted) is not bool or mechanical_bed:
            raise ValueError('explicit boolean isolated-thumb policy; upper gate only')
        boxes, center, radius, _, depths, own = self.state(controls)
        _, full = self.geometry(boxes[:25])
        _, mid = self.geometry(center[:25])
        from .interval_taylor import centered_enclosure
        allowed = [69 if self.permitted else None, None, None, None, None]
        owners = [own]+[(False, False)]*4
        margins = {}
        for (name, x, y, low, width), (midname, mx, my, ml, _) in zip(full, mid):
            if name != midname:
                raise ValueError('section correspondence mismatch')
            xx, yy, zz = [centered_enclosure(a, b, radius) for a, b in ((x,mx),(y,my),(low,ml))]
            bone, u = name.split(':')
            section = (int(bone[4:]), float(u[1:]), [xx, yy, zz], zz, width)
            margins['upper:'+name] = self.upper.section_margin(
                0, section, self.g.spec.environment_tolerance, depths, allowed, owners)
        return margins

    def classify(self, controls, *, permitted, max_cells=511, max_depth=24):
        if type(permitted) is not bool:
            raise ValueError('explicit boolean permission required')
        self.permitted = permitted
        result = super().classify(controls, max_cells=max_cells, max_depth=max_depth,
                                  mechanical_bed=False)
        result['allowed'] = [69 if permitted else None, None, None, None, None]
        return result
