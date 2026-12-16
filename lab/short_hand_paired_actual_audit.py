"""Actual Blender paired original-duty/front-band/interhand audit; research only."""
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
from blockout.skin import Skin
from blockout import midi
from blockout.rig.pose_io import require_current_hand_model
from lab.short_hand_playing_audit import evaluate_vertices,physical_gate_view
from lab.short_hand_feasibility_trial import SOURCE
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_paired_window import interhand
from lab.native_joint_path_trial import publish,sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--animation',type=Path,required=True)
    p.add_argument('--parity',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();directory=args.directory.resolve();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    animation_path=args.animation.resolve();parity_path=args.parity.resolve()
    source_path=directory/'duty_source.anim.json'
    source=json.loads(source_path.read_text());animation=json.loads(animation_path.read_text())
    original=json.loads((SOURCE/'performance.anim.json').read_text())
    notes=[midi.Note(*r) for r in json.loads((SOURCE/'notes.json').read_text())]
    if source!=physical_gate_view(original,notes):
        raise ValueError('Physical duties must independently reconstruct from frozen original notes/plan')
    require_current_hand_model(source);require_current_hand_model(animation)
    for key in ('hand_scale','hand_model_id','keyboard','start','fps','key_action_ledger','physical_key_plan','contact_depth_policy'):
        if original[key]!=animation[key]:raise ValueError('Immutable original source: '+key)
    if original.get('speed',1.)!=animation.get('speed',1.):
        raise ValueError('Immutable original physical clock speed')
    parity=json.loads(parity_path.read_text())
    if parity['passed'] is not True or parity['validation']!='complete':
        raise ValueError('Independent complete parity required')
    if Path(parity['source']).resolve()!=animation_path:
        raise ValueError('Parity source path must match audited animation')
    if 'source_sha256' in parity and parity['source_sha256']!=sha(animation_path):
        raise ValueError('Parity source content must match actual exported animation')
    indices=[r['frame'] for r in parity['records']]
    if sorted(indices)!=list(range(len(animation['frames']))):
        raise ValueError('Every declared sampled site requires exactly one parity mesh')
    if (parity['hand_scale']!=.7284 or parity['subdivision_levels']!=2
            or not parity['limit_surface'] or parity['tolerance_mm']!=.01):
        raise ValueError('Unchanged level2 limit surface, anatomy and tolerance required')
    skins={s:Skin(s,scale=.7284) for s in 'LR'}
    surfaces={s:surface_geometry(skins[s])[0] for s in 'LR'}
    inputs={str(f.relative_to(ROOT)):sha(f) for f in (Path(__file__),source_path,animation_path,parity_path,SOURCE/'performance.anim.json',SOURCE/'notes.json',ROOT/'lab/short_hand_playing_audit.py',ROOT/'lab/native_joint_path_audit.py',ROOT/'lab/short_hand_paired_window.py')}
    rows=[]
    for record in parity['records']:
        i=record['frame'];frame=animation['frames'][i];data_path=Path(record['data_file'])
        inputs[str(data_path.relative_to(ROOT))]=sha(data_path)
        with np.load(data_path,allow_pickle=False) as data:
            # Bind exported meshes to THESE exact animation poses, not just the
            # mutable parity source pathname or an old saved CPU pose array.
            for s in 'LR':
                current=skins[s].from_frame(frame['hands'][s])
                if data[s].shape!=current.shape or not np.allclose(data[s],current,rtol=0.,atol=1e-12):
                    raise ValueError('Parity mesh does not match current animation pose: '+s)
            cpu=np.concatenate([surfaces[s][0]@data[s] for s in 'LR']);actual=data['blender']
            actual_faces=data['blender_faces']
        distance,mapping=cKDTree(cpu).query(actual)
        if len(actual)!=len(cpu) or len(np.unique(mapping))!=len(cpu) or distance.max()>.00001:
            raise ValueError('Full bijective actual surface mapping required')
        if not np.isfinite(actual).all() or record['scene_box_maximum_error_mm']>.01:
            raise ValueError('Finite actual mesh and unchanged instrument parity required')
        expected_faces=np.concatenate([surfaces['L'][1],surfaces['R'][1]+surfaces['L'][0].shape[0]])
        def ordered(polygons):
            polygons=np.sort(polygons,axis=1)
            return polygons[np.lexsort(polygons.T[::-1])]
        if not np.array_equal(ordered(mapping[actual_faces]),ordered(expected_faces)):
            raise ValueError('Actual complete surface topology must independently match')
        ordered=np.empty_like(actual);ordered[mapping]=actual;cut=surfaces['L'][0].shape[0]
        vertices={'L':ordered[:cut],'R':ordered[cut:]}
        audits={s:evaluate_vertices(source,frame,s,vertices[s],skins[s],surfaces[s]) for s in 'LR'}
        cross=interhand(vertices,surfaces)
        clear=all(a['sampled_action_clear'] for a in audits.values()) and cross['clear']
        rows.append(dict(frame=i,t=frame['t'],hands=audits,interhand=cross,sampled_clear=clear))
        print(json.dumps(dict(frame=i,t=frame['t'],clear=clear,hand_clear={s:a['sampled_action_clear'] for s,a in audits.items()},interhand_clear=cross['clear'])),flush=True)
    clear=bool(rows) and all(r['sampled_clear'] for r in rows)
    report=dict(schema='short-hand-paired-actual/v1',status='reported',input_sha256=inputs,samples=len(rows),clear=sum(r['sampled_clear'] for r in rows),actual_sampled_window_clear=clear,records=rows,body_collision_audited=False,pre_crop_validated=False,exterior_exit_validated=False,continuous_time_certified=False,naturalness_validated=False,performance_accepted=False,rig_promoted=False)
    publish(out,report)
    print('ACTUAL_PAIRED_SAMPLED_CLEAR; PERFORMANCE_NOT_ACCEPTED' if clear else 'ACTUAL_PAIRED_SAMPLED_FAIL; PERFORMANCE_NOT_ACCEPTED',flush=True)
    return clear

if __name__=='__main__':raise SystemExit(0 if main() else 2)
