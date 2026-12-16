"""Independent actual Blender geometry audit of original-duty key actuation.

A trial exit, numerical accepted flag, and CPU parity are insufficient. Duties
are reconstructed from the frozen original score ledger. Triangle support, key
travel, full instrument triangles and both/mixed skin diagonals remain gates.
"""
import argparse
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scipy.spatial import cKDTree
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.skin_contacts import triangle_key_support
from blockout.mesh_self import quad_self_intersections
from blockout.skin_action import skin_key_action
from lab.skin_action_trial import original_duties
from lab.contact_feasibility_trial import save, sha
from lab.skin_audit import hand_audit, quad_triangles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    directory = args.directory.resolve()
    report = json.loads((directory/'report.json').read_text())
    minimum_depth = report.get('protocol', {}).get('minimum_depth', .8)
    maximum_release_depth = report.get('protocol', {}).get('maximum_release_depth', .1)
    source_path = ROOT/report['source']
    if sha(source_path) != report['source_sha256']:
        raise ValueError('Frozen source changed')
    source = json.loads(source_path.read_text())
    animation_path = directory/'diagnostic.anim.json'
    animation = json.loads(animation_path.read_text())
    parity_path = directory/'production.json'
    parity = json.loads(parity_path.read_text())
    if parity['passed'] is not True or parity['validation'] != 'complete':
        raise ValueError('Complete independent full-topology parity required')
    side = report['side']
    skins = {s:Skin(s,scale=.7284) for s in ('L','R')}
    surfaces = {s:catmull_clark(len(k.vertices),k.faces,2,limit=True) for s,k in skins.items()}
    operator, faces = surfaces[side]
    offsets = {'L':0, 'R':surfaces['L'][0].shape[0]}
    weights = np.asarray(operator @ skins[side].weights)
    diagonals = [quad_triangles(faces),
                 np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
    inputs = {str(p.relative_to(ROOT)):sha(p) for p in
              (source_path,animation_path,parity_path,directory/'report.json')}
    rows = []
    for record in report['records']:
        index = record['frame']
        frame = animation['frames'][index]
        if not record.get('restoration'):
            rows.append(dict(frame=index,accepted=False,reason='No assigned original obligations'))
            continue
        saved = next(r for r in parity['records'] if r['frame']==index)
        data_path = Path(saved['data_file'])
        inputs[str(data_path.relative_to(ROOT))] = sha(data_path)
        with np.load(data_path,allow_pickle=False) as data:
            cpu = np.concatenate([surfaces[s][0] @ data[s] for s in ('L','R')])
            blender = data['blender']
        mismatch, mapping = cKDTree(cpu).query(blender)
        if len(cpu) != len(blender) or len(np.unique(mapping)) != len(cpu):
            raise ValueError('Full bijective actual vertex map required')
        actual = np.empty_like(blender)
        actual[mapping] = blender
        vertices = actual[offsets[side]:offsets[side]+operator.shape[0]]
        scene = scene_from_animation(animation,frame,music_desk=True)
        instrument = hand_audit(vertices,quad_triangles(faces),scene)
        self_mesh = quad_self_intersections(vertices,faces)
        obligations = original_duties(source,source['frames'][index],side)
        duty_rows = []
        for duty in obligations:
            if not duty['assigned']:
                duty_rows.append(dict(**duty,actuated=False,supported_both=False))
                continue
            digit,pitch = duty['digit'],duty['pitch']
            ids = np.flatnonzero(weights[:,skins[side].bone_index[f'finger{digit}-3']]>.2)
            support = [triangle_key_support(vertices,t,ids,pitch,scene)['supported'] for t in diagonals]
            mapping = np.full(len(vertices),-1,dtype=int)
            mapping[ids] = np.arange(len(ids))
            triangle_set = np.concatenate([t[np.isin(t,ids).all(axis=1)] for t in diagonals])
            local_triangles = mapping[triangle_set]
            def scene_at_depth(depth):
                state = dict(frame,keys={**frame['keys'],str(pitch):depth})
                return scene_from_animation(animation,state,music_desk=True)
            action = skin_key_action(vertices[ids],scene_at_depth,pitch,triangles=local_triangles)
            command = float(frame['keys'].get(str(pitch),0.))
            # Blender coordinates round to float32; 0.001 depth corresponds to
            # at most 10 micrometres at the key front, not a widened footprint.
            matched = action.supported and abs(action.depth-command)<=.001
            duty_rows.append(dict(**duty,achieved_depth=command,
                independent_skin_depth=action.depth,independent_action_reason=action.reason,
                command_matches_skin=bool(matched),supported_both=bool(all(support)),
                actuated=bool(command>=minimum_depth and matched and all(support))))
        # Rebuild ended-note obligations directly from the untouched ledger,
        # irrespective of whether the solver opted into enforcing releases.
        absolute = source['start'] + source['frames'][index]['t'] * source.get('speed', 1.)
        ledger = source['key_action_ledger']['records']
        release_rows = []
        for event in ledger:
            note = event['source']
            if event['hand'] != side or not note['end'] + .04 <= absolute <= note['end'] + .15:
                continue
            if any(e['hand'] == side and e['source']['pitch'] == note['pitch']
                   and e['source']['start'] <= absolute < e['source']['end'] for e in ledger):
                continue
            pitches = [a for a in event['scheduled_actions'] if a['pitch'] == note['pitch']
                       and a['start'] < note['end'] and a['end'] >= note['end'] - .02]
            owners = {int(a['finger']) + 1 for a in pitches}
            digit = next(iter(owners)) if len(owners) == 1 else None
            assigned = bool(digit is not None and frame['hands'][side]['assigned_keys'][digit-1] == note['pitch'])
            release = dict(source_id=note['source_id'], pitch=int(note['pitch']), digit=digit,
                           source_end=note['end'], absolute_time=absolute, assigned=assigned, released=False)
            if assigned:
                ids = np.flatnonzero(weights[:,skins[side].bone_index[f'finger{digit}-3']]>.2)
                mapping = np.full(len(vertices),-1,dtype=int)
                mapping[ids] = np.arange(len(ids))
                triangle_set = np.concatenate([t[np.isin(t,ids).all(axis=1)] for t in diagonals])
                def release_scene(depth):
                    state = dict(frame,keys={**frame['keys'],str(note['pitch']):depth})
                    return scene_from_animation(animation,state,music_desk=True)
                action = skin_key_action(vertices[ids],release_scene,note['pitch'],triangles=mapping[triangle_set])
                command = float(frame['keys'].get(str(note['pitch']),0.))
                valid = action.reason in ('outside finite exposed top','released','rest contact','skin-derived contact')
                release.update(achieved_depth=command, independent_skin_depth=action.depth,
                    independent_action_reason=action.reason,
                    released=bool(valid and action.depth<=maximum_release_depth and command<=maximum_release_depth
                                  and abs(action.depth-command)<=.001))
            release_rows.append(release)
        held_complete = all(d['actuated'] for d in duty_rows)
        release_complete = all(d['released'] for d in release_rows)
        complete = bool(obligations or release_rows) and held_complete and release_complete
        accepted = bool(record['accepted'] and complete and instrument['instrument_clear']
                        and self_mesh['surface_intersection_clear'])
        rows.append(dict(frame=index,accepted=accepted,original_duties=duty_rows,
            original_held_complete=bool(obligations) and held_complete,
            original_releases=release_rows, original_release_complete=release_complete,
            instrument=instrument,
            self_intersections=self_mesh['unexpected_surface_intersections'],
            maximum_cpu_blender_error_mm=float(mismatch.max()*1000.)))
    sampled = bool(rows) and report['all_requested_frames_attempted'] and all(r['accepted'] for r in rows)
    result = dict(schema='piano-skin-key-action-rendered-audit/v1',status='reported',
        inputs=inputs,code_sha256=sha(Path(__file__)),records=rows,validation='complete',
        all_sampled_frames_action_clear=sampled,performance_accepted=False,rig_promoted=False,
        limits='static/native hold/release checkpoint samples only; no interhand, force, comfort, onset or continuous-time certificate')
    save(directory/'rendered_action_audit.json',result)
    print(json.dumps(result,indent=2))
    print('SAMPLED_ACTION_CLEAR' if sampled else 'SAMPLED_ACTION_FAILED')
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')
    raise SystemExit(0 if sampled else 2)


if __name__=='__main__':
    main()
