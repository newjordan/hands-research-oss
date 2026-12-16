"""Lab-only middle-idle corridor trial with measured axial PIP skinning.

Reuses native contact objective, unchanged score/clock and exact distal patches.
Only middle DOFs are free; held thumb/root and prepared ring stay at safe seed.
"""
import argparse,copy,hashlib,json,time
from pathlib import Path
from scipy.spatial.transform import Rotation
from lab import piano_phase_skin_refit as refit
from lab.piano_axial_skin import AxialSkin
from lab.piano_random_probe import piano
from blockout.rig.skin_contact import pose_vector
from blockout.mesh_self import quad_self_intersections
from lab.short_hand_continuous_skin_repair import surface_geometry
import numpy as np


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('seed',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--frame',type=int,default=18);p.add_argument('--nfev',type=int,default=100);p.add_argument('--pip-min-deg',type=float);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    raw=a.source.read_bytes();source=json.loads(raw);seed=json.loads(a.seed.read_bytes());hand=seed['frames'][a.frame]['hands']['R'];rig=piano._rig('R')
    # This session-local lab alias never changes blockout.skin or rig assets.
    refit.Skin=AxialSkin;clock=time.time()
    if a.pip_min_deg is not None:
        native_least_squares=refit.least_squares
        def bounded(fun,x0,*,bounds,**kw):
            low,high=(np.asarray(v).copy() for v in bounds)
            if len(x0)!=4:raise ValueError('Only explicit four-DOF middle trial supported')
            low[2]=max(low[2],np.deg2rad(a.pip_min_deg));x0=np.clip(x0,low+1e-9,high-1e-9)
            return native_least_squares(fun,x0,bounds=(low,high),**kw)
        refit.least_squares=bounded
    info,candidate=refit.solve_site(source,a.frame,'R',max_nfev=a.nfev,allow_rotation=True,self_rounds=3,
        initial_hand=hand,free_digits=[2],free_root=False,guard_triangle_pitches=[70,73,75])
    skin=AxialSkin('R',scale=source['hand_scale']);surface,distal=surface_geometry(skin)
    frame=copy.deepcopy(source['frames'][a.frame]);frame['hands']['R']=candidate
    action=refit.evaluate(source,frame,'R',candidate,skin,surface,distal);ss=quad_self_intersections(surface[0]@skin.from_frame(candidate),surface[1])
    required=refit.duties(source,source['start']+frame['t'],'R');active={pitch for _,pitch in required}
    report=dict(status='reported',source_sha256=hashlib.sha256(raw).hexdigest(),seed_sha256=hashlib.sha256(a.seed.read_bytes()).hexdigest(),elapsed_s=time.time()-clock,optimizer=info,contacts=action,self=ss,
        middle_angles_deg=np.rad2deg(pose_vector(rig,candidate)[14:18]).tolist(),required=required,pip_min_deg=a.pip_min_deg,
        wrong_half={p:d for p,d in action['actions'].items() if int(p) not in active and d>=.5},
        limitation='Static middle-only trial, no trajectory/shape/visual admission.',promoted=False)
    result=copy.deepcopy(seed);result['frames'][a.frame]['hands']['R']=candidate;result['frames'][a.frame]['body']['elbows']['R']=candidate['elbow']
    (a.out/'candidate.anim.json').write_text(json.dumps(result));(a.out/'RESULT.json').write_text(json.dumps(report,indent=2));print('AXIAL_MIDDLE_TRIAL',json.dumps({k:v for k,v in report.items() if k not in ('optimizer','self')}),flush=True)

if __name__=='__main__':main()
