"""Denser native envelope continuation with explicit reproducible search budget.

No change to 15 m/s^2 hard wrist acceleration grade. Search target defaults 14.99.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from lab import piano_bed_constrained_entry_trial as trial


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', type=Path, required=True)
    p.add_argument('--warm', type=Path, required=True); p.add_argument('--maxiter', type=int, default=350)
    p.add_argument('--nodes', type=int, default=49); p.add_argument('--target', type=float, default=14.99)
    a = p.parse_args()
    if a.nodes < 25 or not 0 < a.target <= 14.99: raise ValueError('positive inward target, at least 25 nodes')
    parent = trial.EnvelopeFamily
    class DenseEnvelopeFamily(parent):
        def __init__(self, g, reference, brake=.013, nodes=25, ramp=.002, split=.020):
            super().__init__(g, reference, brake, a.nodes, ramp, split)
        def slack(self, x):
            base = super().slack(x)
            _, _, _, _, _, wa, _, _ = self.path(x)
            return np.r_[base, (a.target-np.linalg.norm(wa, axis=1))/15]
    trial.EnvelopeFamily = DenseEnvelopeFamily
    trial.run(a.out, a.maxiter, a.warm)
    sources = json.loads((a.out/'SOURCES.json').read_text())
    for path in (Path(__file__).relative_to(Path.cwd()), Path('lab/piano_composite_span_probe.py')):
        data = path.read_bytes(); h = hashlib.sha256(data).hexdigest()
        sources[str(path)] = h
        if not (a.out/'sources'/h).exists(): (a.out/'sources'/h).write_bytes(data)
    (a.out/'SOURCES.json').write_text(json.dumps(sources, indent=2)+'\n')
    result = json.loads((a.out/'RESULT.json').read_text())
    result.update(source_bindings=len(sources), generation_nodes_per_span=a.nodes,
                  wrist_acceleration_search_target_mps2=a.target)
    (a.out/'RESULT.json').write_text(json.dumps(result, indent=2)+'\n')
