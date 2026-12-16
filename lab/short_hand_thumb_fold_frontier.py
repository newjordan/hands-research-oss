"""Read-only thumb fold frontier: witness pre-screen then unchanged complete gates.

The seven archived pairs localize a failure; clearing them is NOT a geometry
verdict. Coarse pre-screen proposals remain unaccepted until a new full-skin
and original-duty audit. Anatomy, bind, weights and musical clock stay exact.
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
from blockout.triangle_contact import triangle_overlap, intersection_relation
from lab.short_hand_thumb_quality import load_context, base_frame, thumb_offset, silhouette, EVIDENCE, FIT
from lab.short_hand_playing_audit import evaluate_vertices
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import summarize

WITNESSES = ROOT/'artifacts/realism/short_hand_thumb_quality_mcp1_localization_v1/WITNESSES.json'


def witness_hits(vertices, pairs):
    hits = []
    for pair in pairs:
        ids = np.array(pair['corner_ids'], int)
        first, second = vertices[ids]
        if triangle_overlap(first[None], second[None], 1e-7)[0]:
            relation = intersection_relation(first, second, ids[0], ids[1], 1e-7, sat_confirmed=True)
            if relation['unexpected']:
                hits.append(dict(kind=pair['kind'], triangles=pair['triangles'], relation=relation))
    return hits


def unchanged(before, after):
    if before['keys'] != after['keys'] or before['hands']['R'] != after['hands']['R']:
        return False
    bh, ah = before['hands']['L'], after['hands']['L']
    for key in ('root', 'elbow', 'assigned_keys', 'activation'):
        if bh[key] != ah[key]:
            return False
    return all(bh['angles'][k] == ah['angles'][k] for k in bh['angles'] if not k.startswith('finger1-')) and bh['fingers'][1:] == ah['fingers'][1:] and bh['pads'][1:] == ah['pads'][1:]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--offset-deg', help='Full-gate candidate, CMC abd/flex, MCP flex, IP flex')
    p.add_argument('--all-sites', action='store_true')
    p.add_argument('--site-range', help='Explicit half-open slice of the pinned 71-site union')
    p.add_argument('--review-only', action='store_true')
    args = p.parse_args(); out = args.out.resolve()
    if args.site_range and (not args.all_sites or args.review_only):
        raise ValueError('Site slicing applies only to the complete pinned geometry union')
    if out.exists():
        raise FileExistsError(out)
    context = load_context(); fit, animation, view, rigs, path = context
    skin = Skin('L', scale=.7284)
    surface = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    witness = json.loads(WITNESSES.read_text())
    for name, digest in witness['input_sha256'].items():
        if sha(ROOT/name) != digest:
            raise ValueError('Stale witness input: '+name)
    files = [Path(__file__), WITNESSES, EVIDENCE, FIT, ROOT/'blockout/skin.py', ROOT/'blockout/mesh_self.py', ROOT/'blockout/triangle_contact.py', ROOT/'blockout/hand_model/skin_bind.npz', ROOT/'blockout/hand_model/skeleton.json', ROOT/'lab/short_hand_thumb_quality.py', ROOT/'lab/short_hand_playing_audit.py', ROOT/'lab/native_joint_path_audit.py']
    pins = {str(f.relative_to(ROOT)): sha(f) for f in files}
    out.mkdir(parents=True, exist_ok=False)
    if args.offset_deg:
        offset_deg = [float(x) for x in args.offset_deg.split(',')]
        proposals = [offset_deg]
    else:
        # Declare the entire small-grid pre-screen before looking at scores.
        proposals = [[abd, flex, mcp, 12.] for mcp in (1., 3., 6.) for abd in (-6., -3., 0., 3., 6.) for flex in (-6., -3., 0., 3., 6.)]
        proposals = [[0., 0., 0., 12.], [0., 0., 1., 12.]] + proposals
    native_width = int(rigs['L'].sl[1])
    probe_base = base_frame(context, 0, 0., skin, surface)
    # Reconstruct archived failure, not merely a repeated digest/count claim.
    archived = json.loads((ROOT/'artifacts/realism/short_hand_thumb_quality_mcp1_probe_v1/candidate/display.anim.json').read_text())['frames'][0]
    if thumb_offset(rigs['L'], probe_base, np.deg2rad([0, 0, 1, 12])) != archived:
        raise ValueError('Archived MCP failure must reconstruct exactly')
    rows = []; before = []; after = []
    start = time.monotonic()
    for proposal in proposals:
        offset = np.deg2rad(proposal)
        if offset.shape != (native_width,) or not np.isfinite(offset).all():
            raise ValueError('Explicit finite native thumb coordinates required')
        controls = path.curve.controls[:, :, 6:6+native_width] + offset
        bounded = bool(np.all(controls >= rigs['L'].lo[:native_width]-1e-10) and np.all(controls <= rigs['L'].hi[:native_width]+1e-10))
        if not bounded:
            rows.append(dict(offset_deg=proposal, anatomical_hull_clear=False)); continue
        frame = thumb_offset(rigs['L'], probe_base, offset)
        vertices = np.asarray(surface[0]@skin.from_frame(frame['hands']['L']))
        hits = witness_hits(vertices, witness['witness_records'])
        row = dict(offset_deg=proposal, anatomical_hull_clear=True, archived_pair_hits=len(hits), hits=hits, silhouette=silhouette(frame), unselected_exact=unchanged(probe_base, frame), full_geometry_audited=False)
        rows.append(row)
    if not args.offset_deg:
        # Controls must disagree as archived, or the localized pre-screen is invalid.
        if rows[0]['archived_pair_hits'] != 0 or rows[1]['archived_pair_hits'] != len(witness['witness_records']):
            raise ValueError('Known-clear / known-fold witness controls did not discriminate')
        report = dict(schema='short-hand-thumb-fold-frontier/v1', status='reported', input_sha256=pins,
            scope='Declared entry-site archived-pair pre-screen only; new crossings and instrument/notes not checked', records=rows, seconds=time.monotonic()-start,
            continuous_time_certified=False, naturalness_validated=False, performance_accepted=False, rig_promoted=False)
        publish(out/'FRONTIER.json', report)
        clear = [r for r in rows if r.get('archived_pair_hits') == 0]
        print(json.dumps(dict(bounded=sum(r['anatomical_hull_clear'] for r in rows), proposals=len(rows), witness_clear=len(clear), clear_offsets=[r['offset_deg'] for r in clear])), flush=True)
        print('THUMB_FOLD_WITNESS_CONTROLS_RECONSTRUCTED; PRESCREEN_ONLY_NOT_GEOMETRY_ACCEPTANCE')
        return True
    if not rows[0]['anatomical_hull_clear']:
        raise ValueError('Candidate leaves unchanged anatomical hull')
    offset = np.deg2rad(proposals[0])
    if args.review_only:
        sites = [(i, k/4) for i in range(8) for k in range(4)]+[(7, 1.)]
    elif args.all_sites:
        evidence = json.loads(EVIDENCE.read_text())
        if evidence['finite_sampled_left_pass'] is not True:
            raise ValueError('Pinned clear control required')
        sites = [(int(r['segment']), float(r['fraction'])) for r in evidence['records']]
        if len(sites) != 71 or len(set(sites)) != len(sites):
            raise ValueError('Exact distinct 71-site control union required')
        if args.site_range:
            bounds = [int(x) for x in args.site_range.split(':')]
            if len(bounds) != 2 or not 0 <= bounds[0] < bounds[1] <= len(sites):
                raise ValueError('Nonempty valid half-open site slice required')
            sites = sites[bounds[0]:bounds[1]]
    else:
        sites = [(0, 0.), (5, .25), (7, 1.)]
    audits = []
    for k, (i, u) in enumerate(sites):
        base = base_frame(context, i, u, skin, surface)
        frame = thumb_offset(rigs['L'], base, offset)
        if not unchanged(base, frame):
            raise ValueError('Unselected serialized data changed')
        audit = {} if args.review_only else evaluate_vertices(view, frame, 'L', np.asarray(surface[0]@skin.from_frame(frame['hands']['L'])), skin, surface)
        clear = None if args.review_only else bool(audit['geometry_clear'] and audit.get('front_region_contacts_clear', True) and all(d['fulfilled'] for d in audit['obligations']))
        row = dict(site_index=k, segment=i, fraction=u, t=frame['t'], selected_sample_clear=clear, **audit)
        audits.append(row); before.append(base); after.append(frame)
        publish(out/f'site_{k:03d}.json', row)
        print(json.dumps(dict(site=k, clear=clear, self_crossings=audit.get('self_intersections'), key_triangles=audit.get('instrument', {}).get('triangle_intersections'))), flush=True)
    for name, frames in [('before.anim.json', before), ('display.anim.json', after)]:
        result = copy.deepcopy(animation); result['frames'] = frames
        result.update(diagnostic_only=True, performance_accepted=False, diagnostic_scope='Coordinated free-thumb offset; exterior joins not accepted')
        publish(out/name, result)
    publish(out/'duty_source.anim.json', view)
    ok = None if args.review_only else all(r['selected_sample_clear'] for r in audits)
    publish(out/'RESULT.json', dict(schema='short-hand-thumb-coordinated-offset/v1', status='reported', input_sha256=pins, offset_deg=proposals[0], witness_prescreen=rows, records=audits, summary=None if args.review_only else summarize(audits), all_71_original_sites_audited=args.all_sites and not args.site_range, pinned_union_slice=args.site_range, selected_sites_pass=ok, seconds=time.monotonic()-start, exterior_joins_validated=False, actual_blender_audited=False, anatomy_modified=False, bind_and_weights_modified=False, naturalness_validated=False, continuous_time_certified=False, performance_accepted=False, rig_promoted=False))
    print('THUMB_COORDINATED_FULL_GATES_PASS; NOT_PROMOTED' if ok else 'THUMB_REVIEW_ONLY' if args.review_only else 'THUMB_COORDINATED_FULL_GATES_FAIL; NOT_PROMOTED')
    return True if args.review_only else ok


if __name__ == '__main__':
    raise SystemExit(0 if main() else 2)
