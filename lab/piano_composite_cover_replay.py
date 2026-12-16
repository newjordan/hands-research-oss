"""Bounded covering replay of saved nonlinear thumb/wrist composite spans."""
import argparse
import hashlib
import json
from pathlib import Path
from blockout.rig.interval_composite_thumb import CompositeThumbIntervals
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL


def run(bundle, out, budget, bed):
    if out.exists(): raise FileExistsError(out)
    sources = json.loads((bundle/'SOURCES.json').read_text())
    for path, h in sources.items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != h or hashlib.sha256((bundle/'sources'/h).read_bytes()).hexdigest() != h:
            raise ValueError('stale source: '+path)
    inp = json.loads((bundle/'INPUT.json').read_text()); row = json.loads((bundle/'PROPOSAL_0.json').read_text())
    graph = graph_from_protocol(json.loads(PROTOCOL.read_text()))
    classifier = CompositeThumbIntervals(graph, inp, dps=35)
    classifier.set_anchor(row['angular_coefficients'][0]); rows = []
    for i, (ac, dc, a, b) in enumerate(zip(row['angular_coefficients'], row['depth_coefficients'], inp['knots'], inp['knots'][1:])):
        controls = classifier.controls(ac, [x[0] for x in dc], b-a)
        result = classifier.classify(controls, max_cells=budget, mechanical_bed=bed)
        rows.append(dict(span=i, **result))
        print(i, result['status'], result['evaluated_cells'], result['partition_fraction'], flush=True)
    extra = [Path(__file__).relative_to(Path.cwd()), Path('blockout/rig/interval_composite_thumb.py'), bundle/'PROPOSAL_0.json', bundle/'INPUT.json', bundle/'SOURCES.json']
    bindings = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in extra}
    result = dict(schema='composite-covering-replay/v1', rows=rows, dps=35, budget_per_span=budget,
                  mechanical_bed_included=bed, bundle_source_bindings=len(sources), bindings=bindings,
                  source_mismatches=0, performance_accepted=False)
    out.write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--bundle', type=Path, required=True); p.add_argument('--out', type=Path, required=True)
    p.add_argument('--budget', type=int, default=511); p.add_argument('--without-bed', action='store_true')
    a = p.parse_args(); run(a.bundle, a.out, a.budget, not a.without_bed)
