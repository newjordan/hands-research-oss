"""Continuation with extra nonlinear wrist buffer and denser generation sites.

Uses unchanged hard grades; 14.85 is an inward search target, not a new limit.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from lab import piano_bed_constrained_entry_trial as trial


class BufferedEnvelopeFamily(trial.EnvelopeFamily):
    def __init__(self, g, reference, brake=.013, nodes=25, ramp=.002, split=.020):
        super().__init__(g, reference, brake, 49, ramp, split)

    def slack(self, x):
        base = super().slack(x)
        _, _, _, _, _, wa, _, _ = self.path(x)
        return np.r_[base, (14.85-np.linalg.norm(wa, axis=1))/15]


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', type=Path, required=True)
    p.add_argument('--warm', type=Path, required=True); p.add_argument('--maxiter', type=int, default=350)
    a = p.parse_args()
    trial.EnvelopeFamily = BufferedEnvelopeFamily
    trial.run(a.out, a.maxiter, a.warm)
    # Bind the actual subclass and dense diagnostic source, not just parent code.
    import hashlib
    sources = json.loads((a.out/'SOURCES.json').read_text())
    for path in (Path(__file__).relative_to(Path.cwd()), Path('lab/piano_composite_span_probe.py')):
        data = path.read_bytes(); h = hashlib.sha256(data).hexdigest()
        sources[str(path)] = h
        if not (a.out/'sources'/h).exists(): (a.out/'sources'/h).write_bytes(data)
    (a.out/'SOURCES.json').write_text(json.dumps(sources, indent=2)+'\n')
    result = json.loads((a.out/'RESULT.json').read_text())
    result['source_bindings'] = len(sources)
    result['generation_nodes_per_span'] = 49
    result['wrist_acceleration_search_target_mps2'] = 14.85
    (a.out/'RESULT.json').write_text(json.dumps(result, indent=2)+'\n')
