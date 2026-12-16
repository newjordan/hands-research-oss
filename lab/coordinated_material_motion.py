"""Read-only diagnostic for joint-vs-material motion of the serialized C2 path.

No new acceptance thresholds. Same-time derivatives/order and source-context
roll are measurements, not pianist ground truth. Uses immutable PATH evaluator.
"""
import json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
import numpy as np
from lab.coordinated_free_trial import OUT
from lab.coordinated_free_audit import initialize,frame
from lab.native_joint_path_trial import publish,sha
from lab.free_thumb_transfer import SOURCE

def main():
    source=json.loads(SOURCE.read_text());descriptors={k:json.loads((OUT/k/'PATH.json').read_text()) for k in ('thumb','coordinated')}
    initialize(source,descriptors)
    from lab.coordinated_free_audit import STATE
    skin,surface=STATE[2:4];weights=np.asarray(surface[0]@skin.weights)
    # Full distal influenced surface centroid, not a single selected vertex/IK pad.
    regions={d:np.flatnonzero(weights[:,skin.bone_index[f'finger{d}-3']]>.2) for d in (1,3,5)}
    sites=np.arange(60.,74.00001,.125);by={};movements={}
    for kind in ('source','thumb','coordinated'):
        positions=[];gaps=[]
        for s in sites:
            f=frame(kind,float(s));v=np.asarray(surface[0]@skin.from_frame(f['hands']['L']))
            positions.append([v[regions[d]].mean(0) for d in (1,3,5)])
            # Centroid order is weaker than full-surface crossing audit.
            tip=np.array([f['hands']['L']['pads'][i] for i in range(5)])
            gaps.append(np.diff(tip[:,0]).tolist())
        pos=np.array(positions);dt=1/(source['fps']*8)
        by[kind]=pos;movements[kind]=dict(
            distal_centroid_speed_mm_s_rms=float(np.sqrt(np.mean((np.diff(pos,axis=0)*1000/dt)**2))),
            distal_centroid_acceleration_mm_s2_rms=float(np.sqrt(np.mean((np.diff(pos,n=2,axis=0)*1000/dt**2)**2))),
            distal_centroid_jerk_mm_s3_rms=float(np.sqrt(np.mean((np.diff(pos,n=3,axis=0)*1000/dt**3)**2))),
            pad_x_adjacent_gaps_mm=(np.array(gaps)*1000).tolist())
    for kind in ('thumb','coordinated'):
        movements[kind]['maximum_distal_centroid_change_mm']={str(d):float(np.linalg.norm(by[kind][:,i]-by['source'][:,i],axis=1).max()*1000) for i,d in enumerate((1,3,5))}
    publish(OUT/'MATERIAL_MOTION.json',dict(status='reported',sites=sites.tolist(),summary=movements,
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (SOURCE,OUT/'thumb/PATH.json',OUT/'coordinated/PATH.json',Path(__file__))},
        scope='113 sites, centroid derivatives at dt1/192s; pad x order only. C2 joint angles do NOT certify C2 skin motion when source root/elbow context remains nonsmooth. No thumb contact anchor promised in this free-thumb interval, no expert naturalness, clinical, force or continuous collision threshold.',performance_accepted=False,rig_promoted=False))
    print('MATERIAL_SPACE_MOTION_REPORTED',json.dumps({k:{a:b for a,b in v.items() if a!='pad_x_adjacent_gaps_mm'} for k,v in movements.items()}),flush=True)
if __name__=='__main__':main()
