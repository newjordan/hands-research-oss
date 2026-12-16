"""Native-time C2 selected-hand ablation with original duties and dense skin gates.

This emits experimental diagnostics, never a promoted performance. Test entry
points remain separate from these numerical measurements. Rejected cases persist.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from blockout.rig.hand import HandRig
from blockout.rig.c2_path import C2HandPath
from blockout.rig.motion import interpolate_frame
from blockout.rig.skin_contact import pose_vector, continuous_elbow
from blockout.skin import Skin
from blockout.skin_action import skin_key_action
from blockout.skin_contacts import triangle_key_support
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.mesh_self import quad_self_intersections
from lab.skin_audit import hand_audit, quad_triangles
from lab.skin_action_trial import original_duties, original_releases
from lab.contact_feasibility_trial import save, sha


def summarize(rows):
    return dict(samples=len(rows), clear=sum(r['sampled_action_clear'] for r in rows),
        maximum_penetration_mm=max((r['instrument']['maximum_penetration_mm'] for r in rows), default=0.),
        maximum_self_intersections=max((r['self_intersections'] for r in rows), default=0),
        **{role+'_'+what: sum(d['role'] == role and (what == 'total' or d['fulfilled'])
            for r in rows for d in r['obligations']) for role in ('held', 'release') for what in ('total','fulfilled')})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--initial', type=Path, required=True)
    p.add_argument('--projection', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--side', choices=['R','L'], default='R')
    p.add_argument('--mode', choices=['linear', 'c2_native', 'c2_projected'], required=True)
    p.add_argument('--first', type=int, default=40)
    p.add_argument('--last', type=int, default=45)
    p.add_argument('--substeps', type=int, default=8)
    p.add_argument('--consistent-midpoint-basis', action='store_true', help=
        'Explicit new knot hypothesis: preserve fixed source calibration metric, reuse projected joints')
    args = p.parse_args()
    if args.substeps < 2 or args.substeps % 2 or not 0 <= args.first < args.last:
        p.error('Ordered nonempty window and even substeps >=2 required')
    if args.consistent_midpoint_basis and args.mode != 'c2_projected':
        p.error('Basis-corrected midpoints only apply to the projected-joint hypothesis')
    source = json.loads(args.source.read_text()); initial = json.loads(args.initial.read_text())
    if initial['hand_scale'] != .7284:
        raise ValueError('Normal anatomy required')
    for k in ('hand_scale', 'start', 'speed', 'fps', 'keyboard', 'key_action_ledger'):
        if source.get(k) != initial.get(k):
            raise ValueError(f'Frozen source mismatch: {k}')
    if args.last >= len(initial['frames']):
        raise ValueError('Window outside unchanged source')
    args.out.mkdir(parents=True, exist_ok=False)
    rig = HandRig(args.side); skin = Skin(args.side, scale=.7284)
    op, faces = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    diagonals = [np.concatenate([faces[:, [0,1,2]], faces[:, [0,2,3]]]),
                 np.concatenate([faces[:, [0,1,3]], faces[:, [1,2,3]]])]
    weights = np.asarray(op@skin.weights)
    distal = {d: np.flatnonzero(weights[:, skin.bone_index[f'finger{d}-3']] > .2) for d in range(1,6)}
    local = {}
    for d, ids in distal.items():
        mapping = np.full(len(weights), -1, dtype=int); mapping[ids] = np.arange(len(ids))
        local[d] = mapping[np.concatenate([t[np.isin(t, ids).all(1)] for t in diagonals])]
    inputs = [args.source, args.initial, Path(__file__), ROOT/'blockout/rig/c2_path.py']
    native = initial['frames'][args.first:args.last+1]
    knots = copy.deepcopy(native)
    if args.mode == 'c2_projected':
        if args.side != 'R' or (args.first,args.last) != (40,45) or args.projection is None:
            raise ValueError('Existing projected knots only apply to R40..45')
        projected = json.loads((args.projection/'report.json').read_text())
        if projected['initial_sha256'] != sha(args.initial) or projected['source_sha256'] != sha(args.source):
            raise ValueError('Projected knot source mismatch')
        if [r['pair'] for r in projected['records']] != [[41,42],[42,43],[43,44]]:
            raise ValueError('Only frozen projected pairs may be used')
        inputs += [args.projection/'report.json']
        for record in projected['records']:
            if not record['accepted'] or record['fraction'] != .5:
                raise ValueError('Do not connect rejected/nonmidpoint poses')
            path = args.projection/f"pair{record['pair'][0]}.frame.json"
            inputs.append(path); knot = json.loads(path.read_text())
            predictor = interpolate_frame(*[initial['frames'][i] for i in record['pair']], .5, {args.side:rig})
            if knot['hands'][args.side]['root'] != predictor['hands'][args.side]['root'] or knot['t'] != predictor['t']:
                raise ValueError('Projected root/time changed')
            if args.consistent_midpoint_basis:
                # The old midpoint root came from absolute SO(3) projection.
                # Do not pretend its earlier clearance receipt covers this new
                # pose. Reuse only its joint coordinates and rebuild FK in the
                # unchanged source metric. Every midpoint is re-audited below.
                basis = np.asarray(native[0]['hands'][args.side]['root']['rot'])
                inv = np.linalg.inv(basis)
                rotations = Rotation.from_matrix([np.asarray(initial['frames'][i]['hands'][args.side]['root']['rot'])@inv
                                                  for i in record['pair']])
                rotation = Slerp([0.,1.], rotations)(.5).as_matrix()@basis
                hand = knot['hands'][args.side]; x = pose_vector(rig,hand)
                _,_,points = rig.points(x,rotation)
                hand['root']['rot'] = rotation.tolist()
                hand['fingers'] = np.asarray(points).tolist()
                hand['pads'] = np.asarray(rig.effectors(points,rig._rots)).tolist()
                save(args.out/f"rebased_pair{record['pair'][0]}.frame.json",knot)
            knots.append(knot)
        knots.sort(key=lambda f:f['t'])
    try:
        path = None if args.mode == 'linear' else C2HandPath(rig, native, knots)
    except (ValueError, AssertionError) as error:
        save(args.out/'rejected_path.json', dict(status='failed',reason=str(error),
            input_sha256={str(f):sha(f) for f in inputs},candidate_exported=False,
            performance_accepted=False,rig_promoted=False))
        raise SystemExit('PATH_PARAMETERIZATION_REJECTED: '+str(error))
    certificate = None
    if path is not None:
        # Exact knots must also meet regenerated FK/elbow limits; copying native
        # payloads alone would mask a discontinuity in emitted skin coordinates.
        native_fk_error = 0.; native_elbow_error = 0.
        for f in native:
            hand = f['hands'][args.side]; x = pose_vector(rig,hand)
            _,_,points = rig.points(x,np.asarray(hand['root']['rot']))
            native_fk_error = max(native_fk_error,float(np.max(np.abs(points-np.asarray(hand['fingers'])))))
            elbow = continuous_elbow(f['body']['shoulders'][args.side],hand['root']['pos'],hand['elbow'])
            native_elbow_error = max(native_elbow_error,float(np.max(np.abs(elbow-hand['elbow']))))
            if path.at(f['t']) != f:
                raise AssertionError('Complete native pose/time not immutable')
        if max(native_fk_error,native_elbow_error) > 1e-9:
            raise ValueError('Native FK/elbow consistency required for emitted C2 hand')
        gram = 1./(np.arange(3)[:,None]+np.arange(3)[None,:]+1)
        energies = np.zeros(path.curve.values.shape[1])
        for c,h in zip(path.curve.coefficients,np.diff(path.curve.times)):
            jerk = c[3:]*np.array([6.,24.,60.])[:,None]
            energies += np.einsum('id,ij,jd->d',jerk,gram,jerk)/h**5
        q_end = path.q_end
        q_slack = min(float(np.min(path.curve.controls[:,:,6:q_end]-rig.lo)),
                      float(np.min(rig.hi-path.curve.controls[:,:,6:q_end])))
        certificate = dict(coordinate_join_residuals=path.curve.join_residuals(),
            continuous_anatomical_hull_slack_rad=q_slack,
            knot_position_error=float(max(np.max(np.abs(path.curve.at(t)-y))
                                         for t,y in zip(path.curve.times,path.curve.values))),
            all_coordinate_qps_succeeded=all(s['success'] for s in path.curve.solves),
            fixed_source_calibration_metric=True,
            maximum_relative_rotation_metric_error=path.relative_rotation_error,
            rotation_chart_norm_bound_rad=path.rotation_chart_norm_bound,
            continuous_arm_regularity=path.arm_regularity,
            native_fk_error_m=native_fk_error,native_elbow_error_m=native_elbow_error,
            wrist_integrated_squared_jerk_m2_s5=float(energies[:3].sum()),
            joint_integrated_squared_jerk_rad2_s5=float(energies[6:q_end].sum()),
            endpoint_condition='zero selected-hand velocity and acceleration, diagnostic only',
            selected_hand_c2_interior=True, source_joins_certified=False,
            constraints='shared v,a; fixed knots; each quintic Bezier control in endpoint coordinate hull',
            tangents_physical_time=(path.curve.tangents/np.array([path.dt,path.dt**2])[None,:,None]).tolist(),
            knots_physical_time=path.curve.times.tolist())
        save(args.out/'curve_certificate.json',certificate)
    sites = [(i,j/args.substeps) for i in range(args.first,args.last) for j in range(args.substeps)]+[(args.last,0.)]
    frames = []; rows = []
    for i,fraction in sites:
        try:
            frame = copy.deepcopy(initial['frames'][i]) if fraction == 0. else (
                interpolate_frame(*initial['frames'][i:i+2],fraction,{args.side:rig}) if path is None else
                path.at(float(initial['frames'][i]['t']+fraction*(initial['frames'][i+1]['t']-initial['frames'][i]['t']))))
        except (ValueError, AssertionError) as error:
            save(args.out/'rejected_path.json', dict(status='failed',reason=str(error),
                native_index=i,fraction=fraction,records=rows,
                input_sha256={str(f):sha(f) for f in inputs},candidate_exported=False,
                performance_accepted=False,rig_promoted=False))
            raise SystemExit('PATH_EMISSION_REJECTED: '+str(error))
        native_hand_unchanged = None if fraction else frame['hands'][args.side] == initial['frames'][i]['hands'][args.side]
        hand = frame['hands'][args.side]; vertices = op@skin.from_frame(hand)
        duties = original_duties(source,frame,args.side); releases = original_releases(source,frame,args.side)
        depths = {int(k):v for k,v in frame['keys'].items()}; actions = {}; stable = False
        release_pitches = {d['pitch'] for d in releases}
        assigned = {int(p):d for d,p in enumerate(hand['assigned_keys'],1) if p is not None}
        for _ in range(4):
            old = depths.copy()
            for pitch in sorted(set(assigned)|release_pitches):
                full = pitch in release_pitches
                points = vertices if full else vertices[distal[assigned[pitch]]]
                triangles = np.concatenate(diagonals) if full else local[assigned[pitch]]
                action = skin_key_action(points,lambda depth,p=pitch:scene_from_animation(initial,
                    dict(frame,keys={str(k):v for k,v in {**depths,p:depth}.items()}),music_desk=True),
                    pitch,triangles=triangles)
                depths[pitch] = action.depth; actions[pitch] = action
            if max((abs(v-old.get(k,0.)) for k,v in depths.items()),default=0.) < 1e-8:
                stable = True; break
        frame['keys'] = {str(k):v for k,v in depths.items()}
        scene = scene_from_animation(initial,frame,music_desk=True)
        instrument = hand_audit(vertices,quad_triangles(faces),scene)
        self_audit = quad_self_intersections(vertices,faces); obligations = []
        for role,records in [('held',duties),('release',releases)]:
            for d in records:
                act = actions.get(d['pitch']); owned = d['assigned'] if role == 'held' else d['digit'] in range(1,6)
                support = [triangle_key_support(vertices,t,distal[d['digit']],d['pitch'],scene)['supported']
                    for t in diagonals] if owned else [False,False]
                fulfilled = bool(owned and act is not None and ((act.supported and all(support) and act.depth >= .9)
                    if role == 'held' else (act.depth <= .1 and act.reason in
                    ('released','rest contact','outside finite exposed top','skin-derived contact'))))
                obligations.append(dict(role=role,**d,depth=None if act is None else act.depth,
                    reason=None if act is None else act.reason,supported_both=all(support),fulfilled=fulfilled))
        clear = bool(obligations and stable and all(d['fulfilled'] for d in obligations) and
            instrument['instrument_clear'] and self_audit['surface_intersection_clear'] and
            all(a.reason != 'overtravel below key stop' for a in actions.values()))
        row = dict(native_index=i,fraction=fraction,t=frame['t'],sampled_action_clear=clear,
            hinge_fixed_point_stable=stable,native_hand_unchanged=native_hand_unchanged,instrument=instrument,
            self_intersections=self_audit['unexpected_surface_intersections'],obligations=obligations)
        rows.append(row); frames.append(frame)
        print(json.dumps(dict(native_index=i,fraction=fraction,clear=clear,
            penetration_mm=instrument['maximum_penetration_mm'],self_intersections=row['self_intersections'])),flush=True)
    q = np.array([pose_vector(rig,f['hands'][args.side]) for f in frames]); dt = np.diff([f['t'] for f in frames])
    if not np.allclose(dt,dt[0],rtol=0,atol=1e-12):
        raise ValueError('Uniform real sample clock required')
    motion = {}
    for field,values in [('joint',q[:,6:]),('wrist',q[:,:3])]:
        for order,label in [(1,'speed'),(2,'acceleration'),(3,'jerk')]:
            derivative = np.diff(values,n=order,axis=0)/dt[0]**order
            motion[f'{field}_{label}_maximum'] = float(np.max(np.abs(derivative)) if field == 'joint'
                                                      else np.max(np.linalg.norm(derivative,axis=1)))
    result = dict(status='reported',input_sha256={str(f):sha(f) for f in inputs},mode=args.mode,side=args.side,
        consistent_midpoint_basis=args.consistent_midpoint_basis,
        substeps=args.substeps,records=rows,summary=summarize(rows),certificate=certificate,
        native=summarize([r for r in rows if r['fraction'] == 0.]),
        quarter_sites=summarize([r for r in rows if r['fraction'] in (.25,.5,.75)]),
        new_eighth_sites=summarize([r for r in rows if r['fraction'] in (.125,.375,.625,.875)]),motion=motion,
        continuous_time_certified=False,comfort_validated=False,interhand_audited=False,
        performance_accepted=False,rig_promoted=False)
    animation = copy.deepcopy(initial); animation['frames'] = frames
    animation['c2_path_diagnostic'] = dict(mode=args.mode,side=args.side,physical_sample_hz=1./dt[0],
        source_joins_certified=False,other_hand_c2=False,performance_accepted=False,rig_promoted=False)
    save(args.out/'diagnostic.anim.json',animation); save(args.out/'report.json',result)
    print('PATH_SAMPLES_CLEAR' if all(r['sampled_action_clear'] for r in rows) else 'PATH_SAMPLES_FAILED')
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')
    raise SystemExit(0 if all(r['sampled_action_clear'] for r in rows) else 2)


if __name__ == '__main__':
    main()
