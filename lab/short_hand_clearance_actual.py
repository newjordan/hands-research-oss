"""Independent selected-hand actual-Blender audit for clearance experiments.

This is a geometry + ORIGINAL physical-duty verifier on declared sampled times.
It does not accept interpolated playback, the opposite hand, or the whole body.
"""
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
from blockout.rig.pose_io import require_current_hand_model
from lab.short_hand_feasibility_trial import SOURCE
from lab.short_hand_playing_audit import evaluate_vertices,physical_gate_view
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.native_joint_path_trial import publish,sha
from lab.native_joint_path_audit import summarize


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--parity',type=Path,required=True)
    p.add_argument('--animation',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    directory=args.directory.resolve();out=args.out.resolve()
    animation_path=args.animation.resolve();parity_path=args.parity.resolve()
    if out.exists():raise FileExistsError(out)
    original=json.loads((SOURCE/'performance.anim.json').read_text())
    notes=[midi.Note(*n) for n in json.loads((SOURCE/'notes.json').read_text())]
    source_path=directory/'duty_source.anim.json'
    view=json.loads(source_path.read_text())
    if view!=physical_gate_view(original,notes):raise ValueError('Original physical duties must independently reconstruct')
    animation=json.loads(animation_path.read_text())
    require_current_hand_model(animation);require_current_hand_model(view)
    for k in ('hand_scale','hand_model_id','keyboard','start','fps','key_action_ledger','physical_key_plan','contact_depth_policy'):
        if original[k]!=animation[k]:raise ValueError('Immutable anatomy/music/clock changed: '+k)
    if animation.get('speed',1.)!=original.get('speed',1.):raise ValueError('Source time changed')
    parity=json.loads(parity_path.read_text())
    if parity['passed'] is not True or parity['validation']!='complete':raise ValueError('Complete checked Blender parity required')
    if Path(parity['source']).resolve()!=animation_path or parity.get('source_sha256')!=sha(animation_path):
        raise ValueError('Parity source path AND immutable content required')
    if (parity['hand_scale']!=.7284 or parity['subdivision_levels']!=2 or not parity['limit_surface'] or parity['tolerance_mm']!=.01):
        raise ValueError('Unchanged anatomy/tolerance/complete limit surface required')
    if sorted(r['frame'] for r in parity['records'])!=list(range(len(animation['frames']))):
        raise ValueError('Every declared selected sample needs exactly one actual mesh')
    times=[f['t'] for f in animation['frames']]
    if not times or any(not np.isfinite(t) for t in times) or any(a>=b for a,b in zip(times,times[1:])):
        raise ValueError('Strictly chronological finite declared sites required')
    skins={s:Skin(s,scale=.7284) for s in 'LR'}
    surfaces={s:surface_geometry(skins[s])[0] for s in 'LR'}
    expected_faces=np.concatenate([surfaces['L'][1],surfaces['R'][1]+surfaces['L'][0].shape[0]])
    def sorted_faces(faces):
        f=np.sort(faces,axis=1)
        return f[np.lexsort(f.T[::-1])]
    paths=[Path(__file__),source_path,animation_path,parity_path,SOURCE/'performance.anim.json',SOURCE/'notes.json',
           ROOT/'lab/short_hand_playing_audit.py',ROOT/'lab/native_joint_path_audit.py']
    inputs={str(p.relative_to(ROOT)):sha(p) for p in paths};rows=[]
    for record in parity['records']:
        i=record['frame'];frame=animation['frames'][i];data_path=Path(record['data_file'])
        inputs[str(data_path.relative_to(ROOT))]=sha(data_path)
        with np.load(data_path,allow_pickle=False) as data:
            for s in 'LR':
                current=skins[s].from_frame(frame['hands'][s])
                if current.shape!=data[s].shape or not np.allclose(current,data[s],rtol=0.,atol=1e-12):
                    raise ValueError('Actual export not bound to current frame: '+s)
            cpu=np.concatenate([surfaces[s][0]@data[s] for s in 'LR'])
            actual=data['blender'];actual_faces=data['blender_faces']
        distance,mapping=cKDTree(cpu).query(actual)
        if len(actual)!=len(cpu) or len(np.unique(mapping))!=len(cpu) or distance.max()>.00001 or not np.isfinite(actual).all():
            raise ValueError('Finite actual bijective full surface mapping required')
        if record['scene_box_maximum_error_mm']>.01:raise ValueError('Instrument parity changed')
        if not np.array_equal(sorted_faces(mapping[actual_faces]),sorted_faces(expected_faces)):
            raise ValueError('Actual full topology must independently match')
        ordered=np.empty_like(actual);ordered[mapping]=actual
        vertices=ordered[:surfaces['L'][0].shape[0]]
        audit=evaluate_vertices(view,frame,'L',vertices,skins['L'],surfaces['L'])
        clear=audit['geometry_clear'] and audit['front_region_contacts_clear'] and all(d['fulfilled'] for d in audit['obligations'])
        rows.append(dict(frame=i,t=frame['t'],selected_sample_clear=bool(clear),**audit))
        print(json.dumps(dict(frame=i,t=frame['t'],clear=bool(clear),triangles=audit['instrument']['triangle_intersections'],
               same_hand_crossings=audit['self_intersections'],duties=[(d['role'],d['fulfilled']) for d in audit['obligations']])),flush=True)
    clear=bool(rows) and all(r['selected_sample_clear'] for r in rows)
    result=dict(schema='short-hand-clearance-actual/v1',status='reported',input_sha256=inputs,records=rows,
        summary=summarize(rows),actual_left_geometry_and_duties_clear=clear,selected_hand='L',
        other_hand_audited=False,interhand_audited=False,body_collision_audited=False,
        continuous_time_certified=False,naturalness_validated=False,performance_accepted=False,rig_promoted=False)
    publish(out,result)
    print('ACTUAL_LEFT_SAMPLED_PASS; NOT_PERFORMANCE_ACCEPTANCE' if clear else 'ACTUAL_LEFT_SAMPLED_FAIL; NOT_PERFORMANCE_ACCEPTANCE',flush=True)
    return clear


if __name__=='__main__':raise SystemExit(0 if main() else 2)
