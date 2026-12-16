"""Pin exact bend-balance treatment and the original 71-site union; no promotion.

Preparation exports six distinct original/native duty sites. Final mode accepts
only unchanged complete geometry/duties, exact recipes and actual-mesh lineage.
Perceptual naturalness and source-exterior joins remain deliberately unaccepted.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.skin import Skin
from lab.short_hand_thumb_quality import load_context, base_frame, thumb_offset, EVIDENCE
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_thumb_fold_frontier import unchanged
from lab.short_hand_thumb_bend_distribution import PRIOR
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import summarize
BASE = ROOT/'artifacts/realism'
OFFSET = [-3., -3., 1., 9.]
ACTUAL = BASE/'short_hand_thumb_bend_balance_actual_v1'
SHARDS = [(name, begin, end) for name, begin, end in (('a', 0, 24), ('b', 24, 48), ('c', 48, 71))]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare', action='store_true')
    p.add_argument('--out', type=Path)
    args = p.parse_args()
    if args.prepare == bool(args.out):
        raise ValueError('Exactly preparation or final output required')
    context = load_context(); skin = Skin('L', scale=.7284); surface = surface_geometry(skin)[0]
    control = json.loads(EVIDENCE.read_text())
    if not control['finite_sampled_left_pass'] or len(control['records']) != 71:
        raise ValueError('Exact clear 71-site original control required')
    selected = [(0, 0.), (5, .25), (7, 1.)]+[(control['records'][k]['segment'], control['records'][k]['fraction']) for k in (9, 23, 45)]
    selected.sort(key=lambda s: base_frame(context, s[0], s[1], skin, surface)['t'])
    if len(set(selected)) != 6:
        raise ValueError('Six DISTINCT original/native duty times required')
    def recipe(s, offset):
        return thumb_offset(context[3]['L'], base_frame(context, s[0], s[1], skin, surface), np.deg2rad(offset))
    if args.prepare:
        if ACTUAL.exists():
            raise FileExistsError(ACTUAL)
        ACTUAL.mkdir()
        for filename, offset in [('before.anim.json', PRIOR), ('display.anim.json', OFFSET)]:
            a = copy.deepcopy(context[1]); a['frames'] = [recipe(s, offset) for s in selected]
            a.update(diagnostic_only=True, performance_accepted=False)
            publish(ACTUAL/filename, a)
        publish(ACTUAL/'duty_source.anim.json', context[2])
        publish(ACTUAL/'PREPARATION.json', dict(status='reported', sites=selected, offset_deg=OFFSET, actual_audited=False,
            input_sha256={str(EVIDENCE.relative_to(ROOT)): sha(EVIDENCE), str(Path(__file__).relative_to(ROOT)): sha(Path(__file__))}))
        print('SIX_ORIGINAL_AND_NATIVE_SITES_EXPORTED; NOT_AUDITED'); return True
    if args.out.exists():
        raise FileExistsError(args.out)
    pins = {str(Path(__file__).relative_to(ROOT)): sha(Path(__file__))}
    def read(path):
        pins[str(path.relative_to(ROOT))] = sha(path)
        return json.loads(path.read_text())
    def check_pins(value):
        for name, digest in value['input_sha256'].items():
            if sha(ROOT/name) != digest:
                raise ValueError('Changed measured input: '+name)
            pins[name] = digest
    read(EVIDENCE); rows = []; reconstructions = 0
    for name, begin, end in SHARDS:
        directory = BASE/f'short_hand_thumb_bend_balance_union_{name}_v1/candidate_00'
        result = read(directory/'RESULT.json'); check_pins(result)
        if result['offset_deg'] != OFFSET or result['prior_offset_deg'] != PRIOR or result['selected_sites_pass'] is not True or not result['anatomical_hull_clear']:
            raise ValueError('Exact clear measured treatment required')
        before, after = [read(directory/f)['frames'] for f in ('before.anim.json', 'display.anim.json')]
        if read(directory/'duty_source.anim.json') != context[2]:
            raise ValueError('Original duty scene changed')
        target = control['records'][begin:end]; actual = result['records']
        if len(before) != len(after) or len(after) != len(actual) or len(actual) != len(target):
            raise ValueError('Exact shard frame count required')
        for k, (b, a, row, c) in enumerate(zip(before, after, actual, target)):
            s = (c['segment'], c['fraction'])
            if (row['segment'], row['fraction'], row['t']) != (c['segment'], c['fraction'], c['t']):
                raise ValueError('Exact original sites required')
            if b != recipe(s, PRIOR) or a != recipe(s, OFFSET) or not unchanged(b, a):
                raise ValueError('Exact before/after reconstruction required')
            if not row['geometry_clear'] or not row['front_region_contacts_clear'] or row['self_intersections'] or row['instrument']['triangle_intersections'] or not all(o['fulfilled'] for o in row['obligations']):
                raise ValueError('Original unchanged geometry/duty gate failed')
            merged = dict(row); merged['site_index'] = begin+k; rows.append(merged); reconstructions += 2
    if len(rows) != 71 or len(set((r['segment'], r['fraction']) for r in rows)) != 71:
        raise ValueError('Exact distinct original union required')
    summary = summarize(rows)
    if any(summary[k] != v for k, v in dict(samples=71, geometry_clear=71, hold_pass=10, hold_count=10, release_pass=23, release_count=23).items()):
        raise ValueError('Unchanged union duty counts required')
    prep = read(ACTUAL/'PREPARATION.json')
    # Preserve the original preparer bytes: a later merger-only path fix must
    # not rewrite preparation provenance or pretend its old hash is current.
    for name, digest in prep['input_sha256'].items():
        source = ACTUAL/'PREPARER_SOURCE.py' if name == str(Path(__file__).relative_to(ROOT)) else ROOT/name
        if sha(source) != digest:
            raise ValueError('Changed preparation source: '+name)
        pins[str(source.relative_to(ROOT))] = digest
    if [tuple(s) for s in prep['sites']] != selected or prep['offset_deg'] != OFFSET:
        raise ValueError('Exact distinct actual site selection required')
    animation = read(ACTUAL/'display.anim.json')
    if animation['frames'] != [recipe(s, OFFSET) for s in selected]:
        raise ValueError('Actual frames must reconstruct exactly')
    actual = read(ACTUAL/'ACTUAL.json'); check_pins(actual)
    parity = read(ACTUAL/'PARITY.json')
    if actual['input_sha256'][str((ACTUAL/'display.anim.json').relative_to(ROOT))] != sha(ACTUAL/'display.anim.json'):
        raise ValueError('Actual input content stale')
    if parity['source_sha256'] != sha(ACTUAL/'display.anim.json') or parity['passed'] is not True or parity['validation'] != 'complete' or parity['tolerance_mm'] != .01:
        raise ValueError('Exact unchanged complete parity required')
    if not actual['actual_left_geometry_and_duties_clear'] or actual['summary']['geometry_clear'] != 6 or len(actual['records']) != 6:
        raise ValueError('Every actual site must pass')
    review = BASE/'short_hand_thumb_bend_balance_review_v1/candidate_00'
    r = read(review/'RESULT.json'); check_pins(r)
    for filename, offset in [('before.anim.json', PRIOR), ('display.anim.json', OFFSET)]:
        a = read(review/filename)
        sites = [(i, k/4) for i in range(8) for k in range(4)]+[(7, 1.)]
        if a['frames'] != [recipe(s, offset) for s in sites]:
            raise ValueError('Every visual input must exactly reconstruct')
        reconstructions += len(sites)
    export_path = BASE/'short_hand_thumb_bend_balance_visual_v1/EXPORT.json'
    export = read(export_path); check_pins(export)
    for film in export['movies']:
        movie = ROOT/film['path']
        pins[str(movie.relative_to(ROOT))] = sha(movie)
        if film['sha256'] != sha(movie):
            raise ValueError('Changed movie export')
    review_text = BASE/'short_hand_thumb_bend_balance_visual_v1/VISUAL_REVIEW.md'
    pins[str(review_text.relative_to(ROOT))] = sha(review_text)
    pins[str((BASE/'short_hand_thumb_bend_balance_visual_v1/CAMERAS.json').relative_to(ROOT))] = sha(BASE/'short_hand_thumb_bend_balance_visual_v1/CAMERAS.json')
    motion = read(BASE/'short_hand_thumb_bend_balance_motion_v1/MOTION.json'); check_pins(motion)
    if motion['prior_offset_deg'] != PRIOR or motion['candidate_offset_deg'] != OFFSET or not motion['unselected_exact']:
        raise ValueError('Exact matched motion comparator required')
    shape = dict(maximum_edge_turn_prior_range_deg=[min(r['matched_shape']['prior']['maximum_edge_turn_deg'] for r in rows), max(r['matched_shape']['prior']['maximum_edge_turn_deg'] for r in rows)],
                 maximum_edge_turn_candidate_range_deg=[min(r['matched_shape']['candidate']['maximum_edge_turn_deg'] for r in rows), max(r['matched_shape']['candidate']['maximum_edge_turn_deg'] for r in rows)],
                 all_sites_maximum_edge_turn_reduced=all(r['matched_shape']['maximum_edge_turn_delta_deg'] < 0 for r in rows),
                 maximum_tip_displacement_mm=max(r['matched_shape']['tip_displacement_mm'] for r in rows),
                 maximum_distal_edge_vector_change_mm=max(r['matched_shape']['distal_edge_vector_change_mm'] for r in rows))
    result = dict(schema='short-hand-thumb-bend-balance-evidence/v1', status='reported', input_sha256=pins,
        prior_offset_deg=PRIOR, offset_deg=OFFSET, summary=summary, actual_summary=actual['summary'],
        maximum_actual_vertex_parity_mm=max(r['maximum_error_mm'] for r in parity['records']),
        exact_reconstructed_frames=reconstructions+6, matched_shape=shape, records=rows,
        matched_motion_ratios=motion['ratios'], geometry_and_original_duties_at_declared_sites_pass=True,
        perceptual_review_required=True, external_joins_validated=False, continuous_time_certified=False,
        interhand_audited=False, body_audited=False, naturalness_validated=False, performance_accepted=False, rig_promoted=False)
    args.out.parent.mkdir(parents=True, exist_ok=True); publish(args.out, result)
    print(json.dumps(dict(summary=summary, actual=actual['summary'], matched_shape=shape, matched_motion_ratios=motion['ratios'])))
    print('BEND_BALANCE_71_CPU_6_ACTUAL_ORIGINAL_DUTIES_EXACT_RECONSTRUCTION_PASS; NOT_PROMOTED')
    return True


if __name__ == '__main__':
    raise SystemExit(0 if main() else 2)
