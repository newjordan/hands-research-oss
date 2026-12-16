"""Opt-in C2 release-clearance arches; sampled experiment, never production.

Source times stay exact. The left path uses quintic time interpolation or
guarded shared tangents plus compact C2 vertical wrist arches. Local arches
preserve native hand poses; the optional broad arch raises interior FREE wrist
roots (not joint/orientation knots). Key44 travel follows achieved skin, not a
linear command blend. C2 is not a whole-body/naturalness certificate.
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
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_complete_frame, rotation_angle
from blockout.rig.skin_contact import continuous_elbow, pose_vector
from blockout.rig.pose_io import require_current_hand_model
from blockout.skin import Skin
from blockout.skin_action import skin_key_action
from blockout.piano_geometry import scene_from_animation
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_playing_audit import evaluate_vertices
from lab.skin_audit import quad_triangles
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import summarize
from lab.short_hand_release_event_trial import rates
from blockout.rig.c2_path import C2HandPath
from types import SimpleNamespace
from blockout.performer import UPPER_ARM, FOREARM


class ContactGuardedPath:
    """Independent minimum-jerk subpaths joined at declared rest knots.

    Each C2HandPath pins zero boundary tangent/acceleration. Adding a rest knot
    keeps the aggregate C2; it is a constraint, not evidence of preserved contact.
    """
    def __init__(self, rig, frames, rest_knots):
        anchors=sorted(set([0,len(frames)-1]+rest_knots))
        if any(type(i) is not int or not 0<=i<len(frames) for i in anchors):
            raise ValueError('Declared contact rest knots must be native indices')
        self.parts=[C2HandPath(rig,frames[a:b+1]) for a,b in zip(anchors,anchors[1:])]
        self.q_end=self.parts[0].q_end
        self.curve=SimpleNamespace(coefficients=np.concatenate([p.curve.coefficients for p in self.parts]),
            controls=np.concatenate([p.curve.controls for p in self.parts]),
            times=np.asarray([f['t'] for f in frames]),solves=[p.curve.solves for p in self.parts],
            join_residuals=self.join_residuals)
    def at(self,t):
        for p in self.parts:
            if p.curve.times[0]<=t<=p.curve.times[-1]: return p.at(t)
        raise ValueError('Outside declared native window')
    def join_residuals(self):
        residuals={str(order):max(p.curve.join_residuals()[str(order)] for p in self.parts) for order in range(3)}
        for a,b in zip(self.parts,self.parts[1:]):
            for order in range(3):
                av=a.curve.segment(len(a.curve.times)-2,1.,order)
                bv=b.curve.segment(0,0.,order)
                # Subpaths have different fixed SO(3) logarithm references.
                # Compare physical rotations, not unrelated absolute log values.
                delta=av-bv;delta[3:6]=0.
                if order==0:
                    rotation_error=rotation_angle(a.knots[-1]['hands'][a.side]['root']['rot'],
                                                  b.knots[0]['hands'][b.side]['root']['rot'])
                else:
                    # Boundary physical derivatives vanish if BOTH charts'
                    # derivatives vanish; equality of chart vectors is not enough.
                    rotation_error=max(np.linalg.norm(av[3:6]),np.linalg.norm(bv[3:6]))
                error=max(float(np.max(np.abs(delta))),float(rotation_error))
                residuals[str(order)]=max(residuals[str(order)],float(error))
        return residuals


def time_law(u):
    """Rest-to-rest quintic: zero first/second derivatives at both ends."""
    return u**3 * (10. - 15.*u + 6.*u*u)


def arch_law(u):
    """Unit compact arch, maximum 1, zero first/second boundary derivatives."""
    return 64. * u**3 * (1.-u)**3


def path_frame(animation, segment, u, rigs, amplitude_mm, smooth=True, side='L', minimum_jerk=None, global_arches=()):
    first, second = animation['frames'][segment:segment+2]
    # Keep other hand and body source time interpolation fixed. Reconstruct the
    # selected hand only at the new path parameter, then preserve physical time.
    frame = interpolate_complete_frame(first, second, u, rigs)
    selected = (minimum_jerk.at(first['t']+(second['t']-first['t'])*u) if minimum_jerk is not None
                else interpolate_complete_frame(first, second, time_law(u) if smooth else u, rigs))
    hand = copy.deepcopy(selected['hands'][side])
    global_lift_mm=0.
    t=frame['t']
    for begin,end,height in global_arches:
        first_t=animation['frames'][begin]['t']; last_t=animation['frames'][end]['t']
        if first_t < t < last_t:
            global_lift_mm+=height*arch_law((t-first_t)/(last_t-first_t))
    if u in (0., 1.) and global_lift_mm==0.:
        return frame
    root = np.asarray(hand['root']['pos'], float)
    root[2] += .001*(amplitude_mm * arch_law(u)+global_lift_mm)
    rig = rigs[side]
    vector = pose_vector(rig, hand)
    vector[:3] = root
    _, _, points = rig.points(vector, np.asarray(hand['root']['rot']))
    if minimum_jerk is not None:
        frame['body']['shoulders'][side] = selected['body']['shoulders'][side]
    elbow = continuous_elbow(frame['body']['shoulders'][side], root, hand['elbow'])
    hand.update(wrist=root.tolist(), angles=rig.angles(vector),
                fingers=np.asarray(points).tolist(),
                pads=np.asarray(rig.effectors(points, rig._rots)).tolist(),
                elbow=elbow.tolist())
    hand['root']['pos'] = root.tolist()
    frame['hands'][side] = hand
    frame['body']['elbows'][side] = elbow.tolist()
    return frame


def actuate(animation, frame, skin, surface, pitch=44, side='L'):
    vertices = surface[0] @ skin.from_frame(frame['hands'][side])
    triangles = quad_triangles(surface[1])
    def scene_at_depth(depth):
        f = dict(frame, keys={**frame['keys'], str(pitch): float(depth)})
        return scene_from_animation(animation, f, music_desk=True)
    action = skin_key_action(vertices, scene_at_depth, pitch, triangles=triangles)
    frame['keys'][str(pitch)] = float(action.depth)
    return vertices, dict(pitch=pitch, depth=action.depth, reason=action.reason,
                         supported=action.supported, gap=action.gap)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', type=Path, default=ROOT/'artifacts/realism/short_hand_free_window_left9_thumb_ring_action_v1')
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--arches-mm', default='0,.45,.3,.3,0,0,1.2,0')
    p.add_argument('--substeps', type=int, default=8)
    p.add_argument('--linear', action='store_true')
    p.add_argument('--minimum-jerk', action='store_true', help='Use shared native tangents instead of rest-to-rest intervals')
    p.add_argument('--rest-knots', default='', help='Native tangent/acceleration rest constraints, e.g. 1 to guard the held interval')
    p.add_argument('--global-arch', default='', help='Native begin:end:height_mm; broad C2 free-window lift, e.g. 5:8:2')
    p.add_argument('--segments', default='all')
    args = p.parse_args()
    if args.linear and args.minimum_jerk: p.error('Linear and minimum-jerk are exclusive')
    if args.rest_knots and not args.minimum_jerk: p.error('Rest knots require minimum-jerk')
    if args.substeps < 4: p.error('At least four substeps required')
    directory, out = args.directory.resolve(), args.out.resolve()
    if out.exists(): raise FileExistsError(out)
    animation = json.loads((directory/'display.anim.json').read_text())
    view = json.loads((directory/'duty_source.anim.json').read_text())
    require_current_hand_model(animation); require_current_hand_model(view)
    if animation['hand_scale'] != .7284 or animation.get('speed', 1.) != 1.:
        raise ValueError('Original anatomy and source clock required')
    amplitudes = np.array([float(v) for v in args.arches_mm.split(',')])
    if len(amplitudes) != len(animation['frames'])-1 or not np.isfinite(amplitudes).all() or np.any(amplitudes < 0) or np.any(amplitudes > 3.):
        raise ValueError('One finite bounded upward arch per native segment required')
    global_arches=[]
    if args.global_arch:
        fields=args.global_arch.split(':')
        if len(fields)!=3:raise ValueError('Global arch needs begin:end:height_mm')
        begin,end=int(fields[0]),int(fields[1]);height=float(fields[2])
        if not 0<=begin<end<len(animation['frames']) or not np.isfinite(height) or not 0<=height<=3.:
            raise ValueError('Finite bounded global arch and native interval required')
        global_arches=[(begin,end,height)]
    segments = list(range(len(amplitudes))) if args.segments == 'all' else [int(v) for v in args.segments.split(',')]
    if not segments or segments != sorted(set(segments)) or any(i < 0 or i >= len(amplitudes) for i in segments):
        raise ValueError('Nonempty sorted unique valid native segments required')
    rigs = {s: HandRig(s) for s in 'LR'}
    rest_knots=[int(v) for v in args.rest_knots.split(',') if v]
    minimum_jerk=(ContactGuardedPath(rigs['L'],animation['frames'],rest_knots) if rest_knots
                  else C2HandPath(rigs['L'], animation['frames'])) if args.minimum_jerk else None
    skin = Skin('L', scale=.7284); surface = surface_geometry(skin)[0]
    out.mkdir(parents=True, exist_ok=False)
    protocol = dict(schema='short-hand-C2-clearance-arch/v1', status='reported',
        directory=str(directory.relative_to(ROOT)), input_sha256={str(f.relative_to(ROOT)): sha(f) for f in
        [Path(__file__), directory/'display.anim.json', directory/'duty_source.anim.json', ROOT/'blockout/rig/motion.py', ROOT/'blockout/skin_action.py']},
        arches_mm=amplitudes.tolist(), global_arches=global_arches, smooth=not args.linear, minimum_jerk=args.minimum_jerk, rest_knots=rest_knots, substeps=args.substeps, segments=segments,
        scope='Analytic selected-hand paths with original clock, declared native root lifts and skin-key44 evaluation. Local-arch endpoints exact; global-arch interior FREE roots raised. Sampled audit, not continuous collision certification or stored-command interpolation.')
    publish(out/'PROTOCOL.json', protocol)
    # Keep the exact evaluator code, not merely a hash of a file future
    # experiments may legitimately extend. All snapshots are UTF-8 sources.
    for source in [Path(__file__), ROOT/'blockout/rig/c2_path.py', ROOT/'blockout/rig/motion.py',
                   ROOT/'lab/short_hand_playing_audit.py', ROOT/'lab/native_joint_path_audit.py']:
        frozen=out/'source'/source.relative_to(ROOT)
        frozen.parent.mkdir(parents=True,exist_ok=True)
        frozen.write_bytes(source.read_bytes())
    publish(out/'duty_source.anim.json', view)
    if minimum_jerk is not None:
        publish(out/'COEFFICIENTS.json',dict(coefficients=minimum_jerk.curve.coefficients.tolist(),
            controls=minimum_jerk.curve.controls.tolist(), times=minimum_jerk.curve.times.tolist(),
            join_residuals=minimum_jerk.curve.join_residuals(), solves=minimum_jerk.curve.solves))
    sites = set()
    for i in segments:
        sites.update((i, float(u)) for u in np.linspace(0., 1., args.substeps+1))
    # Independently declared sites adjacent to ORIGINAL duty boundaries; do not
    # shorten or move a held/release gate to make a new path pass.
    boundaries=set()
    for duty in view['key_action_ledger']['records']:
        if duty['hand']!='L': continue
        note=duty['source']
        boundaries.update((note['start']+.04,note['end']-.02,note['end']+.04,note['end']+.15))
    for absolute in sorted(boundaries):
        for delta in (-1e-5, 1e-5):
            t = absolute - view['start'] + delta
            i = np.searchsorted([f['t'] for f in animation['frames']], t, side='right')-1
            if i in segments:
                u = (t-animation['frames'][i]['t'])/(animation['frames'][i+1]['t']-animation['frames'][i]['t'])
                sites.add((int(i), float(u)))
    rows=[]; frames=[]; previous_t=None
    for i, u in sorted(sites):
        f = path_frame(animation, i, u, rigs, amplitudes[i], smooth=not args.linear, minimum_jerk=minimum_jerk,global_arches=global_arches)
        if previous_t is not None and abs(f['t']-previous_t) < 1e-12:
            continue  # Adjacent exact native endpoints are one physical site.
        previous_t=f['t']
        vertices, command = actuate(animation, f, skin, surface)
        audit = evaluate_vertices(view, f, 'L', vertices, skin, surface)
        wrist=np.asarray(f['hands']['L']['wrist']);elbow=np.asarray(f['hands']['L']['elbow']);shoulder=np.asarray(f['body']['shoulders']['L'])
        arm_length_error=max(abs(np.linalg.norm(wrist-elbow)-FOREARM),abs(np.linalg.norm(elbow-shoulder)-UPPER_ARM))
        reach=np.linalg.norm(wrist-shoulder)
        arm_reach_clear=bool(arm_length_error<=1e-8 and abs(UPPER_ARM-FOREARM)<reach<UPPER_ARM+FOREARM)
        row = dict(segment=i, fraction=u, t=f['t'], action=command, **audit)
        row.update(sampled_arm_reach_clear=arm_reach_clear, sampled_arm_maximum_length_error_mm=float(1000*arm_length_error))
        rows.append(row); frames.append(f)
        print(json.dumps(dict(segment=i, fraction=u, geometry=audit['geometry_clear'],
              triangles=audit['instrument']['triangle_intersections'],
              penetration_mm=audit['instrument']['maximum_penetration_mm'],
              duties=[(d['role'],d['fulfilled']) for d in audit['obligations']])), flush=True)
    # Analytic selected-joint derivative descriptors, not discrete approximations.
    # Quintic interpolation along a straight angle segment has exact integrated
    # squared acceleration=120/7*dq^2/dt^3 and jerk=720*dq^2/dt^5.
    dofs=[(b,d) for c in rigs['L'].chains for b,d,*_ in c.dofs]
    Q=np.array([[f['hands']['L']['angles'][b][d] for b,d in dofs] for f in animation['frames']])
    dt=np.diff([f['t'] for f in animation['frames']]); dq=np.diff(Q,axis=0)
    rotation_peak=max(rotation_angle(a['hands']['L']['root']['rot'],b['hands']['L']['root']['rot'])/h
                      for a,b,h in zip(animation['frames'],animation['frames'][1:],dt))*(1.875 if not args.linear else 1.)
    # Exact polynomial upper bound by triangle inequality on root velocity.
    from numpy.polynomial import Polynomial
    arch=Polynomial([0,0,0,64,-192,192,-64])
    critical=[0.,1.]+[float(r.real) for r in arch.deriv(2).roots() if abs(r.imag)<1e-10 and 0<r.real<1]
    arch_derivative=max(abs(arch.deriv()(u)) for u in critical)
    root_delta=np.diff([f['hands']['L']['root']['pos'] for f in animation['frames']],axis=0)
    root_speed_bound=float(max(np.linalg.norm(root_delta,axis=1)/dt*(1.875 if not args.linear else 1.)+amplitudes*.001*arch_derivative/dt))
    for begin,end,height in global_arches:
        span=animation['frames'][end]['t']-animation['frames'][begin]['t']
        root_speed_bound+=height*.001*arch_derivative/span
    sampled_rates=[rates(a,b,'L',rigs['L']) for a,b in zip(frames,frames[1:])]
    motion=dict(joint_peak_rad_s_bound=float(np.max(np.abs(dq)/dt[:,None])*(1.875 if not args.linear else 1.)),
        rotation_peak_rad_s=rotation_peak, wrist_speed_m_s_bound=root_speed_bound,
        sampled_rates=sampled_rates, sampled_rates_clear=all(r['clear'] for r in sampled_rates),
        sampled_arm_reach_clear=all(r['sampled_arm_reach_clear'] for r in rows),
        sampled_arm_maximum_length_error_mm=max(r['sampled_arm_maximum_length_error_mm'] for r in rows),
        selected_joint_bounds_preserved=True, native_selected_hand_poses_unchanged=not bool(global_arches),
        native_joint_and_orientation_knots_exact=True,native_wrist_roots_exact=not bool(global_arches),
        correction_C2=True, selected_hand_joint_and_wrist_root_path_C2=not args.linear,
        whole_body_C2=False, source_join_C2=False,
        joint_RMS_acceleration_rad_s2=float(np.sqrt(np.sum((120./7.)*dq*dq/dt[:,None]**3)/(20*dt.sum()))) if not args.linear else None,
        joint_RMS_jerk_rad_s3=float(np.sqrt(np.sum(720.*dq*dq/dt[:,None]**5)/(20*dt.sum()))) if not args.linear else None,
        baseline_linear_velocity_jumps=True, baseline_linear_continuous_RMS_jerk_finite=False,
        rest_to_rest_at_each_native_frame=not args.linear, elegance_validated=False)
    if minimum_jerk is not None:
        from numpy.polynomial import Polynomial as P
        C=minimum_jerk.curve.coefficients
        def max_absolute(poly):
            xs=[0.,1.]+[float(r.real) for r in poly.deriv().roots() if abs(r.imag)<1e-9 and 0<r.real<1]
            return max(abs(poly(x)) for x in xs)
        def max_norm(polys):
            squared=sum((p*p for p in polys),P([0.]))
            xs=[0.,1.]+[float(r.real) for r in squared.deriv().roots() if abs(r.imag)<1e-9 and 0<r.real<1]
            return float(np.sqrt(max(0.,max(squared(x) for x in xs))))
        def rms(order):
            total=0.
            for c,h in zip(C[:,:,6:minimum_jerk.q_end],dt):
                for channel in c.T:
                    squared=P(channel).deriv(order)**2
                    integral=squared.integ()
                    total+=(integral(1.)-integral(0.))/h**(2*order-1)
            return float(np.sqrt(max(0.,total)/(20*dt.sum())))
        joint_peak=max(max_absolute(P(channel).deriv())/h for c,h in zip(C[:,:,6:minimum_jerk.q_end],dt) for channel in c.T)
        root_rates=[]
        for index,(c,h,amp) in enumerate(zip(C,dt,amplitudes)):
            polys=[P(c[:,j]).deriv()/h+(arch.deriv()*amp*.001/h if j==2 else P([0.])) for j in range(3)]
            for begin,end,height in global_arches:
                if begin<=index<end:
                    start_t=animation['frames'][begin]['t'];end_t=animation['frames'][end]['t'];span=end_t-start_t
                    transform=P([(animation['frames'][index]['t']-start_t)/span,h/span])
                    polys[2]+=arch.deriv()(transform)*height*.001/span
            root_rates.append(max_norm(polys))
        root_peak=max(root_rates)
        rotation_bound=max(max_norm([P(c[:,j]).deriv()/h for j in range(3,6)]) for c,h in zip(C,dt))
        motion.update(joint_peak_rad_s_bound=joint_peak, wrist_speed_m_s_bound=root_peak,
            rotation_peak_rad_s=rotation_bound, rotation_rate_bound_kind='SO3 exponential differential norm <=1',
            joint_RMS_acceleration_rad_s2=rms(2),joint_RMS_jerk_rad_s3=rms(3),
            rest_to_rest_at_each_native_frame=False, native_joint_curve_minimum_jerk=True,
            minimum_jerk_scope='Least squared-jerk quintic in bounded Bernstein controls with declared knot/rest constraints; NOT whole-motion optimum',
            selected_arm_arch_regularities_certified=False, C2_join_residuals=minimum_jerk.curve.join_residuals())
    display=copy.deepcopy(animation);display['frames']=frames
    display.update(diagnostic_only=True,performance_accepted=False,diagnostic_scope=protocol['scope'])
    publish(out/'sampled.anim.json', display)
    clear=bool(rows) and all(r['geometry_clear'] and r['front_region_contacts_clear'] and all(d['fulfilled'] for d in r['obligations']) for r in rows)
    clear=clear and motion['joint_peak_rad_s_bound']<=12.+1e-6 and motion['rotation_peak_rad_s']<=4.+1e-6 and motion['wrist_speed_m_s_bound']<=.8+1e-6 and motion['sampled_rates_clear'] and motion['sampled_arm_reach_clear']
    result=dict(schema='short-hand-C2-clearance-arch-result/v1',status='reported',protocol_sha256=sha(out/'PROTOCOL.json'),
        summary=summarize(rows), records=rows, motion=motion,
        sampled_left_geometry_and_duties_clear=clear, continuous_time_certified=False,
        actual_blender_audited=False, other_hand_and_body_acceptance=False,
        performance_accepted=False, rig_promoted=False)
    publish(out/'RESULT.json',result)
    print(json.dumps(dict(summary=result['summary'],motion=motion)),flush=True)
    print('ARCH_LEFT_SAMPLED_PASS; NOT_PERFORMANCE_ACCEPTANCE' if clear else 'ARCH_LEFT_SAMPLED_FAIL; NOT_PERFORMANCE_ACCEPTANCE',flush=True)
    return clear


if __name__ == '__main__':
    raise SystemExit(0 if main() else 2)
