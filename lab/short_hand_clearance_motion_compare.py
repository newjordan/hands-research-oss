"""Matched exact polynomial motion metrics; not geometry/naturalness evidence."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from numpy.polynomial import Polynomial as P
from blockout.rig.hand import HandRig
from blockout.rig.native_joint_path import repair_native_angles
from lab.short_hand_clearance_arch import ContactGuardedPath
from lab.short_hand_feasibility_trial import SOURCE
from lab.native_joint_path_trial import publish,sha


def metrics(animation, amplitudes, global_arches, rest_knots):
    path=ContactGuardedPath(HandRig('L'),animation['frames'],rest_knots)
    curve=path.curve;dt=np.diff(curve.times);arch=P([0,0,0,64,-192,192,-64])
    def rms(channels,order):
        energy=0.
        for i,(c,h,amplitude) in enumerate(zip(curve.coefficients,dt,amplitudes)):
            for channel in channels:
                polynomial=P(c[:,channel])
                if channel==2:
                    polynomial+=arch*amplitude*.001
                    for begin,end,height in global_arches:
                        if begin<=i<end:
                            start=curve.times[begin];span=curve.times[end]-start
                            polynomial+=arch(P([(curve.times[i]-start)/span,h/span]))*height*.001
                integral=(polynomial.deriv(order)**2).integ()
                energy+=(integral(1.)-integral(0.))/h**(2*order-1)
        if energy< -1e-7 or not np.isfinite(energy):
            raise ValueError('Invalid analytic squared-derivative energy')
        return float(np.sqrt(max(0.,energy)/(len(channels)*sum(dt))))
    return dict(joint_RMS_acceleration_rad_s2=rms(range(6,path.q_end),2),
        joint_RMS_jerk_rad_s3=rms(range(6,path.q_end),3),
        wrist_axis_RMS_acceleration_m_s2=rms(range(3),2),
        wrist_axis_RMS_jerk_m_s3=rms(range(3),3),C2_join_residuals=curve.join_residuals())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path,help='An exact clearance-arch protocol directory')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();directory=args.directory.resolve();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    protocol=json.loads((directory/'PROTOCOL.json').read_text())
    if not protocol['minimum_jerk']:raise ValueError('Shared C2 protocol required')
    input_dir=ROOT/protocol['directory'];candidate=json.loads((input_dir/'display.anim.json').read_text())
    original=json.loads((SOURCE/'performance.anim.json').read_text());original['frames']=original['frames'][:len(candidate['frames'])]
    if [f['t'] for f in original['frames']]!=[f['t'] for f in candidate['frames']]:
        raise ValueError('Matched original clock/sites required')
    # Reconstruct generated native corridor if this directory claims one. The
    # held entry frames + exit are pinned EXACT, not merely in a trust region.
    rig=HandRig('L');dofs=[(b,d) for c in rig.chains for b,d,*_ in c.dofs]
    native_base=ROOT/'artifacts/realism/short_hand_free_window_left9_thumb_ring_action_v1/display.anim.json'
    before=json.loads(native_base.read_text())
    Q=np.array([[f['hands']['L']['angles'][b][d] for b,d in dofs] for f in before['frames']])
    R=np.array([[f['hands']['L']['angles'][b][d] for b,d in dofs] for f in candidate['frames']])
    deviation=np.rad2deg(np.max(np.abs(R-Q)))
    reconstruct=None
    if input_dir.name.startswith('radius_'):
        radius=float(input_dir.name.removeprefix('radius_'))
        pins=np.zeros_like(Q,dtype=bool);pins[:2]=True;pins[-1]=True
        rebuilt,solver=repair_native_angles(np.asarray([f['t'] for f in before['frames']]),Q,rig.lo,rig.hi,pins,
            deviation_rad=np.deg2rad(radius),jerk_weight=25.,speed_rad_s=12.)
        reconstruct=dict(radius_deg=radius,maximum_reconstruction_error_rad=float(np.max(np.abs(rebuilt-R))),
                         held_and_exit_pins_exact=bool(np.array_equal(Q[pins],R[pins])),solver=solver)
        if reconstruct['maximum_reconstruction_error_rad']>1e-10 or not reconstruct['held_and_exit_pins_exact']:
            raise ValueError('Candidate native corridor does not independently reproduce')
    source_metrics=metrics(original,[0.]*(len(original['frames'])-1),[],protocol['rest_knots'])
    candidate_metrics=metrics(candidate,protocol['arches_mm'],protocol.get('global_arches',[]),protocol['rest_knots'])
    # Same native roots, incrementally add each source of correction. Squared
    # energies include cross terms, so RMS values are NOT additive.
    no_correction=metrics(candidate,[0.]*(len(candidate['frames'])-1),[],protocol['rest_knots'])
    local_only=metrics(candidate,protocol['arches_mm'],[],protocol['rest_knots'])
    ratios={k:candidate_metrics[k]/source_metrics[k] for k in source_metrics if k!='C2_join_residuals'}
    files=[Path(__file__),directory/'PROTOCOL.json',input_dir/'display.anim.json',native_base,
           SOURCE/'performance.anim.json',ROOT/'blockout/rig/c2_path.py',ROOT/'blockout/rig/native_joint_path.py',
           ROOT/'lab/short_hand_clearance_arch.py']
    report=dict(schema='short-hand-clearance-matched-motion/v2',status='reported',input_sha256={str(f.relative_to(ROOT)):sha(f) for f in files},
        source=source_metrics,candidate=candidate_metrics,ratios=ratios,
        attribution=dict(candidate_native_roots_without_arches=no_correction,
                         candidate_local_arches_only=local_only,
                         candidate_local_and_broad_arches=candidate_metrics,
                         warning='Cumulative matched wrist-axis energies, including cross terms; NOT additive components or whole-arm/material jerk'),
        native_joint_maximum_change_deg=float(deviation),
        corridor_reconstruction=reconstruct,
        scope='Same guarded C2 evaluator, current short anatomy and original clock. Exact joint/wrist-axis polynomial derivative metrics. Source fails geometry; these metrics do not certify naturalness, whole body or exterior joins.',
        geometry_certified=False,naturalness_validated=False,performance_accepted=False,rig_promoted=False)
    publish(out,report)
    print(json.dumps(dict(source=source_metrics,candidate=candidate_metrics,ratios=ratios,corridor_reproduced=reconstruct is not None)),flush=True)
    print('MATCHED_ANALYTIC_MOTION_MEASURED; NOT_PERFORMANCE_ACCEPTANCE',flush=True)


if __name__=='__main__':main()
