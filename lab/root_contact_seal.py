"""Independent replay of root/contact evidence, not performance acceptance.

Recompute chronological rates, original duties, exact production skin support and
preservation receipts. Ideal planned key commands are conditional geometry input.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ['HAND_SCALE'] = '.7284'
os.environ['PIANO_OVR'] = json.dumps(dict(PRESS_AXES=[20.,1.,20.],
    PRESS_AXES_BLACK=[20.,20.,20.], REPAIR_ITERS=2, PRESS_OVERSHOOT=.003,
    REACH_SPLIT=True, FINGER_CONTINUITY=True, FREE_CONTROL=False,
    WRIST_CARRY=False, NO_HAND_CROSS=False, COMPACT_HANDS=False,
    SOLVED_FREE_CARRY=False, SOLVED_CARRY_FIXED_WRIST=False, CONTACT_FIRST_CARRY=False))
import numpy as np
from scipy.spatial import cKDTree
from blockout import piano
from blockout.control_exercises import exercise, compile_exercise
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import pose_vector
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.skin_contacts import triangle_key_support


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x') as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write('\n')


def surfaces():
    out = {}
    for side in ('L', 'R'):
        skin = Skin(side, scale=.7284)
        op, faces = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
        out[side] = skin, op, faces, np.asarray(op @ skin.weights)
    return out


def support(skin, weights, faces, vertices, pitch, digit, scene):
    ids = np.flatnonzero(weights[:, skin.bone_index[f'finger{digit}-3']] > .2)
    diagonals = [np.concatenate([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]]),
                 np.concatenate([faces[:, [0, 1, 3]], faces[:, [1, 2, 3]]])]
    return all(triangle_key_support(vertices, tr, ids, pitch, scene)['supported'] for tr in diagonals)


def production(source, parity, geometry):
    a = json.loads(source.read_text()); p = json.loads(parity.read_text())
    assert p['passed'] is True and p['validation'] == 'complete'
    assert Path(p['source']).resolve() == source.resolve()
    assert p['hand_scale'] == .7284 and p['subdivision_levels'] == 2 and p['limit_surface']
    ordered = {}; maximum = 0.
    for row in p['records']:
        with np.load(row['data_file'], allow_pickle=False) as d:
            expected = np.concatenate([geometry[s][1] @ d[s] for s in ('L', 'R')])
            actual = d['blender']
            for s in ('L', 'R'):
                np.testing.assert_allclose(d[s], geometry[s][0].from_frame(a['frames'][row['frame']]['hands'][s]), atol=1e-12)
        dist, mapping = cKDTree(expected).query(actual)
        assert np.array_equal(np.sort(mapping), np.arange(len(expected)))
        assert dist.max()*1000. < .01 and row['surface_faces_match']
        maximum = max(maximum, float(dist.max()*1000.))
        points = actual[np.argsort(mapping)]; split = geometry['L'][1].shape[0]
        ordered[row['frame']] = {'L': points[:split], 'R': points[split:]}
    return ordered, maximum


def check_connected(base, geometry):
    manifest = json.loads((base/'manifest.json').read_text())
    report = json.loads((base/'report.json').read_text())
    source = ROOT/manifest['source']['animation']; duties_path = ROOT/manifest['source']['duties']
    assert sha(source) == manifest['source']['animation_sha256']
    assert sha(duties_path) == manifest['source']['duties_sha256']
    assert all(sha(ROOT/p) == h for p, h in manifest['code_sha256'].items())
    old = json.loads(source.read_text()); a = json.loads((base/'candidate.anim.json').read_text())
    duties = json.loads(duties_path.read_text())['events']
    assert a['hand_scale'] == old['hand_scale'] == .7284
    assert len(a['frames']) == len(old['frames']) == len(report['records'])
    for key in ('scheduled_note_events', 'key_action_ledger', 'physical_key_plan', 'fingering', 'control_probe', 'hand_model', 'keyboard'):
        assert a[key] == old[key], key
    for e, entry in zip(duties, a['key_action_ledger']['records']):
        assert (entry['source']['start'], entry['source']['end'], entry['source']['pitch']) == (e['start'], e['end'], e['pitch'])
        for stage in ('ownership', 'slicing', 'key_action_plan', 'finger_reuse', 'reach_release'):
            assert entry['stages'][stage] and all(z['start'] == e['start'] and z['end'] == e['end'] for z in entry['stages'][stage])
    skin, op, faces, weights = geometry['R']; rig = HandRig('R')
    poses = [pose_vector(rig, f['hands']['R']) for f in a['frames']]
    xyz = np.array([x[:3] for x in poses]); q = np.array([x[6:] for x in poses]); fps = a['fps']
    speed = float(np.max(np.linalg.norm(np.diff(xyz, axis=0), axis=1))*fps)
    acceleration = float(np.max(np.linalg.norm(np.diff(xyz, n=2, axis=0), axis=1))*fps**2)
    joint_speed = float(np.max(abs(np.diff(q, axis=0)))*fps)
    assert joint_speed <= 12.+1e-9
    assert np.max(np.maximum(rig.lo-q, q-rig.hi)) <= 1e-9
    if manifest['mode'] == 'transport':
        assert speed <= .5+1e-9 and acceleration <= 10.+1e-9
    for f, original in zip(a['frames'], old['frames']):
        assert f['t'] == original['t'] and f['hands']['L'] == original['hands']['L']
        h = f['hands']['R']; before = original['hands']['R']
        assert h['activation'] == before['activation'] and h['assigned_keys'] == before['assigned_keys']
        np.testing.assert_allclose(h['root']['rot'], before['root']['rot'], atol=1e-13)
        np.testing.assert_allclose(h['wrist'], h['root']['pos'], atol=1e-13)
        assert isinstance(h['fingers'], list) and np.shape(h['fingers']) == (5, 4, 3)
    # Explicitly compare planned command substitution; it is NOT skin actuation.
    probe = exercise('hold_low_move', 'R'); score, _ = compile_exercise(probe)
    plan = piano.prepare_plan(compiled_score=score, fps=fps, start=0., dur=probe['duration'], schedule=(), seed=0)
    assert len(plan.times)-plan.first_visible == len(a['frames'])
    changed = []
    replay = {'held': [0, 0], 'moving': [0, 0]}
    for i, f in enumerate(a['frames']):
        _, depth = piano._frame_targets(plan.hands, plan.first_visible+i)
        ideal = {str(k):float(v) for k,v in depth.items() if v > 0.}
        assert f['keys'] == ideal, (i,f['keys'],ideal)
        if f['keys'] != old['frames'][i]['keys']: changed.append(i)
        vertices = op @ skin.from_frame(f['hands']['R']); scene = scene_from_animation(a, f, music_desk=True)
        expected_duties = [e for e in duties if e['start']+.04 <= f['t'] < e['end']-.02]
        row = report['records'][i]
        assert len(row['duties']) == len(expected_duties)
        for e, measured in zip(expected_duties, row['duties']):
            got = support(skin, weights, faces, vertices, e['pitch'], e['suggested_finger'], scene)
            assert measured['source_id'] == e['source_id'] and measured['triangle_supported_both'] == got
            assert measured['assigned'] and measured['key_command'] == f['keys'].get(str(e['pitch']), 0.)
            replay[e['role']][1] += 1
            replay[e['role']][0] += int(got and measured['key_command'] >= .8)
    group = next(iter(report['groups'].values()))
    for role in replay:
        assert group[f'{role}_supported'] == replay[role][0] and group[f'{role}_total'] == replay[role][1]
    actual, error = production(base/'candidate.anim.json', base/'candidate.production.json', geometry)
    checked = []
    for i, vertices in actual.items():
        f = a['frames'][i]; scene = scene_from_animation(a, f, music_desk=True)
        for row in report['records'][i]['duties']:
            got = support(skin, weights, faces, vertices['R'], row['pitch'], row['finger'], scene)
            assert got == row['triangle_supported_both']
            checked.append(dict(frame=i, finger=row['finger'], pitch=row['pitch'], role=row['role'], supported=got))
    return dict(mode=manifest['mode'], reported_counts=group, replay_counts=replay,
        max_joint_speed_rad_s=joint_speed, max_wrist_speed_m_s=speed,
        max_wrist_acceleration_m_s2=acceleration, source_key_states_changed_frames=changed,
        key_state_interpretation='Ideal source-plan geometry; NOT measured skin actuation',
        all_visible_frame_duties_replayed=True, original_gates_assignment_size_unchanged=True,
        production_contact_replay=checked, production_instants=len(actual),
        max_production_parity_error_mm=error, manifest_sha256=sha(base/'manifest.json'),
        report_sha256=sha(base/'report.json'), candidate_sha256=sha(base/'candidate.anim.json'),
        performance_accepted=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(); art = ROOT/'artifacts/realism/root_contact_20261013'; geo = surfaces()
    records = [check_connected(art/name, geo) for name in ('fixed_v3', 'transport_v3')]
    result = dict(schema='piano-root-contact-evidence-seal/v1', status='reported',
        records=records, evidence_replayed=True, performance_accepted=False, rig_promoted=False,
        excludes=['contact force', 'clinical comfort', 'skin actuation', 'continuous-time clearance', 'interhand clearance'])
    save(args.out, result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
