"""Pin and reconstruct the coordinated-thumb experiment, never production acceptance.

Preparation emits only the three original duty-neighbour frames (no audit claim).
Final verification requires the exact nonoverlapping 71-site union, matched poses,
unchanged input hashes, independently checked actual meshes, dynamics and exports.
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
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.short_hand_thumb_quality import load_context, base_frame, thumb_offset, EVIDENCE
from lab.short_hand_thumb_fold_frontier import unchanged
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import summarize

BASE = ROOT/'artifacts/realism'
OFFSET = [-3., -3., 3., 12.]
DUTY_INDICES = [9, 23, 45]


def pin_inputs(value):
    for relative, digest in value['input_sha256'].items():
        if sha(ROOT/relative) != digest:
            raise ValueError('Changed pinned input: '+relative)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare-duty-actual', type=Path)
    p.add_argument('--out', type=Path)
    args = p.parse_args()
    if bool(args.prepare_duty_actual) == bool(args.out):
        raise ValueError('Exactly one preparation or final verification mode required')
    context = load_context(); skin = Skin('L', scale=.7284)
    surface = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    control = json.loads(EVIDENCE.read_text())
    if not control['finite_sampled_left_pass'] or len(control['records']) != 71:
        raise ValueError('Exact clear pinned control required')
    pins = {str(Path(__file__).relative_to(ROOT)): sha(Path(__file__))}
    def record(path):
        pins[str(path.relative_to(ROOT))] = sha(path)
        return json.loads(path.read_text())
    record(EVIDENCE)
    if args.prepare_duty_actual:
        out = args.prepare_duty_actual.resolve()
        if out.exists():
            raise FileExistsError(out)
        before, after = [], []
        sites = []
        for i in DUTY_INDICES:
            r = control['records'][i]
            f = base_frame(context, r['segment'], r['fraction'], skin, surface)
            g = thumb_offset(context[3]['L'], f, np.deg2rad(OFFSET))
            if not unchanged(f, g):
                raise ValueError('Unselected pose changed')
            before.append(f); after.append(g)
            sites.append(dict(site_index=i, segment=r['segment'], fraction=r['fraction'], t=r['t']))
        out.mkdir(parents=True, exist_ok=False)
        for name, frames in [('before.anim.json', before), ('display.anim.json', after)]:
            animation = copy.deepcopy(context[1]); animation['frames'] = frames
            animation.update(diagnostic_scope='Three exact original duty neighbours, emission only', performance_accepted=False)
            publish(out/name, animation)
        publish(out/'duty_source.anim.json', context[2])
        publish(out/'SELECTION.json', dict(schema='coordinated-thumb-actual-selection/v1', status='reported', offset_deg=OFFSET, records=sites, geometry_audited=False, performance_accepted=False))
        print('THREE_ORIGINAL_DUTY_NEIGHBOURS_RECONSTRUCTED; AUDIT_PENDING')
        return True
    out = args.out.resolve()
    if out.exists():
        raise FileExistsError(out)
    rows = []
    for label, bounds in [('a',(0,24)), ('b',(24,48)), ('c',(48,71))]:
        directory = BASE/f'short_hand_thumb_coordinated_neg3_union_{label}_v1'
        result = record(directory/'RESULT.json'); pin_inputs(result)
        if result['offset_deg'] != OFFSET or result['pinned_union_slice'] != f'{bounds[0]}:{bounds[1]}' or result['selected_sites_pass'] is not True:
            raise ValueError('Incomplete or mixed candidate slice')
        before = record(directory/'before.anim.json'); after = record(directory/'display.anim.json')
        if len(result['records']) != bounds[1]-bounds[0] or len(before['frames']) != len(result['records']) or len(after['frames']) != len(result['records']):
            raise ValueError('Incomplete emitted poses')
        if record(directory/'duty_source.anim.json') != context[2]:
            raise ValueError('Original independently reconstructed duties changed')
        for index, row, old, new in zip(range(*bounds), result['records'], before['frames'], after['frames']):
            expected = control['records'][index]
            if (row['segment'], row['fraction'], row['t']) != (expected['segment'], expected['fraction'], expected['t']):
                raise ValueError('Pinned union site changed')
            canonical = base_frame(context, row['segment'], row['fraction'], skin, surface)
            changed = thumb_offset(context[3]['L'], canonical, np.deg2rad(OFFSET))
            if old != canonical or new != changed or not unchanged(old, new):
                raise ValueError('Changed emitted pose, keys or unselected frame')
            if not row['selected_sample_clear']:
                raise ValueError('Rejected CPU site')
            rows.append({**row, 'site_index': index})
    summary = summarize(rows)
    if len(rows) != 71 or len({(r['segment'], r['fraction']) for r in rows}) != 71 or (summary['geometry_clear'], summary['hold_pass'], summary['release_pass']) != (71,10,23):
        raise ValueError('Incomplete CPU geometry and original duties')
    actual_rows, maximum_error = [], 0.
    for directory, parity_name in [(BASE/'short_hand_thumb_coordinated_neg3_probe_v2','parity_limit_v1.json'), (BASE/'short_hand_thumb_coordinated_neg3_duty_actual_v1','PARITY.json')]:
        actual = record(directory/'ACTUAL.json'); pin_inputs(actual)
        parity = record(directory/parity_name)
        if not actual['actual_left_geometry_and_duties_clear'] or not parity['passed'] or parity['validation'] != 'complete' or parity['subdivision_levels'] != 2 or not parity['limit_surface'] or parity['tolerance_mm'] != .01:
            raise ValueError('Actual independent reconstruction incomplete or rejected')
        animation_path = Path(parity['source']); animation = record(animation_path)
        if sha(animation_path) != parity['source_sha256'] or len(actual['records']) != len(animation['frames']):
            raise ValueError('Stale actual source')
        for r, f in zip(actual['records'], animation['frames']):
            matches = [c for c in rows if abs(c['t']-r['t']) < 1e-12]
            if len(matches) != 1:
                raise ValueError('Actual site outside exact CPU union')
            c = matches[0]
            canonical = base_frame(context, c['segment'], c['fraction'], skin, surface)
            changed = thumb_offset(context[3]['L'], canonical, np.deg2rad(OFFSET))
            if f != changed or r['t'] != f['t'] or not r['selected_sample_clear']:
                raise ValueError('Actual mesh is not exact final recipe')
        actual_rows.extend(actual['records'])
        maximum_error = max(maximum_error, max(r['maximum_error_mm'] for r in parity['records']))
    actual_summary = summarize(actual_rows)
    if len({r['t'] for r in actual_rows}) != 6 or (actual_summary['geometry_clear'], actual_summary['hold_pass'], actual_summary['release_pass']) != (6,2,2):
        raise ValueError('Require six distinct actual sites and all original selected duties')
    motion = record(BASE/'short_hand_thumb_coordinated_neg3_motion_v1/MOTION.json'); pin_inputs(motion)
    if not np.allclose(motion['offset_deg'], OFFSET, rtol=0., atol=1e-12) or not motion['exact_unselected_frame_identity'] or not 0 <= motion['angular_offset_hull_difference_rad'] <= 1e-14:
        raise ValueError('Matched dynamics/unselected pose lineage failed')
    comparison = record(BASE/'short_hand_thumb_coordinated_selected_review_v1/COMPARATOR.json'); pin_inputs(comparison)
    visual = record(BASE/'short_hand_thumb_coordinated_selected_visual_v1/EXPORT.json'); pin_inputs(visual)
    if visual['actual_rendered_frames'] != 132:
        raise ValueError('Incomplete matched actual views')
    for movie in visual['movies']:
        if sha(ROOT/movie['path']) != movie['sha256'] or movie['full_decode_errors'] != 0:
            raise ValueError('Changed or undecodable rendered export')
    review_path = BASE/'short_hand_thumb_coordinated_selected_visual_v1/VISUAL_REVIEW.md'
    if not review_path.exists():
        raise ValueError('Critical matched visual review required, not inferred from renderer completion')
    pins[str(review_path.relative_to(ROOT))] = sha(review_path)
    control_negative = record(BASE/'short_hand_thumb_coordinated_pos3_control_v2/RESULT.json'); pin_inputs(control_negative)
    if control_negative['selected_sites_pass'] is not False or control_negative['records'][0]['self_intersections'] != 62:
        raise ValueError('Fresh-witness negative control missing')
    result = dict(schema='short-hand-thumb-coordinated-evidence/v1', status='reported', input_sha256=pins, offset_deg=OFFSET, records=rows, summary=summary, actual_records=actual_rows, actual_summary=actual_summary, maximum_actual_vertex_residual_mm=maximum_error, material_ratios=motion['candidate_over_baseline_ratios'], previous_selected_comparison=comparison['prior_offset_deg'], exact_unselected_frame_identity=True, native_joint_derivatives_unchanged=True, local_sampled_geometry_and_duties_clear=True, visual_review_path=str(review_path.relative_to(ROOT)), bind_and_weights_modified=False, anatomy_modified=False, external_joins_validated=False, other_hand_body_interhand_audited=False, continuous_time_certified=False, naturalness_validated=False, performance_accepted=False, rig_promoted=False)
    out.parent.mkdir(parents=True, exist_ok=True)
    publish(out,result)
    print(json.dumps(dict(cpu=summary, actual=actual_summary, parity_max_mm=maximum_error)))
    print('COORDINATED_THUMB_71_CPU_6_ACTUAL_AND_ORIGINAL_DUTIES_PASS; NOT_PROMOTED')
    return True


if __name__ == '__main__':
    raise SystemExit(0 if main() else 2)
