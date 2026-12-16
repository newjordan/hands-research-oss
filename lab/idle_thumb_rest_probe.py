"""Read-only static idle-hand skin trial at source native42 (no playing claim).
Reconstruct original FK, then interpolate anatomical joint coordinates toward
existing calibrated rest. Frozen wrist/root/arm, scale, notes and keys remain.
No new motion is invented; independent BOTH/MIXED material checks stay unchanged.
"""
import copy
import json
import os
from pathlib import Path
import sys
os.environ['HAND_SCALE']='.7284'
os.environ['OPENBLAS_NUM_THREADS']='1'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.mesh_self import quad_self_intersections
from lab.native_joint_path_audit import evaluate_vertices
from lab.skin_action_trial import original_duties,original_releases
from lab.native_joint_path_trial import publish,sha


def main():
    source=ROOT/'artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json'
    folder=ROOT/'artifacts/realism/actuation_bracket_20261013/idle_thumb';folder.mkdir(exist_ok=True)
    animation=json.loads(source.read_text());frame=animation['frames'][42]
    for i in range(40,46):
        if original_duties(animation,animation['frames'][i],'L') or original_releases(animation,animation['frames'][i],'L'):
            raise ValueError('Left-hand source duties must not be discarded')
    rig=HandRig('L');hand=frame['hands']['L'];root=np.asarray(hand['root']['pos']);rotation=np.asarray(hand['root']['rot'])
    q=np.array([hand['angles'][bone][dof] for chain in rig.chains for bone,dof,*_ in chain.dofs])
    skin=Skin('L',scale=.7284);operator,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    weights=operator@skin.weights
    triangles=np.r_[faces[:,[0,1,2]],faces[:,[0,2,3]]]
    names=list(skin.bone_index)
    records=[];display=copy.deepcopy(animation);display['frames']=[]
    for alpha in (0.,.5,.75,1.):
        f=copy.deepcopy(frame);h=f['hands']['L'];value=q.copy()
        value[:rig.sl[1]]=(1-alpha)*q[:rig.sl[1]]+alpha*rig.q_rest[:rig.sl[1]]
        x=np.r_[root,np.zeros(3),value]
        _,_,points=rig.points(x,rotation)
        h.update(angles=rig.angles(x),fingers=np.asarray(points).tolist(),pads=np.asarray(rig.effectors(points,rig._rots)).tolist())
        vertices=operator@skin.from_frame(h)
        self_mesh=quad_self_intersections(vertices,faces)
        result=evaluate_vertices(animation,f,'L',vertices,skin,(operator,faces))
        if alpha==0 and np.max(abs(np.asarray(h['fingers'])-hand['fingers']))>1e-9:raise ValueError('Original FK reconstruction mismatch')
        distribution={}
        for witness in self_mesh['triangulations'][0]['witnesses']:
            pair=[]
            for key in ('first_triangle','second_triangle'):
                ids=triangles[witness[key]]
                bone=names[int(np.argmax(weights[ids].mean(0)))];pair.append(bone)
            k='/'.join(sorted(pair));distribution[k]=distribution.get(k,0)+1
        record=dict(alpha=alpha,nonthumb_joint_coordinates_unchanged=bool(np.array_equal(value[rig.sl[1]:],q[rig.sl[1]:])),geometry_clear=result['geometry_clear'],instrument_penetration_mm=result['instrument']['maximum_penetration_mm'],
            maximum_both_mixed_intersections=self_mesh['unexpected_surface_intersections'],
            all_diagonal_crossing_pairs=self_mesh['possible_triangulation_crossing_pairs'],
            selected_first_diagonal_witness_bone_counts=distribution,
            maximum_joint_change_radians=float(np.max(abs(value-q))),
            original_duties_preserved=True,root_position_unchanged=True,static_only=True,
            native_bounds=bool(np.all(value>=rig.lo-1e-12) and np.all(value<=rig.hi+1e-12)),
            no_playing_obligation=True)
        records.append(record);display['frames'].append(f);print(json.dumps(record),flush=True)
    display['idle_rest_scope']='Four static native42 THUMB-ONLY coordinate blends; no source-connected motion or playing acceptance'
    publish(folder/'display.anim.json',display)
    publish(folder/'MEASUREMENTS.json',dict(status='reported',schema='idle-hand-static-material-probe/v1',records=records,
        source_sha256=sha(source),time=frame['t'],hand_scale=.7284,
        inputs={str(p.relative_to(ROOT)):sha(p) for p in [source,Path(__file__),ROOT/'blockout/rig/hand.py',ROOT/'blockout/rig/comfort_mediapipe.json',ROOT/'blockout/mesh_self.py']},
        scope='Static idle left THUMB only, other four digit coordinates unchanged. Calibrated rest is not force/clinical evidence; no whole-body or continuous-time proof.',
        rig_promoted=False,playing_accepted=False))


if __name__=='__main__':main()
