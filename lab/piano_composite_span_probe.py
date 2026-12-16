"""Saved-coefficient nonlinear compensation probe, no generator path call.

Dense sites locate candidate witnesses only. No point/dense success constitutes
whole-span clearance. Serializes rational u witnesses for outward replay.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import numpy as np
from blockout.rig.thumb_compensation import thumb_pad_jets
from blockout.rig.thumb_envelope import thumb_instrument_margins
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL


def evaluate(c, u, h, order):
    c = np.asarray(c, float)
    for _ in range(order): c = c[1:]*np.arange(1, len(c))[:, None]/h
    return np.polynomial.polynomial.polyval(u, c).T


def run(bundle, out, nodes=4097):
    if out.exists(): raise FileExistsError(out)
    if nodes < 2: raise ValueError('two or more sites')
    g = graph_from_protocol(json.loads(PROTOCOL.read_text()))
    row = json.loads((bundle/'PROPOSAL_0.json').read_text()); inp = json.loads((bundle/'INPUT.json').read_text())
    for p, h in json.loads((bundle/'SOURCES.json').read_text()).items():
        if hashlib.sha256(Path(p).read_bytes()).hexdigest() != h: raise ValueError('stale source: '+p)
    cs = row['angular_coefficients']; ds = row['depth_coefficients']; knots = inp['knots']
    eq = np.array(cs[0])[0:1]; zero = np.zeros_like(eq)
    ep = thumb_pad_jets(g.rig, g.rotation, eq, zero, zero)[0]
    wx, wy = np.array(inp['pad_xy'])-ep[0, :2]
    key = g.keyboard[69]; ly = .010/key['l']; rows = []
    for i, (c, d, h) in enumerate(zip(cs, ds, np.diff(knots))):
        u = np.linspace(0, 1, nodes)
        Q, V, A = [evaluate(c, u, h, k) for k in range(3)]
        D, DV, DA = [evaluate(d, u, h, k)[:, 0]/inp['travel'] for k in range(3)]
        P, PV, PA = thumb_pad_jets(g.rig, g.rotation, Q, V, A)
        lever = .010*(key['y0']+key['l']-P[:, 1]-wy)/key['l']
        W = np.tile([wx, wy, 0.], (nodes, 1)); W[:, 2] = key['top']-D*lever-P[:, 2]
        WV = -DV*lever+D*ly*PV[:, 1]-PV[:, 2]
        WA = -DA*lever+2*DV*ly*PV[:, 1]+D*ly*PA[:, 1]-PA[:, 2]
        b, upper = thumb_instrument_margins(g, Q, W, P+W)
        def extreme(values, minimum=False):
            index = int(np.argmin(values) if minimum else np.argmax(values))
            return dict(value=float(values[index]), fraction=str(Fraction(index, nodes-1)))
        rows.append(dict(span=i, wrist_speed=extreme(abs(WV)), wrist_acceleration=extreme(abs(WA)),
            bed_residual_margin=extreme(b.min(axis=1), True), upper_margin=extreme(upper.min(axis=1), True),
            max_joint_acceleration=float(abs(A).max())))
    result = dict(schema='saved-composite-dense-probe/v1', sites_per_span=nodes, rows=rows,
                  proposal_sha256=hashlib.sha256((bundle/'PROPOSAL_0.json').read_bytes()).hexdigest(),
                  continuous_admission=False, performance_accepted=False)
    out.write_text(json.dumps(result, indent=2)+'\n'); print(json.dumps(result, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True); p.add_argument('--nodes', type=int, default=4097)
    a = p.parse_args(); run(a.bundle, a.out, a.nodes)
