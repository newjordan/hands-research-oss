"""Create declared sparse actual-mesh review times, NOT motion acceptance."""
import argparse
import copy
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.skin import Skin
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_clearance_arch import ContactGuardedPath,path_frame,actuate
from lab.native_joint_path_trial import publish,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--directory',type=Path,default=ROOT/'artifacts/realism/short_hand_free_window_left9_thumb_ring_action_v1')
    p.add_argument('--control',action='store_true')
    p.add_argument('--global-arch',default='',help='One begin:end:height_mm free-window arch')
    p.add_argument('--arches-mm',default='0,.45,.3,.3,0,0,2,0')
    p.add_argument('--segments',default='0:.75,1:.5,2:.75,3:.25,6:.5,6:.75,6:.875')
    args=p.parse_args();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    source=args.directory.resolve()
    a=json.loads((source/'display.anim.json').read_text());view=json.loads((source/'duty_source.anim.json').read_text())
    rigs={s:HandRig(s) for s in 'LR'};skin=Skin('L',scale=.7284);surface=surface_geometry(skin)[0]
    path=None if args.control else ContactGuardedPath(rigs['L'],a['frames'],[1])
    amplitudes=[float(v) for v in args.arches_mm.split(',')]
    if len(amplitudes)!=8 or not np.isfinite(amplitudes).all() or any(not 0<=v<=3. for v in amplitudes):
        raise ValueError('Eight finite bounded native arches required')
    global_arches=[]
    if args.global_arch:
        begin,end,height=args.global_arch.split(':');begin,end=int(begin),int(end);height=float(height)
        if not 0<=begin<end<9 or not np.isfinite(height) or not 0<=height<=3. or args.control:
            raise ValueError('Bounded candidate-only native global arch required')
        amplitudes[6]=0.;global_arches=[(begin,end,height)]
    sites=[(int(v.split(':')[0]),float(v.split(':')[1])) for v in args.segments.split(',')]
    if not sites or sites!=sorted(set(sites)) or any(not 0<=i<8 or not 0<u<1 for i,u in sites):
        raise ValueError('Sorted unique valid interior sites required')
    out.mkdir(parents=True,exist_ok=False)
    output=copy.deepcopy(a);output['frames']=[]
    output.update(diagnostic_only=True,performance_accepted=False,diagnostic_scope='Sparse independently declared actual-mesh sites, not interpolated motion')
    records=[]
    for i,u in sites:
        f=path_frame(a,i,u,rigs,0. if args.control else amplitudes[i],smooth=not args.control,minimum_jerk=path,global_arches=global_arches)
        vertices,command=actuate(a,f,skin,surface)
        output['frames'].append(f);records.append(dict(segment=i,fraction=u,t=f['t'],action=command))
    inputs=[Path(__file__),ROOT/'lab/short_hand_clearance_arch.py',ROOT/'blockout/rig/c2_path.py',
            ROOT/'blockout/rig/motion.py',source/'display.anim.json',source/'duty_source.anim.json']
    publish(out/'PROTOCOL.json',dict(schema='short-hand-clearance-sparse-review/v1',status='reported',
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},control=args.control,records=records,
        rest_knots=[1],arches_mm=amplitudes,global_arches=global_arches,performance_accepted=False))
    for p in inputs[:4]:
        frozen=out/'source'/p.relative_to(ROOT);frozen.parent.mkdir(parents=True,exist_ok=True);frozen.write_bytes(p.read_bytes())
    publish(out/'display.anim.json',output);publish(out/'duty_source.anim.json',view)
    print('DECLARED_ACTUAL_REVIEW_READY; NO_GEOMETRY_VERDICT',flush=True)


if __name__=='__main__':main()
