"""Outward replay of saved-composite dense witness candidates.

Reconstructs power curves using exact fractions; no Family/path/vector jets or
float heightfield implementation. Only point evidence, never span admission.
"""
import argparse
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import numpy as np
from blockout.rig.interval_pad_acceleration import PadAccelerationIntervals
from blockout.rig.interval_keybed import KeybedIntervals
from lab.piano_free_entry_replay import exact, deriv, at, rat, bounds
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL


def run(bundle, probe, out):
    if out.exists(): raise FileExistsError(out)
    source = json.loads((bundle/'SOURCES.json').read_text())
    for path, h in source.items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != h: raise ValueError('stale source: '+path)
        if hashlib.sha256((bundle/'sources'/h).read_bytes()).hexdigest() != h: raise ValueError('bad source blob')
    row = json.loads((bundle/'PROPOSAL_0.json').read_text()); inp = json.loads((bundle/'INPUT.json').read_text())
    probes = json.loads(probe.read_text())
    if probes['proposal_sha256'] != hashlib.sha256((bundle/'PROPOSAL_0.json').read_bytes()).hexdigest():
        raise ValueError('probe/proposal binding mismatch')
    g = graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ci = PadAccelerationIntervals(g.rig, g.rotation, g.keyboard, dps=75)
    bed = KeybedIntervals(g.rig, g.rotation, g.keyboard, g.piano, dps=75)
    cs = [[[exact(x) for x in channel] for channel in np.array(c).T] for c in row['angular_coefficients']]
    ds = [[exact(x) for x in np.array(c)[:, 0]] for c in row['depth_coefficients']]
    steps = [exact(float(b-a)) for a, b in zip(inp['knots'], inp['knots'][1:])]
    eq = [ci.s(x) for x in inp['reference']]; eq[:3] = [ci.s(0)]*3
    for j in range(4): eq[j+3] = rat(ci.iv, cs[0][j][0])
    zero = [ci.s(0)]*len(eq); ep = ci.pad_jet(eq, zero, zero, 0)
    wx = ci.s(inp['pad_xy'][0])-ep[0].x; wy = ci.s(inp['pad_xy'][1])-ep[1].x
    key = g.keyboard[69]; ly = ci.s(.010)/ci.s(key['l'])
    def point(i, u):
        q = [ci.s(x) for x in inp['reference']]; q[:3] = [ci.s(0)]*3
        v = zero.copy(); a = zero.copy(); h = steps[i]
        for j, c in enumerate(cs[i]):
            q[3+j] = rat(ci.iv, at(c, u)); v[3+j] = rat(ci.iv, at(deriv(c, h), u))
            a[3+j] = rat(ci.iv, at(deriv(deriv(c, h), h), u))
        pad = ci.pad_jet(q, v, a, 0)
        D, DV, DA = [rat(ci.iv, at(c, u))/ci.s(inp['travel']) for c in (ds[i], deriv(ds[i], h), deriv(deriv(ds[i], h), h))]
        lever = ci.s(.010)*(ci.s(key['y0'])+ci.s(key['l'])-pad[1].x-wy)/ci.s(key['l'])
        wz = ci.s(key['top'])-D*lever-pad[2].x
        wv = -DV*lever+D*ly*pad[1].v-pad[2].v
        wa = -DA*lever+2*DV*ly*pad[1].v+D*ly*pad[1].a-pad[2].a
        q[:3] = [wx, wy, wz]
        return q, wv, wa
    results = []
    for r in probes['rows']:
        i = r['span']; u = F(r['wrist_acceleration']['fraction'])
        q, wv, wa = point(i, u)
        bu = F(r['bed_residual_margin']['fraction']); bq, _, _ = point(i, bu)
        margins = bed.margins(bq, 0, g.spec.environment_tolerance)
        name = min(margins, key=lambda name:float(margins[name].a))
        results.append(dict(span=i, fraction=str(u), wrist_acceleration_mps2=bounds(abs(wa)),
            wrist_acceleration_violated=bool(abs(wa).a > ci.s(15).b),
            wrist_acceleration_point_clear=bool(abs(wa).b <= ci.s(15).a),
            bed_fraction=str(bu), bed_min_section=name, bed_margin_m=bounds(margins[name]),
            bed_point_violation=bool(margins[name].b < 0)))
    bindings = {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (
        bundle/'PROPOSAL_0.json', bundle/'INPUT.json', bundle/'SOURCES.json', probe,
        Path(__file__).relative_to(Path.cwd()), Path('lab/piano_free_entry_replay.py'))}
    result = dict(schema='composite-outward-points/v1', dps=75, rows=results,
                  bundle_source_bindings=len(source), bindings=bindings, source_mismatches=0,
                  continuous_admission=False, performance_accepted=False)
    out.write_text(json.dumps(result, indent=2)+'\n'); print(json.dumps(result, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--probe', type=Path, required=True); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); run(a.bundle, a.probe, a.out)
