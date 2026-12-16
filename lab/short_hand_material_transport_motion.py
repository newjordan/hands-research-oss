"""Reconstruct actual elbow-dependent material derivatives, not translation proxy.

One frozen transport fit, two nested uniform physical grids. Regions expose any
local smoothing trade-off. Equal per-vertex weights, not mass or force estimates.
"""
import argparse
import json
import os
from pathlib import Path
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
import numpy as np
from lab.short_hand_material_transport import (ROOT, OFFSET, load_context, Skin,
    surface_geometry, base_frame, thumb_offset, locate, delta_at, translate,
    invariants, energy_split, sha, publish)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fit', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    if args.out.exists(): raise FileExistsError(args.out)
    fit = json.loads(args.fit.read_text())
    pins = dict(fit['input_sha256'])
    pins[str(args.fit.resolve().relative_to(ROOT))] = sha(args.fit)
    pins[str(Path(__file__).resolve().relative_to(ROOT))] = sha(Path(__file__))
    for path, digest in pins.items():
        if sha(ROOT/path) != digest: raise ValueError('Stale measurement input: '+path)
    context = load_context(); skin = Skin('L', scale=.7284)
    surface = surface_geometry(skin)[0]; weights = np.asarray(surface[0]@skin.weights)
    times = context[-1].curve.times; coeff = np.array(fit['coefficients_mm'])
    if fit['times'] != times.tolist() or fit['prior_thumb_offset_deg'] != OFFSET:
        raise ValueError('Mixed pose/time treatment')
    lowerarm = [skin.bone_index[n] for n in ('lowerarm01','lowerarm02')]
    groups = dict(whole_skin=np.arange(len(weights)), hand_only=np.flatnonzero(weights[:,lowerarm].sum(axis=1)<1e-10),
        thumb_distal=np.flatnonzero(weights[:,skin.bone_index['finger1-3']]>.2),
        playing_index_distal=np.flatnonzero(weights[:,skin.bone_index['finger2-3']]>.2))
    if any(not len(ids) for ids in groups.values()): raise ValueError('Empty material group')
    # Build the finer grid once. Every other site is the exact coarser grid;
    # no spline interpolation or different pose evaluator between estimators.
    grid = np.linspace(times[0],times[-1],321); before=[]; after=[]; max_proxy_error=0.
    max_translation=0.; arm_error=0.
    for k,t in enumerate(grid):
        i,u=locate(times,t)
        b=thumb_offset(context[3]['L'],base_frame(context,i,u,skin,surface),np.deg2rad(OFFSET))
        delta=delta_at(coeff,i,u); a=translate(b,delta)
        if not invariants(b,a): raise ValueError('Unselected serialization changed')
        bv=np.asarray(surface[0]@skin.from_frame(b['hands']['L']))*1000.
        av=np.asarray(surface[0]@skin.from_frame(a['hands']['L']))*1000.
        before.append(bv);after.append(av)
        max_proxy_error=max(max_proxy_error,float(np.linalg.norm(av-bv-delta,axis=1).max()))
        max_translation=max(max_translation,float(np.linalg.norm(delta)))
        h=a['hands']['L']; w=np.array(h['wrist']);e=np.array(h['elbow']);s=np.array(a['body']['shoulders']['L'])
        from blockout.performer import FOREARM, UPPER_ARM
        arm_error=max(arm_error,float(1000*max(abs(np.linalg.norm(w-e)-FOREARM),abs(np.linalg.norm(e-s)-UPPER_ARM))))
        if k%40==0:print(json.dumps(dict(site=k,proxy_error_mm=max_proxy_error)),flush=True)
    before=np.array(before);after=np.array(after); measurements={}
    for stride in (2,1):
        dt=float(grid[stride]-grid[0]); metrics={}
        for name,ids in groups.items():
            bm=energy_split(before[::stride,ids],dt);am=energy_split(after[::stride,ids],dt)
            metrics[name]=dict(prior=bm,candidate=am,ratios={key:am[key]['rms']/bm[key]['rms'] for key in bm})
        measurements[str(len(grid[::stride]))]=dict(hz=1/dt,groups=metrics)
    for path,digest in pins.items():
        if sha(ROOT/path)!=digest:raise ValueError('Input changed during reconstruction: '+path)
    gain=all(m['groups']['whole_skin']['ratios']['jerk']<1 for m in measurements.values())
    report=dict(schema='short-hand-material-transport-motion/v1',status='reported',input_sha256=pins,
        measurements=measurements,material_groups={n:len(v) for n,v in groups.items()},
        maximum_root_translation_mm=max_translation,maximum_forearm_translation_proxy_residual_mm=max_proxy_error,
        maximum_arm_length_error_mm=arm_error,material_jerk_reduced_on_both_grids=gain,
        immutable_joints_orientation_clock_assignments=True,geometry_audited=False,
        no_physical_mass_or_force_claim=True,naturalness_validated=False,
        exterior_joins_validated=False,performance_accepted=False,rig_promoted=False)
    publish(args.out,report)
    print(json.dumps({n:{g:r['ratios'] for g,r in m['groups'].items()} for n,m in measurements.items()}),flush=True)
    print('RECONSTRUCTED_MATERIAL_JERK_LOWER_ON_TWO_GRIDS; NOT_PLAYING_ACCEPTANCE' if gain else 'RECONSTRUCTED_MATERIAL_JERK_NOT_LOWER; CANDIDATE_REJECTED')
    return gain

if __name__=='__main__':raise SystemExit(0 if main() else 2)
