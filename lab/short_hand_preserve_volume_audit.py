"""Paired actual LBS/preserve-volume surface audit, unchanged independent gates."""
import argparse
import json
import os
from pathlib import Path
import sys
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from scipy.spatial import cKDTree
from blockout import midi
from blockout.skin import Skin
from lab.native_joint_path_audit import evaluate_vertices
from lab.native_joint_path_trial import publish,sha
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_feasibility_trial import SOURCE
from lab.short_hand_playing_audit import physical_gate_view


def ordered(faces):
    values=np.sort(faces,axis=1)
    return values[np.lexsort(values.T[::-1])]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    args=parser.parse_args(); directory=args.directory.resolve()
    export=json.loads((directory/'EXPORT.json').read_text())
    animation=json.loads(Path(export['source']).read_text())
    source=json.loads((SOURCE/'performance.anim.json').read_text())
    notes=[midi.Note(*r) for r in json.loads((SOURCE/'notes.json').read_text())]
    frame=animation['frames'][export['frame']]
    skins={s:Skin(s,scale=.7284) for s in ('L','R')}
    surfaces={s:surface_geometry(skins[s])[0] for s in skins}
    with np.load(directory/'SURFACES.npz',allow_pickle=False) as data:
        expected=np.concatenate([surfaces[s][0]@data[s] for s in skins])
        lbs=data['lbs']; candidate=data['preserve_volume']; faces=data['faces']
    error,mapping=cKDTree(expected).query(lbs)
    assert len(expected)==len(lbs)==len(candidate)
    assert np.array_equal(np.sort(mapping),np.arange(len(lbs)))
    counts={s:surfaces[s][0].shape[0] for s in skins}
    reference_faces=np.concatenate([surfaces['L'][1],surfaces['R'][1]+counts['L']])
    assert np.array_equal(ordered(reference_faces),ordered(mapping[faces]))
    assert float(error.max()*1000.)<.01
    view=physical_gate_view(source,notes); audits={}
    for label,vertices in [('lbs',lbs),('preserve_volume',candidate)]:
        sorted_vertices=np.empty_like(vertices);sorted_vertices[mapping]=vertices
        audits[label]=evaluate_vertices(view,frame,'R',sorted_vertices[counts['L']:],skins['R'],surfaces['R'])
    report=dict(schema='short-hand-preserve-volume-paired-audit/v1',status='reported',
        input_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),directory/'EXPORT.json',directory/'SURFACES.npz',Path(export['source']),SOURCE/'performance.anim.json',ROOT/'lab/native_joint_path_audit.py']},
        mapping_source='unchanged actual LBS control; identical index topology for changed surface',
        reference_mapping_bijective=True,faces_match=True,lbs_cpu_maximum_error_mm=float(error.max()*1000.),
        actual_surface_audits=audits,candidate_cpu_parity_verified=False,
        anatomy_unchanged=True,skinning_method_changed=True,performance_accepted=False,rig_promoted=False)
    publish(directory/'AUDIT.json',report)
    for label,audit in audits.items():
        print(json.dumps(dict(label=label,self_intersections=audit['self_intersections'],instrument=audit['instrument'],obligations=audit['obligations'],full_gate_pass=audit['sampled_action_clear'])),flush=True)
    print('PAIRED_ACTUAL_AUDIT_REPORTED; PERFORMANCE_NOT_ACCEPTED',flush=True)


if __name__=='__main__':
    main()
