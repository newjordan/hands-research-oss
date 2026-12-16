"""Export matched experimental poses without faking key states or smooth video.

Fixed camera, normal anatomy and original source duties remain. Reconstruct each
continuous native path at the same declared source times before rendering.
"""
import copy
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from lab.native_joint_path_trial import publish,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate',default='clipped',choices=['clipped','dense_budget','smooth_rms'])
    parser.add_argument('--output-prefix',default='display_poses')
    args=parser.parse_args()
    if not args.output_prefix.replace('_','').isalnum():raise ValueError('Safe fresh output prefix required')
    root=ROOT/'artifacts/realism/surface_contact_20261013'
    original=ROOT/'artifacts/realism/duty_spline_20261013/right_total_short_v5'
    folders=[original,root/'vertex_control',root/args.candidate]
    protocol=json.loads((original/'PROTOCOL.json').read_text())
    source=ROOT/protocol['source'];animation=json.loads(source.read_text())
    if sha(source)!=protocol['source_sha256']:raise ValueError('Source changed')
    curve=DutySpline(HandRig(protocol['side']),[animation['frames'][i] for i in protocol['frames']],protocol['controls'],protocol['mode'])
    parameters=[]
    for f in folders:
        p=json.loads((f/'PROTOCOL.json').read_text())
        for k in ('source_sha256','frames','side','hand_scale','controls','mode'):
            if p[k]!=protocol[k]:raise ValueError('Matched path/input changed: '+k)
        parameters.append(np.asarray(json.loads((f/'PARAMETERS.json').read_text())['parameters']))
    output=copy.deepcopy(animation);output['frames']=[];sites=[]
    for i,u in [(42,0.),(42,.431)]:
        t=float(animation['frames'][i]['t']+u*(animation['frames'][i+1]['t']-animation['frames'][i]['t']))
        for f,z in zip(folders,parameters):
            output['frames'].append(curve.at(t,z))
            sites.append(dict(display_index=len(sites),native_index=i,fraction=u,time=t,treatment=f.name,
                              parameters_sha256=sha(f/'PARAMETERS.json')))
    output['surface_contact_diagnostic']=dict(rig_promoted=False,static_selected_sites=True,
         scope='Paired warm start, matched-budget vertex control and clipped candidate. Not a continuous video.')
    publish(root/(args.output_prefix+'.anim.json'),output)
    publish(root/(args.output_prefix+'.manifest.json'),dict(status='reported',sites=sites,source_sha256=sha(source),
       code_sha256=sha(Path(__file__)),normal_hand_scale=.7284,rig_promoted=False))
    print('MATCHED_SURFACE_CONTACT_POSES_EXPORTED',len(sites),flush=True)


if __name__=='__main__':main()
