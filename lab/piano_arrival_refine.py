"""Refine only the nearly closed +/-2.5 rad/s arrival box; immutable outputs."""
import argparse
import json
from pathlib import Path

from blockout import piano
from blockout.rig.interval_arrival import ArrivalIntervals
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_handoff_trial import put, archive


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    a = ap.parse_args()
    # Refinement changes only the finite subdivision budget, not any physics,
    # target, clock, permission, or tolerance. Prior sources stay unchanged.
    summary = json.loads((a.candidate/'SUMMARY.json').read_text())
    old = json.loads((a.candidate/'slow2p5.json').read_text())
    assert old['status'] == 'unresolved' and old['unresolved_leaves'] == 4
    proto = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g = graph_from_protocol(json.loads(proto.read_text()))
    info = json.loads((a.candidate/'TARGET.json').read_text())
    ci = ArrivalIntervals(g.rig, g.rotation, g.keyboard)
    r = ci.terminal_velocity_forbidden(info['q'], info['time'], info['onset'], 1, 71,
        g.limits, old['velocity_lower'], old['velocity_upper'], piano=piano,
        environment_tolerance=g.spec.environment_tolerance,
        possible_other_pitches=(69,), max_cells=8191, max_depth=28)
    # Enclosure and physical contract must be identical to the original query.
    for key in ('initial_box', 'velocity_lower', 'velocity_upper', 'time', 'end',
                'environment_tolerance', 'possible_other_pitches'):
        assert r[key] == old[key], key
    a.out.mkdir(parents=True, exist_ok=False)
    put(a.out/'slow2p5.json', r)
    for name in ('TARGET.json', 'CONTROLS.json'):
        put(a.out/name, json.loads((a.candidate/name).read_text()))
    put(a.out/'SUMMARY.json', dict(status='reported', results=[dict(name='slow2p5',
        **{k:r[k] for k in ('status','evaluated_cells','excluded_leaves','unresolved_leaves')})],
        refinement_of=str(a.candidate), physical_note_on_certified=False,
        full_handoff_certified=False, performance_accepted=False))
    archive(a.out, [proto, Path(__file__), Path('lab/piano_arrival_replay.py'),
        a.candidate/'SOURCES.json', a.candidate/'slow2p5.json', a.candidate/'SUMMARY.json'])
    print('ARRIVAL_REFINEMENT', r['status'], r['evaluated_cells'],
          r['excluded_leaves'], r['unresolved_leaves'], flush=True)


if __name__ == '__main__':
    main()
