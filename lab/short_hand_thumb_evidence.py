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
    names = ['short_hand_thumb_quality_ip30_probe_v1'] + [
        f'short_hand_thumb_quality_ip30_audit_{s}_v1' for s in 'abcd']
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
    actual_path = base/'short_hand_thumb_quality_ip30_actual_v1/ACTUAL.json'
    actual = json.loads(actual_path.read_text())
    for path, digest in actual['input_sha256'].items():
        if sha(ROOT/path) != digest:
            raise ValueError('Stale actual reconstruction: '+path)
    if not actual['actual_left_geometry_and_duties_clear']:
        raise ValueError('Actual selected meshes rejected')
    parity_path = base/'short_hand_thumb_quality_ip30_actual_v1/PARITY.json'
    parity = json.loads(parity_path.read_text())
    if not parity['passed']:
        raise ValueError('Actual topology/parity rejected')
    motion_path = base/'short_hand_thumb_quality_ip30_motion_v1/MOTION.json'
    motion = json.loads(motion_path.read_text())
    if not motion['exact_unselected_frame_identity'] or motion['angular_offset_hull_difference_rad'] != 0.:
        raise ValueError('Unselected pose or native joint derivatives changed')
    for path in [actual_path, parity_path, motion_path, Path(__file__)]:
        pins[str(path.relative_to(ROOT))] = sha(path)
    result = dict(schema='short-hand-thumb-evidence/v1', status='reported',
        input_sha256=pins, thumb_offset_deg=recipes[0][1], records=rows, summary=summary,
        actual_summary=actual['summary'],
        actual_max_vertex_residual_mm=max(r['maximum_error_mm'] for r in parity['records']),
        material_ratios=motion['candidate_over_baseline_ratios'],
        exact_unselected_frame_identity=True, native_joint_derivatives_unchanged=True,
        local_sampled_geometry_and_duties_clear=True,
        visual_decision='rejected: distal hook, wide base unchanged',
        naturalness_validated=False, continuous_time_certified=False,
        external_joins_validated=False, other_hand_body_interhand_audited=False,
        performance_accepted=False, rig_promoted=False)
    out = args.out.resolve()
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    publish(out, result)
    print(json.dumps(summary), flush=True)
    print('THUMB_71_SITE_CPU_AND_SELECTED_ACTUAL_PASS; VISUAL_REJECTED; NOT_PROMOTED')


if __name__ == '__main__':
    main()
