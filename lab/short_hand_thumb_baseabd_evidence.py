"""Combine disjoint thumb-only audits; fail closed on stale or changed recipes."""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.native_joint_path_trial import sha, publish
from lab.native_joint_path_audit import summarize


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    base = ROOT/'artifacts/realism'
    names = ['short_hand_thumb_quality_baseabd_probe_v1'] + [
        f'short_hand_thumb_quality_baseabd_audit_{s}_v1' for s in 'abcd']
    recipes, rows, pins = [], [], {}
    for name in names:
        directory = base/name
        protocol = json.loads((directory/'PROTOCOL.json').read_text())
        for path, digest in protocol['input_sha256'].items():
            if sha(ROOT/path) != digest:
                raise ValueError('Stale input: '+path)
        result = json.loads((directory/'candidate/RESULT.json').read_text())
        # Result v1 does not pin emitted poses. Reconstruct each candidate
        # against the canonical source recipe instead of inventing a digest.
        import numpy as np
        from lab.short_hand_thumb_quality import load_context, base_frame, thumb_offset
        from blockout.skin import Skin
        from blockout.subdivision import catmull_clark
        if not recipes:
            context = load_context()
            skin = Skin('L', scale=.7284)
            surface = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
        before = json.loads((directory/'candidate/before.anim.json').read_text())
        after = json.loads((directory/'candidate/display.anim.json').read_text())
        if len(before['frames']) != len(result['records']) or len(after['frames']) != len(result['records']):
            raise ValueError('Changed emitted frame count')
        for row, old, new in zip(result['records'], before['frames'], after['frames']):
            canonical = base_frame(context, row['segment'], row['fraction'], skin, surface)
            changed = thumb_offset(context[3]['L'], canonical, np.deg2rad(result['offset_deg']))
            if old != canonical or new != changed:
                raise ValueError('Changed emitted pose or key command')
        for filename in ('display.anim.json', 'before.anim.json'):
            path = directory/'candidate'/filename
            pins[str(path.relative_to(ROOT))] = sha(path)
        if not result['selected_sites_pass']:
            raise ValueError('Rejected input: '+name)
        recipes.append((protocol['fit_directory'], result['offset_deg'],
                        protocol['input_sha256']))
        rows.extend(result['records'])
        for path in [directory/'PROTOCOL.json', directory/'candidate/RESULT.json']:
            pins[str(path.relative_to(ROOT))] = sha(path)
    if any(recipe != recipes[0] for recipe in recipes):
        raise ValueError('Cannot mix treatment or reconstruction inputs')
    ids = [r['site_index'] for r in rows]
    if sorted(ids) != list(range(71)) or len(set(ids)) != 71:
        raise ValueError('Expected exact nonoverlapping original 71-site union')
    rows.sort(key=lambda r: r['site_index'])
    summary = summarize(rows)
    if summary['geometry_clear'] != 71 or summary['hold_pass'] != 10 or summary['release_pass'] != 23:
        raise ValueError('Incomplete original geometry/duty union')
    actual_path = base/'short_hand_thumb_quality_baseabd_actual_v1/ACTUAL.json'
    actual = json.loads(actual_path.read_text())
    for path, digest in actual['input_sha256'].items():
        if sha(ROOT/path) != digest:
            raise ValueError('Stale actual reconstruction: '+path)
    if not actual['actual_left_geometry_and_duties_clear']:
        raise ValueError('Actual selected meshes rejected')
    parity_path = base/'short_hand_thumb_quality_baseabd_actual_v1/PARITY.json'
    parity = json.loads(parity_path.read_text())
    if not parity['passed']:
        raise ValueError('Actual topology/parity rejected')
    motion_path = base/'short_hand_thumb_quality_baseabd_motion_v1/MOTION.json'
    motion = json.loads(motion_path.read_text())
    for path, digest in motion['input_sha256'].items():
        if sha(ROOT/path) != digest:
            raise ValueError('Stale matched motion: '+path)
    # Translated float hull subtraction has roundoff. 1e-14 rad is an algebra
    # tolerance, NOT a relaxation of any geometry or original-duty check.
    residual = motion['angular_offset_hull_difference_rad']
    if not motion['exact_unselected_frame_identity'] or not 0 <= residual <= 1e-14:
        raise ValueError('Unselected pose or native joint derivatives changed')
    extra_path = base/'short_hand_thumb_quality_baseabd_duty_actual_v1/ACTUAL.json'
    extra = json.loads(extra_path.read_text())
    for path, digest in extra['input_sha256'].items():
        if sha(ROOT/path) != digest:
            raise ValueError('Stale duty-neighbor actual reconstruction: '+path)
    if not extra['actual_left_geometry_and_duties_clear']:
        raise ValueError('Duty-neighbor actual reconstruction rejected')
    actual_rows = actual['records'] + extra['records']
    if len({r['t'] for r in actual_rows}) != 6:
        raise ValueError('Require six distinct actual sites')
    actual_summary = summarize(actual_rows)
    if actual_summary['geometry_clear'] != 6 or actual_summary['hold_pass'] != 2 or actual_summary['release_pass'] != 2:
        raise ValueError('Incomplete actual geometry/duty set')
    extra_parity_path = extra_path.with_name('PARITY.json')
    extra_parity = json.loads(extra_parity_path.read_text())
    if not extra_parity['passed']:
        raise ValueError('Original duty-neighbor parity rejected')
    visual_path = base/'short_hand_thumb_quality_baseabd_visual_v1/EXPORT.json'
    visual = json.loads(visual_path.read_text())
    for path, digest in visual['input_sha256'].items():
        if sha(ROOT/path) != digest:
            raise ValueError('Stale matched rendered input: '+path)
    for movie in visual['movies']:
        if sha(ROOT/movie['path']) != movie['sha256'] or movie['full_decode_errors'] != 0:
            raise ValueError('Changed or undecodable export')
    review_path = visual_path.with_name('VISUAL_REVIEW.md')
    for path in [actual_path, extra_path, parity_path, extra_parity_path,
                 motion_path, visual_path, review_path, Path(__file__)]:
        pins[str(path.relative_to(ROOT))] = sha(path)
    result = dict(schema='short-hand-thumb-evidence/v1', status='reported',
        input_sha256=pins, thumb_offset_deg=recipes[0][1], records=rows, summary=summary,
        actual_summary=actual_summary, actual_records=actual_rows,
        actual_max_vertex_residual_mm=max(r['maximum_error_mm'] for p in (parity, extra_parity) for r in p['records']),
        material_ratios=motion['candidate_over_baseline_ratios'],
        exact_unselected_frame_identity=True, native_joint_derivatives_unchanged=True,
        local_sampled_geometry_and_duties_clear=True,
        visual_decision='subtle less-splayed improvement in matched still and four in-motion sites; rigid base remains',
        naturalness_validated=False, continuous_time_certified=False,
        external_joins_validated=False, other_hand_body_interhand_audited=False,
        performance_accepted=False, rig_promoted=False)
    out = args.out.resolve()
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    publish(out, result)
    print(json.dumps(summary), flush=True)
    print('THUMB_BASEABD_71_SITE_CPU_AND_SELECTED_ACTUAL_PASS; SUBTLE_VISUAL_IMPROVEMENT; NOT_PROMOTED')


if __name__ == '__main__':
    main()
