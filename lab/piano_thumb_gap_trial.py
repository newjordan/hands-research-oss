"""Static counterexample to a pose-independent thumb envelope-gap obstruction.

Research only: generates no trajectory or accepted performance. Root bracketing
is in WRIST HEIGHT for a fixed legal thumb pose, not a time crossing. Independent
replay must check both geometry and source snapshots before results are used.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from blockout.rig.interval_thumb_gap import ThumbGapIntervals
from blockout.rig.interval_upper import UpperKeyIntervals
from blockout.rig.interval_thumb import ThumbIntervals
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_normal_contact_trial import put, sha, bounds
from lab.piano_contact_pose_trial import PROTOCOL

PRIOR = Path('artifacts/realism/piano_contact_pose_20261016_iteration37_v6')


def run(out):
    if out.exists():
        raise FileExistsError(out)
    out.mkdir(parents=True)
    sources = json.loads((PRIOR/'SOURCES.json').read_text())
    for p,h in sources.items():
        assert sha(Path(p)) == sha(PRIOR/'sources'/h) == h, p
    g = graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ch = g.rig.chains[0]
    R,H = g.rig.bases(g.rotation,np.zeros(3))[0]
    row = next(x for x in json.loads((PRIOR/'ROWS.json').read_text())
               if x['solver_success'] and x['digit_kinematic_status']=='certified')
    overlay_path = PRIOR/row['name']/'OVERLAY.json'
    ov = json.loads(overlay_path.read_text())
    base_path = Path(ov['base_candidate'])
    base = json.loads(base_path.read_text())
    full = np.array(base['coordinates'][1],float)
    full[ov['indices']] = ov['coordinates'][1]
    old_points,old_rotations = ch.fk(R,H,full[ov['indices']])
    old_pad = ch.effector(old_points,old_rotations)+full[:3]

    def state(q):
        P,W = ch.fk(R,H,q)
        pad = ch.effector(P,W)
        gap = pad[2]-min(s[3] for s in ch.samples(P,W) if s[0]==2)
        return float(gap), float(ch.pad_down_margin(W))

    # Discovery seed near distal-axis-down. The unconstrained numerical search
    # missed this basin; it must not be called a global minimum.
    seed = [.47817602674646964,-.519060186594121,-.16999687430148475,-.2548385366124367]
    opt = minimize(lambda q:state(q)[0]*1000,seed,method='SLSQP',
        bounds=list(zip(ch.lo,ch.hi)),constraints=[dict(type='ineq',fun=lambda q:state(q)[1]-.001)],
        options=dict(maxiter=150,ftol=1e-12))
    assert opt.success, opt.message
    q = opt.x
    candidate = full.copy()
    candidate[ov['indices']] = q
    P,W = ch.fk(R,H,q)
    pad = ch.effector(P,W)
    # Preserve the old target pad x/y; put a fixed-pose wrist-height bracket
    # around zero nominal pad height. No implicit widening of tolerances.
    candidate[:2] = old_pad[:2]-pad[:2]
    candidate[2] = -pad[2]
    left = math.nextafter(float(candidate[2]-1e-12),-math.inf)
    right = math.nextafter(float(candidate[2]+1e-12),math.inf)
    put(out/'CANDIDATE.json',dict(schema='static-thumb-height-root/v1',coordinates=candidate.tolist(),
        wrist_height_bracket_m=[left,right],nominal_pad_xy_m=old_pad[:2].tolist(),
        source_overlay=str(overlay_path),source_base=str(base_path),finger=0,
        times=None,trajectory=False,performance_accepted=False))

    gi = ThumbGapIntervals(g.rig,g.rotation,g.keyboard,dps=60)
    ci = UpperKeyIntervals(g.rig,g.rotation,g.keyboard,g.piano,dps=60)
    ti = ThumbIntervals(g.rig,g.rotation,g.keyboard,dps=60)
    def save_gap(q):
        value = gi.gap(gi.vertical([gi.s(x) for x in q]))
        return bounds(value)
    coords = [ci.s(x) for x in candidate]
    coords[2] = ci.iv.mpf([left,right])
    policy = (None,)*5
    ci.allowed = policy
    margins = ci.margins(coords,0,g.spec.environment_tolerance)
    signs = []
    for z in (left,right):
        point = [ci.s(x) for x in candidate]; point[2]=ci.s(z)
        signs.append(bounds(ci.pad(point,0)[2]))
    assert signs[0][1] < 0 < signs[1][0]
    assert all(x.a > 0 for x in margins.values()), {k:str(x) for k,x in margins.items()}
    assert ti.margin(coords).a > 0
    assert all(ci.s(lo).b <= x.a and x.b <= ci.s(hi).a
        for x,lo,hi in zip(coords[ov['indices'][0]:ov['indices'][-1]+1],ch.lo,ch.hi))
    # Quantify a robust angle neighbourhood independently of wrist translation.
    half_width = 1e-8
    qbox = [gi.iv.mpf([float(x-half_width),float(x+half_width)]) for x in q]
    box_gap = gi.gap(gi.vertical(qbox))
    assert box_gap.b < gi.s(g.spec.environment_tolerance).a
    old_angles = [full[j] for j in ov['indices']]
    old_box = [gi.iv.mpf([float(x-half_width),float(x+half_width)]) for x in old_angles]
    old_grade = gi.classify([float(x-half_width) for x in old_angles],
        [float(x+half_width) for x in old_angles],g.spec.environment_tolerance,max_cells=1)
    new_grade = gi.classify([float(x-half_width) for x in q],
        [float(x+half_width) for x in q],g.spec.environment_tolerance,max_cells=1)
    assert old_grade['status']=='certified' and new_grade['status']=='unresolved'
    put(out/'GAP_GRADES.json',dict(original_pose_box=old_grade,new_pose_box=new_grade))
    rr,rp,pads,samples,clearances = g._geometry(candidate)
    residual = np.asarray(g.piano._key_env({},[False]*5,rig=g.rig,
        pressing_keys=[None]*5)(samples,rr,rp),float)
    if residual.size == 0 or not np.isfinite(residual).all():
        raise RuntimeError('empty/nonfinite native environment diagnostic')
    native_reasons = g.geometry_reasons(np.nextafter(ov['times'][1],-np.inf),candidate,[])
    if native_reasons:
        raise RuntimeError(f'counterexample failed static native diagnostic: {native_reasons}')
    held_index = int(row['held_knot'])
    held = np.asarray(base['coordinates'][held_index],float)
    # Necessary bound for ANY differentiable interpolation, not just Hermite:
    # component displacement <= unchanged component speed * elapsed time.
    duration = gi.s(base['times'][held_index])-gi.s(ov['times'][1])
    required_rates = [abs(gi.s(b)-gi.s(a))/duration for a,b in zip(candidate,held)]
    violations = [dict(channel=j,minimum_required_mean_speed=bounds(v),
        unchanged_speed_limit=float(limit)) for j,(v,limit) in enumerate(zip(
            required_rates,g.limits.speed)) if v.a > gi.s(limit).b]
    minimum_duration = max(abs(gi.s(b)-gi.s(a))/gi.s(limit)
        for a,b,limit in zip(candidate,held,g.limits.speed))
    if not violations:
        raise RuntimeError('expected held-endpoint speed obstruction not reproduced')
    if not all(gi.s(lo).b <= gi.s(x).a and gi.s(x).b <= gi.s(hi).a
               for x,lo,hi in zip(candidate,g.limits.lower,g.limits.upper)):
        raise RuntimeError('static full pose violates position limits')
    result = dict(schema='static-thumb-envelope-counterexample/v1',status='reported',
        optimizer=dict(success=bool(opt.success),iterations=int(opt.nit),message=str(opt.message)),
        old_gap_m=save_gap(old_angles),new_gap_m=save_gap(q),
        angle_box_half_width_rad=half_width,new_angle_box_gap_m=bounds(box_gap),
        facing_margin=bounds(ti.margin(coords)),joint_position_checked=True,
        no_permission_thumb_envelope_margins_m={k:bounds(v) for k,v in margins.items()},
        pad_height_bracket_endpoint_signs_m=signs,
        wrist_delta_m=(candidate[:3]-full[:3]).tolist(),
        thumb_angle_delta_rad=(q-np.array(old_angles)).tolist(),
        native_static_geometry_reasons=list(native_reasons),
        native_whole_instrument_residual_m=float(residual.max()),
        native_minimum_self_clearance_m=float(np.min(clearances)),
        native_self_clearance_limit_m=g.spec.minimum_self_clearance,
        all_native_position_bounds_checked=True,
        held_endpoint_dt_s=bounds(duration),held_endpoint_speed_violations=violations,
        held_endpoint_minimum_duration_from_speed_s=bounds(minimum_duration),
        held_endpoint_transition_excluded_by_speed=True,
        unchanged_environment_tolerance_m=g.spec.environment_tolerance,
        root_variable='wrist_height_m_not_time',height_root_exists=True,
        height_root_unique_by_translation_equivariance=True,
        fixed_wrist_motion_supplied=False,fixed_wrist_feasibility_proven=False,
        all_finger_safety_certified=False,trajectory_safety_certified=False,
        physical_contact_certified=False,performance_accepted=False)
    for p in [Path(__file__),Path('blockout/rig/interval_thumb_gap.py'),PROTOCOL,overlay_path,base_path,
              PRIOR/'SOURCES.json',PRIOR/'ROWS.json',out/'CANDIDATE.json',out/'GAP_GRADES.json']:
        sources[str(p)] = sha(p)
    for p in (Path('blockout/rig').glob('*.py')):
        sources[str(p)] = sha(p)
    (out/'sources').mkdir()
    for p,h in sources.items():
        assert sha(Path(p)) == h
        (out/'sources'/h).write_bytes(Path(p).read_bytes())
    result['source_bindings']=len(sources)
    put(out/'SOURCES.json',sources)
    put(out/'RESULT.json',result)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    run(p.parse_args().out)
