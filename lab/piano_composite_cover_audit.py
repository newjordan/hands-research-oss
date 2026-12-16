"""Independent rational-point containment / complete-partition audit of a cover.

Does not call CompositeThumbIntervals or its Bernstein construction/evaluator.
Checks all partition endpoints/counts and bounded selected certified-leaf points.
This is a research spot replay, not complete independent recertification.
"""
import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import numpy as np
from blockout.rig.interval_pad_acceleration import PadAccelerationIntervals
from blockout.rig.interval_keybed import KeybedIntervals
from lab.piano_free_entry_replay import exact, at, deriv, rat
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL


def run(bundle, cover_path, out):
    if out.exists(): raise FileExistsError(out)
    cover = json.loads(cover_path.read_text()); sources = json.loads((bundle/'SOURCES.json').read_text())
    for path, h in sources.items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != h or hashlib.sha256((bundle/'sources'/h).read_bytes()).hexdigest() != h:
            raise ValueError('stale bundle source: '+path)
    for path, h in cover['bindings'].items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != h:
            raise ValueError('stale covering source: '+path)
    row = json.loads((bundle/'PROPOSAL_0.json').read_text()); inp = json.loads((bundle/'INPUT.json').read_text())
    g = graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ci = PadAccelerationIntervals(g.rig, g.rotation, g.keyboard, dps=75)
    bed = KeybedIntervals(g.rig, g.rotation, g.keyboard, g.piano, dps=75)
    cs = [[[exact(x) for x in c] for c in np.array(part).T] for part in row['angular_coefficients']]
    ds = [[exact(x[0]) for x in part] for part in row['depth_coefficients']]
    steps = [exact(b-a) for a, b in zip(inp['knots'], inp['knots'][1:])]
    q0 = [ci.s(x) for x in inp['reference']]; q0[:3] = [ci.s(0)]*3
    q0[3:7] = [rat(ci.iv, c[0]) for c in cs[0]]; zero = [ci.s(0)]*len(q0)
    ep = ci.pad_jet(q0, zero, zero, 0)
    wx, wy = [ci.s(inp['pad_xy'][j])-ep[j].x for j in range(2)]
    key = g.keyboard[69]; ly = ci.s(.010)/ci.s(key['l'])
    def margins(i, u):
        h = steps[i]; q = [ci.s(x) for x in inp['reference']]; q[:3] = [ci.s(0)]*3
        v = zero.copy(); a = zero.copy()
        for j, c in enumerate(cs[i]):
            q[3+j] = rat(ci.iv, at(c, u)); v[3+j] = rat(ci.iv, at(deriv(c, h), u)); a[3+j] = rat(ci.iv, at(deriv(deriv(c, h), h), u))
        d, dv, da = [rat(ci.iv, at(c, u))/ci.s(inp['travel']) for c in [ds[i], deriv(ds[i], h), deriv(deriv(ds[i], h), h)]]
        p = ci.pad_jet(q, v, a, 0)
        lever = ci.s(.010)*(ci.s(key['y0'])+ci.s(key['l'])-p[1].x-wy)/ci.s(key['l'])
        wv = -dv*lever+d*ly*p[1].v-p[2].v
        wa = -da*lever+2*dv*ly*p[1].v+d*ly*p[1].a-p[2].a
        result = dict(wrist_speed=ci.s(g.spec.wrist_speed)-abs(wv), wrist_acceleration=ci.s(g.spec.wrist_acceleration)-abs(wa))
        q[:3] = [wx, wy, ci.s(key['top'])-d*lever-p[2].x]
        if cover['mechanical_bed_included']:
            result.update({'bed:'+name: x for name, x in bed.margins(q, 0, g.spec.environment_tolerance).items()})
        return result
    checks = 0; points = 0; partitions = []; selected = []
    for part in cover['rows']:
        i = part['span']; cells = part['cells']; cursor = F(0); fractions = Counter()
        for cell in cells:
            lo, hi = exact(cell['start']), exact(cell['end'])
            if lo != cursor or hi <= lo or hi > 1: raise ValueError('partition gap/overlap/empty')
            fractions[cell['status']] += hi-lo; cursor = hi
        if cursor != 1: raise ValueError('incomplete partition')
        for status, value in part['partition_fraction'].items():
            if exact(value) != fractions[status]: raise ValueError('partition sum mismatch')
        good = [cell for cell in cells if cell['status'] == 'certified']
        indices = sorted(set([0, len(good)//4, len(good)//2, 3*len(good)//4, len(good)-1])) if good else []
        for idx in indices:
            cell = good[idx]; lo, hi = exact(cell['start']), exact(cell['end'])
            for u in [lo, (lo+hi)/2, hi]:
                values = margins(i, u); points += 1
                if set(values) != set(cell['lower_margins']): raise ValueError('predicate mismatch')
                for name, lower in cell['lower_margins'].items():
                    if values[name].a < ci.s(lower).b: raise ValueError('certified lower bound not contained: '+name)
                    checks += 1
            selected.append(dict(span=i, start=cell['start'], end=cell['end']))
        partitions.append(dict(span=i, cells=len(cells), certified_cells=len(good), partition_exact='1', fractions={k:str(v) for k,v in fractions.items()}))
    paths = [Path(__file__).relative_to(Path.cwd()), cover_path, bundle/'PROPOSAL_0.json', bundle/'INPUT.json']
    result = dict(schema='composite-cover-independent-spot-audit/v1', partition_audits=partitions, selected_cells=selected,
                  points_replayed=points, margin_containment_checks=checks, dps=75, mismatches=0,
                  source_bindings_checked=len(sources)+len(cover['bindings']),
                  bindings={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                  scope='bounded certified-leaf point containment; not independent full recertification', performance_accepted=False)
    out.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('selected_cells','bindings')}, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--cover', type=Path, required=True); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); run(a.bundle, a.cover, a.out)
