"""Thumb-only constant-offset silhouette experiment on the sampled-clear path.

No anatomy/calibration/default controller changes. The original complete skin,
key scene, ownership ledger and physical clock remain authoritative. Constant
joint offsets preserve angle derivatives INSIDE the crop, not material jerk or
exterior joins. All changed skin needs fresh geometry and duty checks.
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
from blockout.rig.pose_io import require_current_hand_model
from blockout.rig.skin_contact import pose_vector
from blockout.skin import Skin
from lab.short_hand_clearance_arch import ContactGuardedPath, actuate
from lab.short_hand_root_lift import lifted_frame, polynomial_metrics
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_playing_audit import evaluate_vertices
from lab.short_hand_release_event_trial import rates
from lab.native_joint_path_audit import summarize
from lab.native_joint_path_trial import publish, sha

FIT = ROOT/'artifacts/realism/short_hand_total_root_measured_fit_v1/FIT.json'
EVIDENCE = ROOT/'artifacts/realism/short_hand_total_root_measured_evidence_v1/MERGED_CPU.json'


def protect_original_thumb(view, begin, end, preparation_sec=.15, release_sec=.15):
    """Fail closed for any original thumb/ambiguous owner near the whole crop.

    Inspect all scheduled physical actions, not just the trimmed held-note gate
    or emitted activation. This is a conservative laboratory protection window,
    not acceptance of the musical preparation/release movement.
    """
    if not all(np.isfinite(x) for x in (begin, end, preparation_sec, release_sec)) or begin > end or min(preparation_sec, release_sec) < 0:
        raise ValueError('Finite ordered crop and nonnegative protection margins required')
    for row in view['key_action_ledger']['records']:
        if row['hand'] != 'L':
            continue
        source = row['source']
        if source['start']-preparation_sec > end or source['end']+release_sec < begin:
            continue
        actions = row['scheduled_actions']
        if not actions:
            raise ValueError('Missing original ownership near crop')
        for action in actions:
            if action['start']-preparation_sec > end or action['end']+release_sec < begin:
                continue
            owner = action.get('finger')
            if type(owner) is not int or not 0 <= owner < 5 or owner == 0:
                raise ValueError('Original thumb/ambiguous approach, attack, hold or release must be protected')


def thumb_offset(rig, frame, offset_rad):
    """Exact fixed-root/all-other-digit correction; refuse active/assigned thumb.

    No clipping to limits: a bounded candidate is required, not a silently
    changed offset that introduces temporal derivative discontinuities.
    """
    offset = np.asarray(offset_rad, float)
    width = int(rig.sl[1])
    if rig.side != 'L' or offset.shape != (width,) or not np.isfinite(offset).all():
        raise ValueError('Explicit finite left-thumb coordinate offset required')
    hand = frame['hands']['L']
    if hand['assigned_keys'][0] is not None or hand['activation'][0] != 0:
        raise ValueError('Selected thumb must be inactive and unassigned')
    out = copy.deepcopy(frame)
    if not np.any(offset):
        return out
    vector = pose_vector(rig, hand)
    vector[6:6+width] += offset
    if np.any(vector[6:] < rig.lo-1e-10) or np.any(vector[6:] > rig.hi+1e-10):
        raise ValueError('Offset violates unchanged joint limits; never clip')
    _, _, points = rig.points(vector, np.asarray(hand['root']['rot']))
    new_angles = rig.angles(vector)
    # Preserve every unselected serialized joint and point exactly, not merely
    # within an FK tolerance after recomputing the whole hand.
    changed = out['hands']['L']
    for bone, dofs in [(b, d) for b, d, *_ in rig.chains[0].dofs]:
        changed['angles'][bone][dofs] = new_angles[bone][dofs]
    changed['fingers'][0] = np.asarray(points[0]).tolist()
    changed['pads'][0] = np.asarray(rig.effectors(points, rig._rots)[0]).tolist()
    return out


def silhouette(frame):
    """FK descriptors only: distances are not clinical or perceptual quality."""
    fingers = np.asarray(frame['hands']['L']['fingers'])
    thumb, index = fingers[:2]
    a, b = thumb[-1]-thumb[0], index[-1]-index[0]
    angle = np.degrees(np.arccos(np.clip(np.dot(a, b)/(np.linalg.norm(a)*np.linalg.norm(b)), -1., 1.)))
    return dict(thumb_index_ray_angle_deg=float(angle),
                thumb_index_tip_distance_mm=float(1000*np.linalg.norm(thumb[-1]-index[-1])),
                thumb_tip_height_mm=float(1000*thumb[-1, 2]))


def load_context(fit_path=FIT):
    fit = json.loads(fit_path.read_text())
    for name, digest in fit['input_sha256'].items():
        if sha(ROOT/name) != digest:
            raise ValueError('Stale fit input: '+name)
    source = ROOT/fit['directory']
    animation = json.loads((source/'display.anim.json').read_text())
    view = json.loads((source/'duty_source.anim.json').read_text())
    require_current_hand_model(animation); require_current_hand_model(view)
    if animation['hand_scale'] != .7284 or animation.get('speed', 1.) != 1.:
        raise ValueError('Unchanged current anatomy and original source clock required')
    protect_original_thumb(view, animation['start']+animation['frames'][0]['t'], animation['start']+animation['frames'][-1]['t'])
    rigs = {s: HandRig(s) for s in 'LR'}
    path = ContactGuardedPath(rigs['L'], animation['frames'], fit['rest_knots'])
    if path.curve.times.tolist() != fit['times']:
        raise ValueError('Exact fit clock required')
    return fit, animation, view, rigs, path


def base_frame(context, i, u, skin, surface):
    fit, animation, _, rigs, path = context
    frame = lifted_frame(animation, i, u, rigs, path, np.asarray(fit['coefficients_m']))
    actuate(animation, frame, skin, surface)
    return frame


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--offset-deg', default='0,0,12,15', help='CMC abd/flex, MCP flex, IP flex constant offsets')
    p.add_argument('--probe', action='store_true', help='Three bounded proposals at entry, free lift and exit; not whole crop')
    p.add_argument('--audit-sites', help='Disjoint indices in original exact 71-site list')
    p.add_argument('--review-only', action='store_true', help='33 exact quarter sites; no geometry verdict')
    args = p.parse_args(); out = args.out.resolve()
    if out.exists():
        raise FileExistsError(out)
    context = load_context(); fit, animation, view, rigs, path = context
    skin = Skin('L', scale=.7284); surface = surface_geometry(skin)[0]
    evidence = json.loads(EVIDENCE.read_text())
    if evidence.get('finite_sampled_left_pass') is not True:
        raise ValueError('Pinned clear baseline evidence required')
    sites = [(int(r['segment']), float(r['fraction'])) for r in evidence['records']]
    selected = ([int(x) for x in args.audit_sites.split(',')] if args.audit_sites else list(range(len(sites))))
    if not selected or selected != sorted(set(selected)) or min(selected) < 0 or max(selected) >= len(sites):
        raise ValueError('Ordered unique exact site indices required')
    offsets = ([('mild', [0, 0, 6, 8]), ('curled', [0, 0, 12, 15]), ('opposed', [0, 4, 12, 15])]
               if args.probe else [('candidate', [float(x) for x in args.offset_deg.split(',')])])
    if args.probe:
        sites = [(0, 0.), (6, 0.), (7, 1.)]; selected = list(range(3))
    elif args.review_only:
        sites = [(i, k/4) for i in range(8) for k in range(4)]+[(7, 1.)]; selected = list(range(33))
    # A constant offset preserves the baseline C2 derivatives, and the original
    # Bernstein hull plus that same translation certifies anatomical bounds at
    # ALL times in the crop. Full-skin clearance remains a sampled question.
    thumb_width = int(rigs['L'].sl[1])
    for _, values in offsets:
        offset = np.deg2rad(values)
        if offset.shape != (thumb_width,) or not np.isfinite(offset).all():
            raise ValueError('One finite offset per native thumb DOF required')
        controls = path.curve.controls[:, :, 6:6+thumb_width] + offset
        if np.any(controls < rigs['L'].lo[:thumb_width]-1e-10) or np.any(controls > rigs['L'].hi[:thumb_width]+1e-10):
            raise ValueError('Constant offset leaves anatomical hull between sampled sites')
    out.mkdir(parents=True, exist_ok=False)
    files = [Path(__file__), FIT, EVIDENCE, ROOT/'blockout/hand_model/skin_bind.npz',
             ROOT/'blockout/hand_model/skeleton.json', ROOT/'blockout/rig/hand.py',
             ROOT/'lab/short_hand_playing_audit.py', ROOT/'lab/native_joint_path_audit.py',
             ROOT/'lab/short_hand_clearance_arch.py', ROOT/'lab/short_hand_root_lift.py']
    pins = {str(f.relative_to(ROOT)): sha(f) for f in files}
    publish(out/'duty_source.anim.json', view)
    results = []
    for name, offset_deg in offsets:
        offset = np.deg2rad(offset_deg); rows = []; before = []; after = []
        for idx in selected:
            i, u = sites[idx]
            base = base_frame(context, i, u, skin, surface)
            frame = thumb_offset(rigs['L'], base, offset)
            # Original keyboard command is retained. A new thumb touch must not
            # silently actuate or relabel a key to evade the original duties.
            audit = {} if args.review_only else evaluate_vertices(view, frame, 'L', surface[0]@skin.from_frame(frame['hands']['L']), skin, surface)
            clear = None if args.review_only else bool(audit['geometry_clear'] and audit['front_region_contacts_clear'] and all(d['fulfilled'] for d in audit['obligations']))
            row = dict(site_index=idx, segment=i, fraction=u, t=frame['t'], selected_sample_clear=clear,
                       before_silhouette=silhouette(base), after_silhouette=silhouette(frame), **audit)
            rows.append(row); before.append(base); after.append(frame)
            print(json.dumps(dict(name=name, site=idx, clear=clear,
                triangles=audit.get('instrument', {}).get('triangle_intersections'), self_crossings=audit.get('self_intersections'),
                before_ray_deg=row['before_silhouette']['thumb_index_ray_angle_deg'], after_ray_deg=row['after_silhouette']['thumb_index_ray_angle_deg'])), flush=True)
        d = out/name; d.mkdir()
        for filename, frames in [('before.anim.json', before), ('display.anim.json', after)]:
            result = copy.deepcopy(animation); result['frames'] = frames
            result.update(diagnostic_only=True, performance_accepted=False, diagnostic_scope='Local constant free-thumb offset; changed exterior poses/joins not accepted')
            publish(d/filename, result)
        publish(d/'duty_source.anim.json', view)
        sample_rates = [rates(first, second, 'L', rigs['L']) for first, second in zip(after, after[1:])]
        clear = None if args.review_only else all(r['selected_sample_clear'] for r in rows) and all(r['clear'] for r in sample_rates)
        result = dict(name=name, offset_deg=offset_deg, records=rows,
            summary=None if args.review_only else summarize(rows), sampled_rates=sample_rates, selected_sites_pass=clear,
            angular_derivative_invariance_inside_crop=True, material_jerk_invariance_claimed=False,
            all_71_original_sites_audited=not args.probe and not args.review_only and len(selected)==71,
            actual_blender_audited=False, exterior_joins_validated=False, naturalness_validated=False,
            continuous_time_certified=False, performance_accepted=False, rig_promoted=False)
        publish(d/'RESULT.json', result); results.append(result)
    report = dict(schema='short-hand-thumb-quality/v1', status='reported', input_sha256=pins,
        fit_directory=fit['directory'], offsets=offsets, audit_site_indices=selected,
        probe=args.probe, review_only=args.review_only, results=results,
        baseline_analytic_metrics=polynomial_metrics(path, np.asarray(fit['coefficients_m'])),
        notes='Constant angle translation changes posture but not joint derivatives in the crop. Full material/arm dynamics, perception and exterior joins are not accepted.',
        performance_accepted=False, rig_promoted=False)
    publish(out/'PROTOCOL.json', report)
    for f in files:
        if f.suffix == '.py':
            frozen = out/'source'/f.relative_to(ROOT); frozen.parent.mkdir(parents=True, exist_ok=True); frozen.write_bytes(f.read_bytes())
    if args.review_only:
        print('THUMB_REVIEW_RECONSTRUCTED; GEOMETRY_UNCHECKED'); return True
    ok = all(r['selected_sites_pass'] for r in results)
    print('THUMB_SELECTED_CPU_PASS; NOT_PERFORMANCE_ACCEPTANCE' if ok else 'THUMB_SELECTED_CPU_FAIL; NOT_PERFORMANCE_ACCEPTANCE')
    return ok


if __name__ == '__main__':
    raise SystemExit(0 if main() else 2)
