"""Measure independent control duties, not whether the exercise merely sounded.

Production-surface samples are preregistered; all source holds/assignments stay
visible, including wrong-finger and miss observations. No performance acceptance.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ['HAND_SCALE']='.7284'
import numpy as np
from blockout.contact import key_depth
from blockout import piano
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.skin_contacts import triangle_key_support
from blockout.piano_geometry import scene_from_animation
from blockout.mesh_self import quad_self_intersections
from lab.skin_audit import hand_audit,quad_triangles

REF=ROOT/'lab/references/control_exercises_20261013'
ART=ROOT/'artifacts/realism/control_exercises_20261013/R_hold_low_move'
SAMPLES=(18,27,33,51,57,75,87)


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    source=ART/'planned.anim.json';a=json.loads(source.read_text())
    duties=json.loads((ART/'duties.json').read_text());events=duties['events']
    if a['hand_scale']!=.7284 or a['control_probe']['duties_sha256']!=sha(ART/'duties.json'):
        raise ValueError('Normal-sized frozen exercise duty identity required')
    if not a['control_probe']['allocation']['suggested_fingering_matches']:
        raise ValueError('Wrong digit allocation cannot be called this physical control trial')
    records=[];released=[];wrong=[]
    keyboard={k['pitch']:k for k in a['keyboard']}
    for i,fr in enumerate(a['frames']):
        t=a['start']+fr['t'];h=fr['hands']['R']
        if any(p is not None for p in fr['hands']['L']['assigned_keys']):wrong.append(dict(frame=i,reason='other hand assigned'))
        for e in events:
            if e['start']+.04<=t<e['end']-.02:
                f=e['suggested_finger']-1;p=e['pitch']
                depth=key_depth(p,h['pads'][f],keyboard,piano.KEY_TRAVEL)
                observation=dict(frame=i,time=t,source_id=e['source_id'],role=e['role'],finger=f+1,pitch=p,
                    assigned=h['assigned_keys'][f],activation=h['activation'][f],command_depth=float(fr['keys'].get(str(p),0.)),
                    pad_depth=depth,pad_proxy_depressed=depth>=.8,
                    right_finger_assigned=h['assigned_keys'][f]==p)
                records.append(observation)
                if not observation['right_finger_assigned']:wrong.append(dict(frame=i,reason='different finger duty',duty=e))
        if .85<=t<3.5 and not any(e['role']=='moving' and e['start']<=t<e['end'] for e in events):
            released.append(dict(frame=i,time=t,key62_depth=float(fr['keys'].get('62',0.)),
                                 key60_depth=float(fr['keys'].get('60',0.))))
    skin=Skin('R',scale=.7284);op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    weights=np.asarray(op@skin.weights)
    diagonal=[np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
              np.concatenate([faces[:,[0,1,3]],faces[:,[1,2,3]]])]
    surfaces=[]
    for i in SAMPLES:
        fr=a['frames'][i];h=fr['hands']['R'];scene=scene_from_animation(a,fr,music_desk=True)
        v=op@skin.from_frame(h);t=a['start']+fr['t'];contacts=[]
        for e in events:
            if e['start']+.04<=t<e['end']-.02:
                f=e['suggested_finger'];ids=np.flatnonzero(weights[:,skin.bone_index[f'finger{f}-3']]>.2)
                checks=[triangle_key_support(v,tri,ids,e['pitch'],scene) for tri in diagonal]
                contacts.append(dict(source_id=e['source_id'],role=e['role'],finger=f,pitch=e['pitch'],
                                     supported=all(c['supported'] for c in checks),checks=checks))
        instrument=hand_audit(v,quad_triangles(faces),scene);self_mesh=quad_self_intersections(v,faces)
        surfaces.append(dict(frame=i,time=t,contacts=contacts,instrument=instrument,self_mesh=self_mesh))
        print(json.dumps(dict(frame=i,contacts=[(c['role'],c['pitch'],c['supported']) for c in contacts],
             instrument_mm=instrument['maximum_penetration_mm'],self_intersections=self_mesh['unexpected_surface_intersections'])),flush=True)
    value=dict(schema='piano-first-hand-control-measurements/v1',status='reported',
        animation=str(source.relative_to(ROOT)),animation_sha256=sha(source),duties_sha256=sha(ART/'duties.json'),
        source_holds_unchanged=True,hand_scale=.7284,all_frame_duties=records,release_checks=released,
        wrong_allocation_observations=wrong,sampled_surfaces=surfaces,
        summary=dict(held_observations=sum(r['role']=='held' for r in records),
             held_pad_proxy_depressed=sum(r['role']=='held' and r['pad_proxy_depressed'] for r in records),
             moving_observations=sum(r['role']=='moving' for r in records),
             moving_pad_proxy_depressed=sum(r['role']=='moving' and r['pad_proxy_depressed'] for r in records),
             released_key62_checks=len(released),released_key62_over_10pct=sum(r['key62_depth']>.1 for r in released),
             wrong_allocation_observations=len(wrong)),
        code_sha256={p:sha(ROOT/p) for p in ('lab/control_exercise_report.py','blockout/control_exercises.py',
                                          'blockout/skin_contacts.py','blockout/mesh_self.py')},
        production_parity_required=True,performance_accepted=False)
    target=ROOT/'lab/realism_results/control_exercises_20261013.first.json'
    with target.open('x') as f:json.dump(value,f,indent=2);f.write('\n')
    print(json.dumps(value['summary']))


if __name__=='__main__':main()
