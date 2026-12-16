"""Explicit, lab-only re-solve candidate: remove bump modes on two limit axes.

No per-frame clipping, no bound/rate/contact-policy changes. Endpoints, duration,
all source duties, skin and other joint polynomials are byte-identical inputs.
The result MUST be independently audited; removing a tiny bump can change contact.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trial',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    raw=(a.trial/'curve.json').read_bytes()
    result_raw=(a.trial/'RESULT.json').read_bytes()
    fit=json.loads(result_raw); data=json.loads(raw)
    solver=(a.trial/'solver.py').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=fit['curve_sha256'] or hashlib.sha256(solver).hexdigest()!=fit['input_sha256']['solver']:
        raise ValueError('Seed solver/curve mismatch')
    spec=importlib.util.spec_from_file_location('projected_curve',a.trial/'solver.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    if m.CONTROL_SHAPE!=(2,11):raise ValueError('Wrong native control layout')
    curve=m.Curve(data['source'],data['first'],data['second'])
    original=np.asarray(data['controls'],float)
    if original.shape!=m.CONTROL_SHAPE or not np.isfinite(original).all():raise ValueError('Invalid seed controls')
    controls=original.copy()
    # column 5 -> thumb MCP q2; column 7 -> ring abduction q12.
    # Only remove their two interior bump modes, not their source interpolation.
    controls[:,[5,7]]=0.
    analytic=curve.analytic(controls)
    if analytic['max_bound_excess_rad']>1e-9 or analytic['speed']>12:
        raise ValueError('Projected polynomial still violates continuous native bound/rate')
    for u in (0.,1.):
        before=curve.coordinates(u,original);after=curve.coordinates(u,controls)
        if not all(np.array_equal(x,y) for x,y in zip(before,after)):
            raise ValueError('Endpoint changed')
    a.out.mkdir(parents=True,exist_ok=False)
    data['controls']=controls.tolist();blob=json.dumps(data).encode()
    (a.out/'curve.json').write_bytes(blob);(a.out/'solver.py').write_bytes(solver)
    report=copy.deepcopy(fit)
    report.update(curve_sha256=hashlib.sha256(blob).hexdigest(),controls=controls.tolist(),analytic=analytic,
        projected_from=dict(trial=str(a.trial),curve_sha256=hashlib.sha256(raw).hexdigest(),result_sha256=hashlib.sha256(result_raw).hexdigest(),
            generator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),columns_zeroed=[5,7],joint_indices=[2,12]),
        optimizer=None,continuous_clearance_proven=False,source_joins_validated=False,naturalness_accepted=False,promoted=False)
    (a.out/'projection.py').write_bytes(Path(__file__).read_bytes())
    (a.out/'RESULT.json').write_text(json.dumps(report,indent=2))
    print('BOUND_PROJECTION_REPORTED',json.dumps({k:v for k,v in analytic.items() if k!='joint_extrema_rad'}),flush=True)


if __name__=='__main__':main()
