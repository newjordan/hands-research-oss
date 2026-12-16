"""Read-only falsification of naive source joins around the lab A4 corridor.

No solve/retiming, no ledger mutation. Interpolates complete native poses but
uses the original clock for literal source duties, explicitly sampling the exact
C5->A4 and A4->E5 switches and +/-1us. Reported failures reject only this join.
"""
import argparse
import copy
import json
import multiprocessing
from pathlib import Path

import numpy as np

from blockout.mesh_self import quad_self_intersections
from blockout.rig.motion import interpolate_complete_frame
from blockout.rig.playing_posture import audit_playing_posture
from blockout.piano_geometry import scene_from_animation
from blockout.skin_contacts import triangle_key_support
from lab.piano_axial_level_curve import sha
from lab.piano_axial_skin import AxialSkin
from lab.piano_phase_boundary_audit import boundary_certificate
from lab.piano_phase_skin_refit import duties, evaluate
from lab.piano_preparation_curve import PHASE
from lab.piano_random_probe import piano
from lab.short_hand_continuous_skin_repair import surface_geometry

_STATE = None


def measure(job):
    source, segments, rigs, skin, surface, distal = _STATE
    name, time = job
    first, second = segments[name]
    lo, hi = [source['start']+f['t'] for f in (first, second)]
    u = (time-lo)/(hi-lo)
    frame = interpolate_complete_frame(first, second, float(PHASE(u)), rigs)
    # The interpolation parameter is eased, NOT the source note clock.
    frame['t'] = float(time-source['start'])
    contacts = evaluate(source, frame, 'R', frame['hands']['R'], skin, surface, distal)
    requested_keys = copy.deepcopy(frame['keys'])
    frame['keys'] = contacts['actions']
    scene = scene_from_animation(source, frame)
    vertices = surface[0]@skin.from_frame(frame['hands']['R'])
    support = []
    for finger, pitch in duties(source, time, 'R'):
        ids, tris = distal[finger+1]
        witness = triangle_key_support(vertices[ids], tris, np.arange(len(ids)), pitch, scene)
        action = next((r for r in contacts['per_digit'] if r['digit'] == finger+1 and r['pitch'] == pitch), None)
        support.append(dict(digit=finger+1, pitch=pitch, witness=witness,
                            depth=action['depth'] if action else 0.,
                            held_ok=bool(witness['supported'] and action and action['supported'] and action['depth'] >= .8)))
    ss = quad_self_intersections(vertices, surface[1])
    posture = audit_playing_posture(dict(source, frames=[frame]))
    active = {str(p) for _, p in duties(source, time, 'R')}
    wrong = {k:v for k,v in contacts['actions'].items() if k not in active and v >= .5}
    gates = dict(literal_held_support=bool(support) and all(r['held_ok'] for r in support),
                 self_clear=ss['surface_intersection_clear'], no_degenerate=ss['degenerate_triangles'] == 0,
                 achieved_scene_key_clear=contacts['achieved_scene']['triangle_box_pairs'] == 0,
                 no_wrong_half=not wrong, right_posture=not any(r['side']=='R' for r in posture['failures']))
    row = dict(segment=name, score_time=time, u=float(u), support=support, gates=gates,
               contacts=contacts, self=ss, posture=posture, wrong_half=wrong,
               interpolation_commands=requested_keys)
    print('CONTEXT_JOIN', name, repr(time), gates, 'held', [(r['pitch'],r['depth']) for r in support], flush=True)
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('candidate', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--workers', type=int, default=4)
    p.add_argument('--sites', type=int, default=9)
    a=p.parse_args()
    if a.out.exists() or not 1<=a.workers<=8 or a.sites<3:
        raise ValueError('Fresh output, 1..8 workers and 3+ sites required')
    source=json.loads(a.source.read_bytes()); candidate=json.loads(a.candidate.read_bytes())
    if (source['key_action_ledger'] != candidate['key_action_ledger']
            or source['hand_model_id'] != candidate['hand_model_id']
            or source['hand_scale'] != candidate['hand_scale'] or source['start'] != candidate['start']):
        raise ValueError('Source duties/model/clock differ')
    segments = dict(incoming=(source['frames'][14],candidate['frames'][0]),
                    outgoing=(candidate['frames'][-1],source['frames'][19]))
    certificates={};jobs=[]
    for name, (first, second) in segments.items():
        lo,hi=[source['start']+f['t'] for f in (first,second)]
        if not lo<hi:raise ValueError('Forward source join required')
        cert=boundary_certificate(source['key_action_ledger']['records'],lo,hi,side='R')
        certificates[name]=cert
        times=set(map(float,np.linspace(lo,hi,a.sites)))
        for row in cert['boundaries']:
            times.update(t for t in (row['time']-1e-6,row['time'],row['time']+1e-6) if lo<=t<=hi)
        jobs.extend((name,t) for t in sorted(times))
    rigs={s:piano._rig(s) for s in source['frames'][14]['hands']}
    skin=AxialSkin('R',scale=source['hand_scale']);surface,distal=surface_geometry(skin)
    global _STATE
    _STATE=source,segments,rigs,skin,surface,distal
    with multiprocessing.get_context('fork').Pool(a.workers) as pool:
        rows=pool.map(measure,jobs)
    result=dict(status='reported',rows=rows,certificates=certificates,
                inputs={str(p.resolve()):sha(p) for p in (a.source,a.candidate,Path(__file__))},
                skin_policy=skin.lab_policy,all_sampled_gates=all(all(r['gates'].values()) for r in rows),
                scope='Rejection test of two naive native-pose joins only; achieved-key right scene, left/interhand unvalidated',
                source_duties_changed=False,source_clock_changed=False,performance_accepted=False,promoted=False)
    with a.out.open('x') as stream:json.dump(result,stream,indent=2)
    print('CONTEXT_JOIN_REPORTED',len(rows),result['all_sampled_gates'],flush=True)


if __name__=='__main__':
    main()
