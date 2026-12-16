"""Replay the frozen rolling-contact diagnostic without optimization.

Calls the pre-existing connected-duties/rate/Blender evidence checker. Evidence
consistency is separate from performance acceptance, which must remain false.
"""
import argparse
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.root_contact_seal import sha, save, surfaces, support, production, check_connected
from lab.root_contact_trial import encode
from lab.skin_audit import hand_audit
from blockout.mesh_self import quad_self_intersections
from blockout import piano
from blockout.control_exercises import exercise, compile_exercise
from blockout.piano_geometry import scene_from_animation
from blockout.rig.hand import HandRig
import numpy as np

BASE = ROOT / 'artifacts/realism/rolling_contact_20261013'


def static_replays():
    base = BASE / 'static_v1'
    manifest = json.loads((base/'manifest.json').read_text())
    assert manifest['envelope'] and manifest['mode'] == 'static'
    assert all(sha(ROOT/p) == h for p,h in manifest['code_sha256'].items())
    path = ROOT/manifest['source']['animation']
    assert sha(path) == manifest['source']['animation_sha256']
    original = json.loads(path.read_text())
    report = json.loads((base/'report.json').read_text())
    rig = HandRig('R')
    probe = exercise('hold_low_move', 'R')
    score, _ = compile_exercise(probe)
    plan = piano.prepare_plan(compiled_score=score, fps=original['fps'], start=0.,
                              dur=probe['duration'], schedule=(), seed=0)
    outputs = {}
    for mode in ('fixed', 'translation'):
        a = copy.deepcopy(original)
        for row in report['records']:
            if row['root_mode'] != mode:
                continue
            assert row['objective'] == 'skin_envelope'
            i = row['frame']; f = a['frames'][i]; h = f['hands']['R']
            ref = np.asarray(h['root']['rot'])
            x = np.r_[row['root_position'], np.zeros(3), row['angles']]
            f['hands']['R'] = encode(rig, x, ref, h, f['body']['shoulders']['R'], h['elbow'])
            f['body']['elbows']['R'] = f['hands']['R']['elbow']
            _, depths = piano._frame_targets(plan.hands, plan.first_visible+i)
            f['keys'] = {str(k):float(v) for k,v in depths.items() if v>0.}
        a['rolling_contact_static_replay'] = dict(mode=mode, static_counterfactual=True,
            connected_trajectory=False, manifest_sha256=sha(base/'manifest.json'),
            performance_accepted=False)
        outputs[mode] = a
    return outputs


def check_static(geo):
    base = BASE/'static_v1'
    m = json.loads((base/'manifest.json').read_text())
    report = json.loads((base/'report.json').read_text())
    path = ROOT/m['source']['duties']
    assert sha(path) == m['source']['duties_sha256']
    duties = json.loads(path.read_text())['events']
    outputs = static_replays()
    skin, op, faces, weights = geo['R']
    records = []
    for mode, expected in outputs.items():
        path = base/f'{mode}.replay.anim.json'
        a = json.loads(path.read_text()); assert a == expected
        actual, error = production(path, base/f'{mode}.production.json', geo)
        count = {'held':[0,0], 'moving':[0,0]}; crossings = []
        max_penetration = 0.; production_contacts = 0
        for row in report['records']:
            if row['root_mode'] != mode:
                continue
            i = row['frame']; f = a['frames'][i]
            scene = scene_from_animation(a,f,music_desk=True)
            cpu = op @ skin.from_frame(f['hands']['R'])
            vertices = actual[i]['R']
            expected_duties = [e for e in duties if e['start']+.04 <= f['t'] < e['end']-.02]
            assert len(row['duties']) == len(expected_duties)
            for e, d in zip(expected_duties,row['duties']):
                got = support(skin,weights,faces,vertices,e['pitch'],e['suggested_finger'],scene)
                assert got == support(skin,weights,faces,cpu,e['pitch'],e['suggested_finger'],scene)
                assert e['source_id'] == d['source_id'] and got == d['triangle_supported_both']
                assert d['assigned'] and d['key_command'] == f['keys'].get(str(e['pitch']),0.)
                role=e['role']; count[role][0] += int(got and d['key_command']>=.8)
                count[role][1] += 1; production_contacts += 1
            tris = np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]])
            audit = hand_audit(vertices,tris,scene)
            max_penetration = max(max_penetration,audit['maximum_penetration_mm'])
            crossing = quad_self_intersections(vertices,faces)
            crossings.append(crossing['unexpected_surface_intersections'])
        group=report['groups'][f'skin_envelope:{mode}']
        for role in count:
            assert count[role] == [group[role+'_supported'],group[role+'_total']]
        records.append(dict(mode=mode,replay_counts=count,reported_counts=group,
            production_contacts_replayed=production_contacts,max_production_parity_error_mm=error,
            max_instrument_penetration_mm=max_penetration,self_intersection_pair_counts=crossings,
            static_counterfactual=True,connected_trajectory=False,performance_accepted=False))
    return records


def check_extra_production(geometry):
    base = BASE/'transport_v1'
    actual, error = production(base/'candidate.anim.json', base/'failing_instants.production.json', geometry)
    a = json.loads((base/'candidate.anim.json').read_text())
    records = json.loads((base/'report.json').read_text())['records']
    skin, op, faces, weights = geometry['R']
    rows = []
    for i, vertices in actual.items():
        scene = scene_from_animation(a, a['frames'][i], music_desk=True)
        for d in records[i]['duties']:
            got = support(skin, weights, faces, vertices['R'], d['pitch'], d['finger'], scene)
            assert got == d['triangle_supported_both']
            rows.append(dict(frame=i,finger=d['finger'],pitch=d['pitch'],supported=got))
    return dict(records=rows,max_production_parity_error_mm=error)


def check_repertoire(geometry):
    base = BASE/'mozart_stress'
    manifest = json.loads((base/'manifest.json').read_text())
    r = json.loads((base/'report.json').read_text())
    assert all(sha(ROOT/p) == h for p,h in manifest['code_sha256'].items())
    source, challenge = ROOT/manifest['source'], ROOT/manifest['challenge']
    assert sha(source) == manifest['source_sha256']
    assert sha(ROOT/manifest['notes']) == manifest['notes_sha256']
    assert sha(challenge) == manifest['challenge_sha256']
    draw = json.loads(challenge.read_text())
    assert draw['candidate_index'] == 12 and draw['start'] == 203.5
    old = json.loads(source.read_text())
    actuals, errors, animations = {}, {}, {'source': old}
    actuals['source'], errors['source'] = production(source, source.parent/'source.production.json', geometry)
    for mode in ('fixed', 'translation'):
        a = json.loads((base/f'{mode}.anim.json').read_text())
        for key in ('scheduled_note_events','key_action_ledger','physical_key_plan','fingering','hand_model','keyboard'):
            assert a[key] == old[key]
        for f,before in zip(a['frames'],old['frames']):
            assert f['t'] == before['t'] and f['keys'] == before['keys']
            for side in ('L','R'):
                assert f['hands'][side]['assigned_keys'] == before['hands'][side]['assigned_keys']
                assert f['hands'][side]['activation'] == before['hands'][side]['activation']
        assert a['hand_scale'] == .7284
        animations[mode] = a
        actuals[mode],errors[mode] = production(base/f'{mode}.anim.json',base/f'{mode}.production.json',geometry)
    summary = {}
    for mode, a in animations.items():
        assigned = supported = held = held_supported = missing = clear = 0
        worst = 0.
        for row in r['records']:
            measured = row['source'] if mode == 'source' else row['treatments'][mode]
            side, i = row['hand'], row['frame']
            scene = scene_from_animation(a,a['frames'][i],music_desk=True)
            skin, op, faces, weights = geometry[side]
            for c in measured['contacts']:
                got = support(skin,weights,faces,actuals[mode][i][side],c['pitch'],c['finger'],scene)
                assert got == c['supported_both_diagonals']
                assigned += 1; supported += int(got); held += bool(c['original_held_notes'])
                held_supported += int(bool(c['original_held_notes']) and got and c['source_key_depth'] >= .9)
            missing += len(measured['unassigned_original_held_notes'])
            clear += measured['static_skin_clear']
            worst = max(worst,measured['geometry']['instrument']['maximum_penetration_mm'])
        summary[mode] = dict(assigned=assigned,supported=supported,held_assigned=held,
            held_supported=held_supported,unassigned_original_held_observations=missing,
            static_clear_hand_poses=clear,hand_poses=len(r['records']),
            worst_instrument_penetration_mm=worst,production_contacts_replayed=assigned,
            max_production_parity_error_mm=errors[mode])
    return dict(summary=summary,static_counterfactual=True,connected_trajectory=False,
                performance_accepted=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-static',action='store_true')
    parser.add_argument('--out',type=Path)
    parser.add_argument('--complete',action='store_true')
    args=parser.parse_args()
    if args.prepare_static:
        for mode,a in static_replays().items():
            save(BASE/'static_v1'/f'{mode}.replay.anim.json',a)
        print('Prepared original saved-row static replays; no optimization')
        return
    if args.out is None:
        raise ValueError('--out required')
    geo=surfaces()
    connected=check_connected(BASE/'transport_v1',geo)
    result=dict(schema='piano-rolling-contact-evidence-seal/v1',status='reported',
        connected=connected,static=check_static(geo),evidence_replayed=True,
        performance_accepted=False,rig_promoted=False,
        excludes=['force','clinical comfort','skin actuation','continuous-time clearance','interhand clearance'])
    if args.complete:
        result.update(paired_frozen20=check_connected(BASE/'paired_frozen20',geo),
                      failing_production=check_extra_production(geo),repertoire=check_repertoire(geo))
    save(args.out,result)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
