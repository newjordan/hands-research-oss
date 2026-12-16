"""Run the opt-in finite native hand-potential matrix on exercises or MIDI.

Writes a new output directory, never touches controller defaults, sites, audio,
or prior renders. Source note-offs remain physical holds. A successful finite
path is a sampled native-envelope result, NOT accepted rendered playing.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import time

import numpy as np

from blockout import midi
from blockout.key_actions import source_digest, source_records
from blockout.rig.hand_potential import Budget, BudgetExceeded, quintic
from blockout.rig.piano_potential import NativeMatrix, NativeSpec, note_duties


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def finite_list(array):
    """JSON has no Infinity; null always denotes a hard rejection."""
    a = np.asarray(array)
    if a.ndim == 1:
        return [float(v) if math.isfinite(v) else None for v in a]
    return [finite_list(row) for row in a]


def selected_motion(graph, result, fps):
    """Exact anchors plus frame sites on the tested quintic primitives.

    Export is native translation + joint angles relative to one fixed rotation;
    no claim that the Blender animation schema/whole body is solved. Frame sites
    receive another proxy check because they need not coincide with edge sites.
    """
    if not result.path:
        return None
    start, end = graph.layers[0].time, graph.layers[-1].time
    times = sorted(set([l.time for l in graph.layers]) |
                   {start+i/fps for i in range(int(math.floor((end-start)*fps))+1)})
    anchors = [graph.layers[i].states[j] for i, j in enumerate(result.path)]
    poses, failures = [], []
    for t in times:
        i = min(max(int(np.searchsorted([l.time for l in graph.layers], t, side='right'))-1, 0), len(anchors)-1)
        j = min(i+1, len(anchors)-1)
        a, b = anchors[i], anchors[j]
        u = (t-graph.layers[i].time)/(graph.layers[j].time-graph.layers[i].time) if i != j else 0.
        pose = np.asarray(a.q)+float(quintic(u))*(np.asarray(b.q)-a.q)
        before, after = dict(a.assignments), dict(b.assignments)
        active = [d for d in graph.duties if d.start <= t < d.end]
        assignments = tuple((d.source_id, (after if d.start > graph.layers[i].time else before)[d.source_id])
                            for d in active)
        reasons = graph.geometry_reasons(t, pose, assignments, graph.roles[a.name]+graph.roles[b.name])
        if reasons:
            failures.append(dict(time=t, reasons=reasons))
        poses.append(pose.tolist())
    return dict(schema='native-hand-matrix-path/v1', side=graph.side, times=times, poses=poses,
                reference_rotation=graph.rotation.tolist(), pose_coordinates='world wrist xyz metres, native joints radians',
                anchor_indices=list(result.path), export_site_failures=failures,
                export_sites_pass=not failures, continuous_geometry_certified=False,
                full_skin_checked=False, interhand_checked=False, arm_checked=False,
                naturalness_validated=False, performance_accepted=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--midi', type=Path)
    parser.add_argument('--exercise', choices=('held-change', 'scale', 'chord', 'jump'), default='held-change')
    parser.add_argument('--side', choices=('L', 'R'), default='R')
    parser.add_argument('--start', type=float, default=0.)
    parser.add_argument('--duration', type=float, default=1.6)
    parser.add_argument('--max-layers', type=int, default=64)
    parser.add_argument('--iterations', type=int, default=8)
    parser.add_argument('--samples', type=int, default=9)
    parser.add_argument('--fps', type=float, default=24.)
    parser.add_argument('--compact', action='store_true', help='one wrist seed/height and one unprepared seed per fingering')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--contact-preparation', type=float, default=0., metavar='SECONDS',
                        help='opt-in contact-donor horizon; zero preserves original candidates')
    parser.add_argument('--preparation-heights', type=float, nargs='+', default=[.002, .006])
    args = parser.parse_args()
    if (not all(math.isfinite(v) for v in (args.start, args.duration, args.fps)) or args.start < 0.
            or args.duration <= 0. or not 0. < args.fps <= 240. or args.duration*args.fps > 100_000):
        parser.error('Finite nonnegative start, positive duration and bounded export fps/frame count required')
    if not 1 <= args.max_layers <= 256 or not 3 <= args.samples <= 33:
        parser.error('At most 256 layers and 3..33 transition sites required')
    if not math.isfinite(args.contact_preparation) or not 0. <= args.contact_preparation <= .5:
        parser.error('Contact preparation horizon must be finite in [0, .5]')
    if (not 1 <= len(args.preparation_heights) <= 4 or
            len(set(args.preparation_heights)) != len(args.preparation_heights) or
            any(not math.isfinite(h) or not 0. < h <= .03 for h in args.preparation_heights)):
        parser.error('One to four unique positive preparation heights up to 30 mm required')
    if args.midi:
        notes = midi.read(str(args.midi))
    else:
        from blockout.midi import Note
        patterns = {
            'held-change': [(0., 1.2, 60), (.4, .8, 64), (.9, 1.2, 67)],
            'scale': [(i*.25, i*.25+.22, p) for i, p in enumerate((60, 62, 64, 65, 67))],
            'chord': [(0., .6, p) for p in (60, 64, 67)]+[(.9, 1.4, p) for p in (62, 65, 69)],
            'jump': [(0., .4, 60), (.6, 1.2, 84)],
        }
        notes = [Note(a, b, p if args.side == 'R' else p-24, 80, 1 if args.side == 'R' else 2)
                 for a, b, p in patterns[args.exercise]]
    original = source_records(notes)
    source_sha = source_digest(notes)
    if args.midi:
        # Existing ownership rule is retained explicitly; the matrix searches
        # native poses/fingerings, NOT all possible bimanual redistributions.
        from blockout import piano
        right, left = piano.split_hands(notes)
        chosen = {id(n) for n in (right if args.side == 'R' else left)}
    else:
        chosen = {id(n) for n in notes}
    end = args.start+args.duration
    selected = [(sid, n) for sid, n in enumerate(notes)
                if id(n) in chosen and n.start <= end and n.end > args.start]
    if not selected:
        parser.error('No selected-hand notes intersect the requested window')
    duties = note_duties([n for _, n in selected], [sid for sid, _ in selected])
    # Exact boundaries plus anticipation/release sites. No tolerance-based onset
    # grouping, slicing, tempo changes, delayed attacks or dropped note-offs.
    boundaries = {args.start, end} | {t for d in duties for t in (d.start, d.end) if args.start < t < end}
    times = sorted(boundaries | {max(args.start, d.start-.12) for d in duties if args.start < d.start <= end} |
                   {min(end, d.end+.08) for d in duties if args.start <= d.end < end})
    spec = NativeSpec(iterations=args.iterations, **(dict(wrist_offsets=(0.,), height_offsets=(0.,),
                              prepare_next=False) if args.compact else {}))
    budget = Budget(max_layers=args.max_layers)
    paths = [Path(__file__), Path('blockout/rig/hand_potential.py'), Path('blockout/rig/piano_potential.py'),
             Path('blockout/piano.py'), Path('blockout/rig/hand.py'), Path('blockout/rig/skeleton.py'),
             Path('blockout/rig/ik.py'), Path('blockout/rig_qa.py'), Path('blockout/key_actions.py'),
             Path('blockout/midi.py')]
    paths += [Path('blockout/human_ref.json')]
    paths += sorted(Path('blockout/hand_model').glob('*.json'))
    paths += sorted(Path('blockout/rig').glob('*.json'))
    if args.midi:
        paths.append(args.midi)
    hashes = {str(p): digest(p) for p in paths}
    args.out.mkdir(parents=True, exist_ok=False)
    protocol = dict(schema='piano-potential-matrix/v1', source_sha256=source_sha, source_records=original,
                    selected_source_ids=[sid for sid, _ in selected], side=args.side,
                    times=times, spec=asdict(spec), budget=asdict(budget), samples=args.samples,
                    input_hashes=hashes, hand_scale=os.environ.get('HAND_SCALE'),
                    ownership_policy='existing split_hands (MIDI) or explicit exercise side',
                    naturalness_prior='native tendon coupling and next-action readiness; untrained heuristic',
                    geometry='native effectors and section envelopes, not rendered complete skin',
                    physical_releases='original MIDI note-offs; pedal not inferred', performance_accepted=False)
    protocol['contact_preparation'] = dict(horizon=args.contact_preparation,
                                         hover_heights=args.preparation_heights)
    (args.out/'PROTOCOL.json').write_text(json.dumps(protocol, indent=2, allow_nan=False))
    started = time.monotonic()
    try:
        graph = NativeMatrix(duties, times, args.side, spec=spec, budget=budget)
        preparation = (graph.add_contact_preparations(horizon=args.contact_preparation,
                          hover_heights=args.preparation_heights) if args.contact_preparation else None)
        result = graph.solve(samples=args.samples)
    except BudgetExceeded as error:
        (args.out/'RESULT.json').write_text(json.dumps(dict(status='budget_exceeded', reason=str(error),
                         source_notes_unchanged=source_records(notes)==original, performance_accepted=False), indent=2))
        raise SystemExit(str(error))
    path = selected_motion(graph, result, args.fps)
    after = {p: digest(Path(p)) for p in hashes}
    if after != hashes or source_records(notes) != original or source_digest(notes) != source_sha:
        raise RuntimeError('Source/model integrity changed during matrix construction; export rejected')
    arrays = {f'unary_{i:03d}': a for i, a in enumerate(result.state_costs)}
    arrays.update({f'transition_{i:03d}': a for i, a in enumerate(result.transitions)})
    np.savez_compressed(args.out/'matrices.npz', **arrays)
    (args.out/'candidates.json').write_text(json.dumps([dict(time=l.time, states=[asdict(s) for s in l.states])
                                                      for l in graph.layers], indent=1, allow_nan=False))
    if preparation is not None:
        (args.out/'preparations.json').write_text(json.dumps(preparation, indent=2, allow_nan=False))
    summary = {k: v for k, v in vars(result).items() if k not in ('state_costs', 'transitions')}
    summary.update(elapsed_seconds=time.monotonic()-started, native_solves=graph.solve_count,
                   finite_states_by_layer=[int(np.isfinite(a).sum()) for a in result.state_costs],
                   finite_edges_by_transition=[int(np.isfinite(a).sum()) for a in result.transitions],
                   source_notes_unchanged=True, input_hashes_unchanged=True, source_sha256=source_sha,
                   full_skin_checked=False, interhand_checked=False, arm_checked=False,
                   naturalness_validated=False, learned_model_used=False,
                   state_feature_columns=['comfort proxy', 'action readiness / tendon coupling proxy'],
                   transition_feature='analytical peak speed and acceleration utilization',
                   export_sites_pass=path['export_sites_pass'] if path else None,
                   source_window=[args.start, end], selected_source_notes=len(duties))
    if path is not None:
        (args.out/'native_path.json').write_text(json.dumps(path, indent=1, allow_nan=False))
    (args.out/'RESULT.json').write_text(json.dumps(summary, indent=2, allow_nan=False))
    print(json.dumps(summary, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
