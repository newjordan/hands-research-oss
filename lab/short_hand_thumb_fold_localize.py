"""Localize the one-degree thumb MCP failure, reusing the measured control.

Earlier inline localization hit a wrong Skin attribute after recomputing both
control and candidate. This source uses Skin.names and repeats only the candidate
site needed for witness provenance; it compares with the original four-crossing
receipt and does not repeat the known-clear control audit.
"""
import json
import os
from pathlib import Path
import sys
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.mesh_self import quad_self_intersections
from lab.native_joint_path_trial import publish, sha


def main():
    source = ROOT/'artifacts/realism/short_hand_thumb_quality_mcp1_probe_v1/candidate/display.anim.json'
    measured = ROOT/'artifacts/realism/short_hand_thumb_quality_mcp1_probe_v1/candidate/RESULT.json'
    control = ROOT/'artifacts/realism/short_hand_thumb_quality_ip_probe_v1/candidate/RESULT.json'
    frame = json.loads(source.read_text())['frames'][0]
    skin = Skin('L', scale=.7284)
    operator, faces = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    weights = np.asarray(operator@skin.weights)
    vertices = np.asarray(operator@skin.from_frame(frame['hands']['L']))
    result = quad_self_intersections(vertices, faces)
    expected = json.loads(measured.read_text())['records'][0]['self_intersections']
    if expected != result['unexpected_surface_intersections']:
        raise ValueError('Witness count differs from the original independent candidate receipt')
    if json.loads(control.read_text())['records'][0]['self_intersections'] != 0:
        raise ValueError('Prior measured distal-only control is not clear')
    diagonals = [np.concatenate([faces[:, [0,1,2]], faces[:, [0,2,3]]]),
                 np.concatenate([faces[:, [1,2,3]], faces[:, [1,3,0]]])]
    records = []
    for name, audit, triangles in [('uniform0', result['triangulations'][0], diagonals[0]),
                                   ('uniform1', result['triangulations'][1], diagonals[1]),
                                   ('mixed', result['cross_diagonal'], np.concatenate(diagonals))]:
        for pair in audit['pairs']:
            points = triangles[pair]
            records.append(dict(kind=name, triangles=pair, corner_ids=points.tolist(),
                centroids_mm=vertices[points].mean(axis=1).tolist(),
                dominant_bones=[[skin.names[int(i)] for i in np.argmax(weights[triangles[t]],axis=1)] for t in pair],
                corner_weights=[{skin.names[i]: float(weights[v,i]) for i in np.flatnonzero(weights[v]>1e-6)}
                                for v in np.unique(points)]))
            records[-1]['centroids_mm'] = (vertices[points].mean(axis=1)*1000).tolist()
    out = ROOT/'artifacts/realism/short_hand_thumb_quality_mcp1_localization_v1/WITNESSES.json'
    out.parent.mkdir(exist_ok=False)
    publish(out, dict(schema='short-hand-thumb-fold-localization/v1', status='reported',
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__), source, measured, control)},
        matches_prior_count=True, control_self_intersections=0,
        candidate_self_intersections=expected, witness_records=records,
        anatomy_modified=False, naturalness_validated=False, performance_accepted=False, rig_promoted=False))
    print(json.dumps(dict(self_crossings=expected, dominant_bones=[r['dominant_bones'] for r in records])))
    print('THUMB_MCP_FOLD_LOCALIZATION_MATCHES_MEASURED_FAILURE; NOT_PROMOTED')


if __name__ == '__main__':
    main()
