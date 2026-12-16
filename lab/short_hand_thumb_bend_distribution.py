"""Matched non-cancelling thumb bend redistribution; opt-in local research only.

Declare a distal-to-proximal flexion transfer, then run the COMPLETE unchanged
skin/instrument/original-duty gates. Native angle or tip-distance scores are
not perceptual acceptance. The newest measured coordinated pose is comparator.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import time
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.short_hand_thumb_quality import load_context, base_frame, thumb_offset, FIT, EVIDENCE
from lab.short_hand_thumb_fold_frontier import unchanged
from lab.short_hand_playing_audit import evaluate_vertices
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import summarize

PRIOR = [-3., -3., 3., 12.]
PROPOSALS = [[-3., -3., 6., 9.], [-3., -3., 9., 6.],
             [-3., -3., 12., 3.], [-3., -6., 12., 6.]]


def shape(frame):
    """Actual FK edge turn, not a flex-angle comfort or anatomical quality score."""
    points = np.asarray(frame['hands']['L']['fingers'][0])
    edges = np.diff(points, axis=0)
    unit = edges / np.linalg.norm(edges, axis=1)[:, None]
    turns = np.rad2deg(np.arccos(np.clip(np.sum(unit[:-1]*unit[1:], axis=1), -1., 1.)))
    return dict(mcp_edge_turn_deg=float(turns[0]), ip_edge_turn_deg=float(turns[1]),
                maximum_edge_turn_deg=float(turns.max()), tip_mm=(points[-1]*1000.).tolist())


def descriptors(prior, candidate, skin, surface):
    a, b = [shape(f) for f in (prior, candidate)]
    points = [np.asarray(f['hands']['L']['fingers'][0]) for f in (prior, candidate)]
    vertices = [np.asarray(surface[0]@skin.from_frame(f['hands']['L'])) for f in (prior, candidate)]
    material = np.linalg.norm(vertices[1]-vertices[0], axis=1)*1000.
    edges = [np.diff(p, axis=0) for p in points]
    return dict(prior=a, candidate=b,
                maximum_edge_turn_delta_deg=b['maximum_edge_turn_deg']-a['maximum_edge_turn_deg'],
                distal_edge_vector_change_mm=float(np.linalg.norm(edges[1][-1]-edges[0][-1])*1000.),
                middle_edge_vector_change_mm=float(np.linalg.norm(edges[1][1]-edges[0][1])*1000.),
                tip_displacement_mm=float(np.linalg.norm(points[1][-1]-points[0][-1])*1000.),
                full_skin_max_displacement_mm=float(material.max()),
                full_skin_rms_displacement_mm=float(np.sqrt(np.mean(material**2))))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--mode', choices=('screen', 'audit', 'review'), default='screen')
    p.add_argument('--offset-deg', help='Explicit candidate, CMC abd/flex, MCP flex, IP flex')
    p.add_argument('--site-range', help='Audit: half-open slice of the exact 71-site union')
    args = p.parse_args(); out = args.out.resolve()
    if out.exists():
        raise FileExistsError(out)
    if args.mode != 'screen' and not args.offset_deg:
        raise ValueError('Explicit single treatment required for audit/review')
    if args.site_range and args.mode != 'audit':
        raise ValueError('Site slices apply only to the original audit union')
    context = load_context(); fit, animation, view, rigs, path = context
    skin = Skin('L', scale=.7284)
    surface = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    control = json.loads(EVIDENCE.read_text())
    if not control['finite_sampled_left_pass'] or len(control['records']) != 71:
        raise ValueError('Exact clear control required')
    proposals = [[float(x) for x in args.offset_deg.split(',')]] if args.offset_deg else PROPOSALS
    if args.mode == 'screen':
        sites = [(0, 0.)]
    elif args.mode == 'review':
        sites = [(i, k/4) for i in range(8) for k in range(4)]+[(7, 1.)]
    else:
        sites = [(int(r['segment']), float(r['fraction'])) for r in control['records']]
        if args.site_range:
            bounds = [int(x) for x in args.site_range.split(':')]
            if len(bounds) != 2 or not 0 <= bounds[0] < bounds[1] <= len(sites):
                raise ValueError('Nonempty half-open slice required')
            sites = sites[bounds[0]:bounds[1]]
    files = [Path(__file__), FIT, EVIDENCE,
             ROOT/'lab/short_hand_thumb_quality.py', ROOT/'lab/short_hand_thumb_fold_frontier.py',
             ROOT/'lab/short_hand_playing_audit.py', ROOT/'blockout/skin.py',
             ROOT/'blockout/mesh_self.py', ROOT/'blockout/triangle_contact.py',
             ROOT/'blockout/hand_model/skin_bind.npz', ROOT/'blockout/hand_model/skeleton.json',
             ROOT/'blockout/rig/hand.py', ROOT/'blockout/rig/ik.py']
    pins = {str(f.relative_to(ROOT)): sha(f) for f in files}
    out.mkdir(parents=True, exist_ok=False)
    publish(out/'PROTOCOL.json', dict(schema='short-hand-thumb-bend-distribution-protocol/v1',
        status='reported', input_sha256=pins, prior_offset_deg=PRIOR, proposed_offsets_deg=proposals,
        mode=args.mode, sites=sites, site_range=args.site_range,
        anatomy_modified=False, clock_modified=False, performance_accepted=False, rig_promoted=False))
    begin = time.monotonic(); results = []
    for candidate_index, values in enumerate(proposals):
        offset = np.deg2rad(values)
        if offset.shape != (4,) or not np.isfinite(offset).all():
            raise ValueError('Explicit finite four-coordinate treatment required')
        controls = path.curve.controls[:, :, 6:10]+offset
        bounded = bool(np.all(controls >= rigs['L'].lo[:4]-1e-10) and np.all(controls <= rigs['L'].hi[:4]+1e-10))
        d = out/f'candidate_{candidate_index:02d}'; d.mkdir()
        if not bounded:
            result = dict(offset_deg=values, anatomical_hull_clear=False, selected_sites_pass=False)
            publish(d/'RESULT.json', result); results.append(result); continue
        rows = []; before = []; after = []
        for k, (i, u) in enumerate(sites):
            base = base_frame(context, i, u, skin, surface)
            prior = thumb_offset(rigs['L'], base, np.deg2rad(PRIOR))
            frame = thumb_offset(rigs['L'], base, offset)
            if not unchanged(prior, frame):
                raise ValueError('Unselected pose, key scene or ownership changed')
            audit = {} if args.mode == 'review' else evaluate_vertices(view, frame, 'L', np.asarray(surface[0]@skin.from_frame(frame['hands']['L'])), skin, surface)
            clear = None if args.mode == 'review' else bool(audit['geometry_clear'] and audit['front_region_contacts_clear'] and all(o['fulfilled'] for o in audit['obligations']))
            row = dict(site_index=k, segment=i, fraction=u, t=frame['t'], selected_sample_clear=clear,
                       matched_shape=descriptors(prior, frame, skin, surface), **audit)
            publish(d/f'site_{k:03d}.json', row)
            rows.append(row); before.append(prior); after.append(frame)
            print(json.dumps(dict(offset_deg=values, site=k, clear=clear,
                self_crossings=audit.get('self_intersections'), key_triangles=audit.get('instrument', {}).get('triangle_intersections'),
                prior_shape=row['matched_shape']['prior'], candidate_shape=row['matched_shape']['candidate'])), flush=True)
        for filename, frames in [('before.anim.json', before), ('display.anim.json', after)]:
            value = copy.deepcopy(animation); value['frames'] = frames
            value.update(diagnostic_only=True, performance_accepted=False,
                         diagnostic_scope='Matched thumb bend redistribution; exterior joins not accepted')
            publish(d/filename, value)
        publish(d/'duty_source.anim.json', view)
        result = dict(schema='short-hand-thumb-bend-distribution/v1', status='reported', input_sha256=pins,
            prior_offset_deg=PRIOR, offset_deg=values, anatomical_hull_clear=True, records=rows,
            summary=None if args.mode == 'review' else summarize(rows),
            selected_sites_pass=None if args.mode == 'review' else all(r['selected_sample_clear'] for r in rows),
            all_original_71_sites_audited=args.mode == 'audit' and not args.site_range,
            pinned_union_slice=args.site_range, actual_blender_audited=False, external_joins_validated=False,
            naturalness_validated=False, continuous_time_certified=False, performance_accepted=False, rig_promoted=False)
        publish(d/'RESULT.json', result); results.append(result)
    publish(out/'RESULT.json', dict(schema='short-hand-thumb-bend-distribution-run/v1', status='reported',
        input_sha256=pins, results=results, seconds=time.monotonic()-begin,
        screen_is_entry_only=args.mode == 'screen', performance_accepted=False, rig_promoted=False))
    for f in files:
        if f.suffix == '.py':
            frozen = out/'source'/f.relative_to(ROOT); frozen.parent.mkdir(parents=True, exist_ok=True); frozen.write_bytes(f.read_bytes())
    ok = any(r.get('selected_sites_pass') is True for r in results)
    print('BEND_DISTRIBUTION_REVIEW_ONLY' if args.mode == 'review' else
          'BEND_DISTRIBUTION_DECLARED_SITES_PASS; NOT_PROMOTED' if ok else 'BEND_DISTRIBUTION_DECLARED_SITES_FAIL; NOT_PROMOTED', flush=True)
    return args.mode == 'review' or ok


if __name__ == '__main__':
    raise SystemExit(0 if main() else 2)
