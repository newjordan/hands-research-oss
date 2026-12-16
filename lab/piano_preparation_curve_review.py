"""Render inputs/timeline for a measured 125ms lab path; never relabel slow motion as realtime."""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

from blockout.skin import Skin
from lab.piano_phase_skin_refit import evaluate
from lab.short_hand_continuous_skin_repair import surface_geometry


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trial',type=Path)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--audit',type=Path)
    mode.add_argument('--audit-pending',action='store_true')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--sites',type=int,default=17)
    a=p.parse_args()
    if a.sites<3:p.error('At least 3 sites')
    a.out.mkdir(parents=True,exist_ok=False)
    blob=(a.trial/'curve.json').read_bytes(); data=json.loads(blob)
    report=json.loads((a.trial/'RESULT.json').read_text())
    audit=None if a.audit is None else json.loads((a.audit/'RESULT.json').read_text())
    if audit is not None and audit['input_sha256']['curve']!=hashlib.sha256(blob).hexdigest():raise ValueError('Curve differs from audit')
    if report['curve_sha256']!=hashlib.sha256(blob).hexdigest():raise ValueError('Curve differs from solve')
    if report['input_sha256']['solver']!=hashlib.sha256((a.trial/'solver.py').read_bytes()).hexdigest():raise ValueError('Solver differs')
    spec=importlib.util.spec_from_file_location('render_curve',a.trial/'solver.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    curve=m.Curve(data['source'],data['first'],data['second'])
    skin=Skin('R',scale=data['source']['hand_scale']);surface,distal=surface_geometry(skin)
    variants=[]
    for name,controls in [('direct',np.zeros_like(np.asarray(data['controls'],float))),('detour',np.asarray(data['controls']))]:
        frames=[]
        for u in np.linspace(0,1,a.sites):
            frame=curve.frame(float(u),controls)
            action=evaluate(data['source'],frame,'R',frame['hands']['R'],skin,surface,distal)
            frame['keys']=action['actions'];frames.append(frame)
        anim=copy.deepcopy(data['source']);anim['frames']=frames
        anim['diagnostic_only']='Right-hand achieved-key diagnostic; not an admitted two-hand performance'
        anim['fps']=(a.sites-1)/curve.duration
        (a.out/(name+'.anim.json')).write_text(json.dumps(anim))
        variants.append(dict(name=name,frames=a.sites,fps=anim['fps']))
    timing=dict(status='reported',interval_s=curve.duration,variants=variants,
        instruction='Compare the same original 0.125-second interval. Endpoint freeze/repeats must be labelled. Slowed replay must be labelled.',
        audit_pending=a.audit_pending,
        audit_sha256=None if a.audit is None else hashlib.sha256((a.audit/'RESULT.json').read_bytes()).hexdigest(),
        naturalness_accepted=False,promoted=False)
    (a.out/'TIMING.json').write_text(json.dumps(timing,indent=2))
    print('CURVE_RENDER_INPUTS_REPORTED',json.dumps(timing))


if __name__=='__main__':main()
