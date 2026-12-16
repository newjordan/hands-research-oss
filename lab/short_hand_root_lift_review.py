"""Reconstruct exact measured lift for Blender sites and matched motion review.

No fitting, geometry verdict, note timing change, or production promotion here.
The optional slow-motion movie is explicitly review playback, not performance.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.skin import Skin
from blockout.rig.pose_io import require_current_hand_model
from lab.short_hand_clearance_arch import ContactGuardedPath, path_frame, actuate
from lab.short_hand_root_lift import lifted_frame
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.native_joint_path_trial import publish, sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fit',type=Path,required=True)
    p.add_argument('--prior-protocol',type=Path,required=True)
    p.add_argument('--sites',help='comma-separated segment:fraction')
    p.add_argument('--substeps',type=int,default=4)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    fit=json.loads(args.fit.read_text());prior=json.loads(args.prior_protocol.read_text())
    for name,digest in fit['input_sha256'].items():
        if sha(ROOT/name)!=digest:raise ValueError('Fit input changed: '+name)
    source=ROOT/fit['directory'];a=json.loads((source/'display.anim.json').read_text())
    view=json.loads((source/'duty_source.anim.json').read_text())
    require_current_hand_model(a);require_current_hand_model(view)
    rigs={s:HandRig(s) for s in 'LR'};path=ContactGuardedPath(rigs['L'],a['frames'],fit['rest_knots'])
    if path.curve.times.tolist()!=fit['times']:raise ValueError('Native clock changed')
    lift=np.asarray(fit['coefficients_m'],float)
    if lift.shape!=(len(a['frames'])-1,6) or not np.isfinite(lift).all():raise ValueError('Invalid finite quintics')
    if args.sites:
        sites=[(int(s.split(':')[0]),float(s.split(':')[1])) for s in args.sites.split(',')]
    else:
        if args.substeps<1:raise ValueError('Positive review sampling required')
        sites=[(i,k/args.substeps) for i in range(len(lift)) for k in range(args.substeps)]+[(len(lift)-1,1.)]
    times=[fit['times'][i]+(fit['times'][i+1]-fit['times'][i])*u for i,u in sites]
    if any(not 0<=i<len(lift) or not np.isfinite(u) or not 0<=u<=1 for i,u in sites):raise ValueError('Invalid review site')
    if not times or any(x>=y for x,y in zip(times,times[1:])):raise ValueError('Chronological review required')
    skin=Skin('L',scale=.7284);surface=surface_geometry(skin)[0]
    before=copy.deepcopy(a);after=copy.deepcopy(a);before['frames']=[];after['frames']=[]
    for i,u in sites:
        f=lifted_frame(a,i,u,rigs,path,lift);actuate(a,f,skin,surface)
        b=path_frame(a,i,u,rigs,prior['arches_mm'][i],minimum_jerk=path,global_arches=prior['global_arches'])
        actuate(a,b,skin,surface)
        before['frames'].append(b);after['frames'].append(f)
    for result in (before,after):
        result.update(diagnostic_only=True,performance_accepted=False,
            diagnostic_scope='Exact selected-hand curve at declared source times; not interpolated playback acceptance')
    pins={str(f.resolve().relative_to(ROOT)):sha(f) for f in [Path(__file__),args.fit,args.prior_protocol,source/'display.anim.json',source/'duty_source.anim.json']}
    out.mkdir(parents=True,exist_ok=False)
    publish(out/'PROTOCOL.json',dict(schema='short-hand-root-lift-matched-review/v1',status='reported',input_sha256=pins,
        sites=sites,source_times=times,geometry_audited=False,naturalness_validated=False,performance_accepted=False))
    publish(out/'before.anim.json',before);publish(out/'display.anim.json',after);publish(out/'duty_source.anim.json',view)
    (out/'REFERENCE.md').write_text('# Measured review reference\n\nNative current short-fingers-v1, scale .7284. Same original 24 fps source clock, start 280 s, selected crop 0..1/3 s. Before: verified clearance bumps; after: measured-floor total-root C2 lift. Same joint/orientation curve and original note ledger. Review is local left hand only; the unchanged right hand is not accepted. Neither anatomy nor camera magnification is changed.\n')
    (out/'BRIEF.md').write_text('# Local motion review\n\n1. Goal: compare wrist lift continuity and hand silhouette; do not infer full-performance naturalness from jerk.\n2. Delivery/assets: exact paired curves, declared actual-Blender sites, overhead and oblique stills and slow-motion preview if rendered.\n3. Layout: same fixed union-path camera, same .7284 skin and keyboard; comparison labels external to renders.\n4. Timeline: source times 0..1/3 s. Slow-motion review uses quarter-frame samples played at 24 fps (4x slower), explicitly not retimed performance. Real-time review uses original native samples.\n5. Implementation/review: all values evaluated at declared source times; inspect boundary/held, release, peak free lift and exit. Blender meshes, original-duty checks and parity are separate gates. No audio is synthesized for this subsecond silent diagnostic.\n')
    print('EXACT_MATCHED_ROOT_REVIEW_READY; NO_GEOMETRY_OR_ELEGANCE_VERDICT')


if __name__=='__main__':main()
