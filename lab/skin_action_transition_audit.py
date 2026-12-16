"""Audit unchanged-time connections for experimental skin-driven action samples.

The interior is the rig's declared bounded-joint/SO(3)/two-bone interpolation,
not a repaired motion path. Native poses are unchanged; no inserted controller
keys or poses are exported. Dense static checks are empirical, never CCD/force.
"""
import argparse
import json
import os
from pathlib import Path
import sys
for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_frame
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.mesh_self import quad_self_intersections
from blockout.skin_contacts import triangle_key_support
from blockout.skin_action import skin_key_action
from lab.skin_audit import hand_audit, quad_triangles
from lab.skin_action_trial import original_duties, original_releases
from lab.skin_action_motion import metrics
from lab.contact_feasibility_trial import save, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--substeps', type=int, default=4)
    args = parser.parse_args()
    if args.substeps < 2:
        raise ValueError('Need at least one real interior sample')
    directory = args.directory.resolve()
    report_path = directory/'report.json'
    report = json.loads(report_path.read_text())
    animation_path = directory/'diagnostic.anim.json'
    animation = json.loads(animation_path.read_text())
    source_path = ROOT/report['source']
    if sha(source_path) != report['source_sha256']:
        raise ValueError('Frozen source changed')
    source = json.loads(source_path.read_text())
    accepted = [r['frame'] for r in report['records'] if r['accepted']]
    if not accepted or any(b != a+1 for a,b in zip(accepted, accepted[1:])):
        raise ValueError('Nonempty consecutive accepted prefix required')
    side = report['side']
    if source['hand_scale'] != .7284 or animation['hand_scale'] != .7284:
        raise ValueError('Normal unchanged anatomy required')
    for key in ('key_action_ledger', 'start', 'speed', 'fps', 'keyboard'):
        if source.get(key) != animation.get(key):
            raise ValueError(f'Original obligation/time/instrument changed: {key}')
    rig = HandRig(side)
    skin = Skin(side,scale=.7284)
    operator,faces = catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    weights = np.asarray(operator @ skin.weights)
    diagonals = [np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
                 np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
    distal = {f:np.flatnonzero(weights[:,skin.bone_index[f'finger{f}-3']]>.2) for f in range(1,6)}
    triangles = {}
    for f,ids in distal.items():
        mapping = np.full(len(weights),-1,dtype=int)
        mapping[ids] = np.arange(len(ids))
        triangles[f] = mapping[np.concatenate([t[np.isin(t,ids).all(axis=1)] for t in diagonals])]
    inputs = {str(p.relative_to(ROOT)):sha(p) for p in (report_path,animation_path,source_path)}
    records = []
    first,last = accepted[0],accepted[-1]
    # Boundary diagnostic uses existing source neighbors WITHOUT accepting a splice.
    # These samples expose why this prefix cannot be dropped into a full song.
    boundary_pairs = ([first-1] if first else []) + ([last] if last+1<len(source['frames']) else [])
    interior_pairs = list(range(first,last))
    for index in boundary_pairs+interior_pairs:
        boundary = index in boundary_pairs
        if boundary and index == last:
            a,b = animation['frames'][last],source['frames'][last+1]
        elif boundary:
            a,b = source['frames'][index],animation['frames'][first]
        else:
            a,b = animation['frames'][index],animation['frames'][index+1]
        for step in range(1,args.substeps):
            fraction = step/args.substeps
            frame = interpolate_frame(a,b,fraction,{side:rig})
            vertices = np.asarray(operator @ skin.from_frame(frame['hands'][side]))
            scene = scene_from_animation(animation,frame,music_desk=True)
            instrument = hand_audit(vertices,quad_triangles(faces),scene)
            self_mesh = quad_self_intersections(vertices,faces)
            duties,releases = original_duties(source,frame,side),original_releases(source,frame,side)
            action_rows = []
            for role,events in (('held',duties),('release',releases)):
                for event in events:
                    f,pitch = event['digit'],event['pitch']
                    row = dict(role=role,source_id=event['source_id'],digit=f,pitch=pitch,
                               assigned=event['assigned'],fulfilled=False)
                    if event['assigned']:
                        def action_scene(depth):
                            state = dict(frame,keys={**frame['keys'],str(pitch):depth})
                            return scene_from_animation(animation,state,music_desk=True)
                        action = skin_key_action(vertices[distal[f]],action_scene,pitch,triangles=triangles[f])
                        command = float(frame['keys'].get(str(pitch),0.))
                        supported = [triangle_key_support(vertices,tr,distal[f],pitch,scene)['supported'] for tr in diagonals]
                        stable = abs(command-action.depth)<=.001
                        if role=='held':
                            valid = action.supported and action.depth>=report['protocol']['minimum_depth'] and all(supported)
                        else:
                            valid = (action.reason in ('outside finite exposed top','released','rest contact','skin-derived contact')
                                     and action.depth<=report['protocol']['maximum_release_depth']
                                     and command<=report['protocol']['maximum_release_depth'])
                        row.update(command_depth=command,skin_depth=action.depth,skin_reason=action.reason,
                            diagonal_support=supported,skin_command_agree=stable,fulfilled=bool(valid and stable))
                    action_rows.append(row)
            clear = bool(instrument['instrument_clear'] and self_mesh['surface_intersection_clear']
                         and all(r['fulfilled'] for r in action_rows))
            row = dict(pair=[index,index+1],fraction=fraction,t=frame['t'],boundary_diagnostic=boundary,
                       instrument=instrument,self_intersections=self_mesh['unexpected_surface_intersections'],
                       obligations=action_rows,sampled_action_clear=clear)
            records.append(row)
            print(json.dumps(dict(pair=row['pair'],fraction=fraction,boundary=boundary,clear=clear,
                instrument_mm=instrument['maximum_penetration_mm'],self_intersections=row['self_intersections'],
                obligations=action_rows)),flush=True)
    def summary(rows):
        return dict(samples=len(rows),clear=sum(r['sampled_action_clear']for r in rows),
            maximum_instrument_penetration_mm=max((r['instrument']['maximum_penetration_mm']for r in rows),default=0.),
            maximum_self_intersections=max((r['self_intersections']for r in rows),default=0))
    # Include three unedited native source neighbors on either side for rate
    # inspection. No source/candidate frame combination is exported as control.
    rates_window = list(range(max(0,first-3),min(len(source['frames']),last+4)))
    baseline = metrics([source['frames'][i]['hands'][side] for i in rates_window],source['fps'])
    diagnostic_hands = [animation['frames'][i]['hands'][side] if i in accepted
                        else source['frames'][i]['hands'][side] for i in rates_window]
    boundary_rates = metrics(diagnostic_hands,source['fps'])
    result = dict(schema='piano-skin-action-transition-audit/v1',status='reported',side=side,
        inputs=inputs,code_sha256=sha(Path(__file__)),substeps=args.substeps,accepted_native_frames=accepted,
        internal=summary([r for r in records if not r['boundary_diagnostic']]),
        boundary=summary([r for r in records if r['boundary_diagnostic']]),
        rates_window=rates_window,baseline_boundary_rates=baseline,diagnostic_boundary_rates=boundary_rates,
        records=records,continuous_time_certified=False,force_or_comfort_validated=False,
        interhand_audited=False,rig_promoted=False,performance_accepted=False)
    save(directory/'transition_audit.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='records'},indent=2))
    clear = bool(records) and all(r['sampled_action_clear'] for r in records)
    print('SAMPLED_CONNECTION_CLEAR' if clear else 'SAMPLED_CONNECTION_FAILED')
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')
    raise SystemExit(0 if clear else 2)


if __name__=='__main__':
    main()
