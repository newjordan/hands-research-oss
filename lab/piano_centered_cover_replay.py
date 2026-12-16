"""Source/configuration-bound dependency-preserving continuous thumb subgrades.

Historical protocol input hashes are reported, not silently treated as current.
The saved protocol supplies parameters; CURRENT runtime code/data are separately
bound and rechecked. Experimental environment overrides are forbidden here.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import sys

OVERRIDES = ('PIANO_OVR', 'RIG_NO_FURELISE', 'RIG_CAL_PARTS', 'RIG_COMFORT')
# Check before importing native modules whose globals may consume these hooks.
if any(os.environ.get(k) for k in OVERRIDES) or os.environ.get('RIG_WRIST_MODEL', '1') != '1':
    raise ValueError('undeclared native model environment override')

import numpy as np
import mpmath
from blockout.rig.interval_centered_thumb import CenteredThumbIntervals
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_spans(row, inp):
    ac, dc, knots = row['angular_coefficients'], row['depth_coefficients'], inp['knots']
    if not ac or len(ac) != len(dc) or len(knots) != len(ac)+1:
        raise ValueError('nonempty complete angular/depth/knot span correspondence required')
    if any(not math.isfinite(float(t)) for t in knots) or any(b <= a for a, b in zip(knots, knots[1:])):
        raise ValueError('finite strictly increasing knots required')
    for angles, depths in zip(ac, dc):
        if (len(angles) != 6 or any(len(r) != 4 for r in angles)
                or len(depths) != 6 or any(len(r) != 1 for r in depths)):
            raise ValueError('four quintic angles and one quintic depth per span required')
        if any(not math.isfinite(float(x)) for part in (angles, depths) for r in part for x in r):
            raise ValueError('finite coefficients required')
    return ac, dc, knots


def runtime_snapshot(graph):
    p = graph.piano
    names = ('SOFT_ENV', 'KEYBED_COMPLIANCE', 'KEYBED_STOP_W', 'KEY_TRAVEL',
             'WHITE_L', 'BLACK_H', 'BLACK_L', 'BLACK_W', 'SOFT_EDGE', 'RAIL_Z',
             'FALLBOARD_Z', 'FALLBOARD_Y')
    return dict(piano_constants={k:getattr(p, k) for k in names},
                black_x=p._BLACK_X.tolist(), keyboard=graph.keyboard,
                rotation=graph.rotation.tolist(), native_spec=asdict(graph.spec),
                environment={k:os.environ.get(k) for k in ('HAND_SCALE', 'RIG_WRIST_MODEL')+OVERRIDES},
                python=sys.version, numpy=np.__version__, mpmath=mpmath.__version__)


def run(bundle, out, budget):
    if out.exists():
        raise FileExistsError(out)
    sources = json.loads((bundle/'SOURCES.json').read_text())
    if not sources:
        raise ValueError('nonempty source manifest required')
    for path, h in sources.items():
        if digest(path) != h or digest(bundle/'sources'/h) != h:
            raise ValueError('stale source/blob: '+path)
    proto = json.loads(PROTOCOL.read_text())
    runtime = [Path(__file__).relative_to(Path.cwd()), PROTOCOL,
               Path('lab/piano_pose_slack_trial.py'), Path('lab/piano_contact_pose_trial.py')]
    runtime += [Path('blockout/rig')/(n+'.py') for n in
                ('interval_centered_thumb', 'interval_taylor', 'interval_composite_thumb',
                 'interval_pad_acceleration', 'interval_contact', 'interval_keybed',
                 'hand_potential', 'piano_potential')]
    # Bind every historical dependency to its current bytes; retain the drift as
    # explicit evidence instead of mistaking historical expected hashes for passes.
    runtime += [Path(p) for p in proto['input_hashes']]
    runtime += [bundle/n for n in ('PROPOSAL_0.json', 'INPUT.json', 'SOURCES.json')]
    bindings = {str(path):digest(path) for path in runtime}
    if any(path in sources and sources[path] != h for path, h in bindings.items()):
        raise ValueError('conflicting current and bundle bindings')
    historical_drift = {path:dict(historical=h, current=digest(path))
                        for path, h in proto['input_hashes'].items() if digest(path) != h}
    inp = json.loads((bundle/'INPUT.json').read_text()); row = json.loads((bundle/'PROPOSAL_0.json').read_text())
    ac, dc, knots = validate_spans(row, inp)
    graph = graph_from_protocol(proto); snapshot = runtime_snapshot(graph)
    classifier = CenteredThumbIntervals(graph, inp, dps=35)
    classifier.set_anchor(ac[0]); rows = []
    for i in range(len(ac)):
        controls = classifier.controls(ac[i], [x[0] for x in dc[i]], knots[i+1]-knots[i])
        result = classifier.classify(controls, max_cells=budget)
        rows.append(dict(span=i, start=knots[i], end=knots[i+1], **result))
        print(i, result['status'], result['evaluated_cells'], result['partition_fraction'], flush=True)
    # Check both maps independently; never overwrite a manifest's expected hash.
    for mapping in (sources, bindings):
        for path, h in mapping.items():
            if digest(path) != h:
                raise ValueError('source changed during replay: '+path)
    if runtime_snapshot(graph) != snapshot:
        raise ValueError('runtime configuration changed during replay')
    result = dict(schema='centered-composite-covering-replay/v2', rows=rows, dps=35, budget_per_span=budget,
                  mechanical_bed_included=True, bundle_source_bindings=len(sources), bindings=bindings,
                  runtime_snapshot=snapshot, historical_protocol_input_drift=historical_drift,
                  declared_spans=len(ac), graded_spans=len(rows), source_mismatches=0,
                  performance_accepted=False)
    with out.open('x') as f:
        f.write(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--bundle', type=Path, required=True); p.add_argument('--out', type=Path, required=True)
    p.add_argument('--budget', type=int, default=511)
    a = p.parse_args(); run(a.bundle, a.out, a.budget)
