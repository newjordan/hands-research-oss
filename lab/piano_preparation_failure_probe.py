"""Measure a triangle-only accidental black-key strike missed by vertex costs.

Frozen input audit, not an acceptance override or proof of human anatomy.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from blockout.skin import Skin
from blockout.skin_action import _lowest_exposed
from blockout.rig.skin_envelope import ExposedTopEnvelope
from lab.piano_phase_skin_refit import surface_geometry
from lab.short_hand_continuous_skin_repair import scene_from_animation


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--frame', type=int, default=18)
    a = p.parse_args()
    raw = a.candidate.read_bytes()
    animation = json.loads(raw)
    skin = Skin('R', scale=animation['hand_scale'])
    surface, distal = surface_geometry(skin)
    frame = animation['frames'][a.frame]
    ids, triangles = distal[4]
    pad = (surface[0] @ skin.from_frame(frame['hands']['R']))[ids]
    # Future keys explicitly at REST. A4 is the literal held source duty.
    scene = scene_from_animation(animation, dict(frame, keys={'69':.85}))
    rows = []
    for pitch in (75,76):
        envelope = ExposedTopEnvelope(scene,pitch,.00005,(.010,.070))
        distance,_ = envelope.distances(pad)
        vertex_gap,vertex = _lowest_exposed(pad,scene,pitch,.000002)
        triangle_gap,triangle_vertex = _lowest_exposed(pad,scene,pitch,.000002,triangles=triangles)
        rows.append(dict(pitch=pitch,minimum_vertex_top_distance_mm=float(distance.min()*1000),
                         vertex_inside_exposed_footprint=vertex is not None,
                         vertex_gap_mm=None if vertex_gap is None else vertex_gap*1000,
                         clipped_triangle_gap_mm=None if triangle_gap is None else triangle_gap*1000,
                         clipped_witness_is_original_vertex=triangle_vertex is not None))
    result=dict(status='reported',candidate=str(a.candidate),
                candidate_sha256=hashlib.sha256(raw).hexdigest(),rows=rows,
                vertex_only_clearance_is_insufficient=True,accepted=False)
    with a.out.open('x') as f: json.dump(result,f,indent=2)
    print('TRIANGLE_BLIND_SPOT_REPORTED',json.dumps(rows),flush=True)


if __name__=='__main__': main()
