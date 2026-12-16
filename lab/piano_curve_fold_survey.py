"""Static diagnostic of ring MCP/PIP self-fold vs black-key clearance.

Not a trajectory solver or acceptance test; the actual saved midpoint is the
reference and neither endpoint/source timing nor model is changed on disk.
"""
import argparse,copy,hashlib,importlib.util,json,concurrent.futures
from pathlib import Path
import numpy as np
from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections
from blockout.rig.skin_contact import pose_vector
from lab.piano_phase_skin_refit import evaluate,export_hand
from lab.short_hand_continuous_skin_repair import surface_geometry


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('trial',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    raw=(a.trial/'curve.json').read_bytes();data=json.loads(raw)
    spec=importlib.util.spec_from_file_location('fold_survey_curve',a.trial/'solver.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    curve=m.Curve(data['source'],data['first'],data['second']);controls=np.asarray(data['controls']);frame=curve.frame(.5,controls)
    skin=Skin('R',scale=data['source']['hand_scale']);surface,distal=surface_geometry(skin)
    def measure(pair):
        mcp,pip=pair;hand=copy.deepcopy(frame['hands']['R']);q=pose_vector(curve.rig,hand)[6:];q[13]=np.deg2rad(mcp);q[14]=np.deg2rad(pip)
        hand=export_hand(curve.rig,hand,np.r_[hand['root']['pos'],np.zeros(3),q],np.asarray(hand['root']['rot']),frame['body']['shoulders']['R'])
        action=evaluate(data['source'],frame,'R',hand,skin,surface,distal)
        vertices=surface[0]@skin.from_frame(hand);ss=quad_self_intersections(vertices,surface[1])
        return dict(mcp_deg=mcp,pip_deg=pip,self_crossings=ss['unexpected_surface_intersections'],degenerate=ss['degenerate_triangles'],
            achieved_actions=action['actions'],instrument_triangle_pairs=action['achieved_scene']['triangle_box_pairs'],
            maximum_penetration_mm=action['achieved_scene']['max_penetration_mm'])
    baseq=pose_vector(curve.rig,frame['hands']['R'])[6:];mc=float(np.rad2deg(baseq[13]));pi=float(np.rad2deg(baseq[14]))
    cases=[(mc,pi),(mc,40.),(mc,30.),(6.,40.),(10.,40.),(15.,40.),(6.,30.),(10.,30.),(15.,30.)]
    # HandRig carries FK workspace state; do not share it across threads.
    rows=[]
    for index,pair in enumerate(cases):
        row=measure(pair);rows.append(row)
        (a.out/f'sample_{index:02d}.json').write_text(json.dumps(row,indent=2))
        print('FOLD_SITE',json.dumps(row),flush=True)
    report=dict(status='reported',curve_sha256=hashlib.sha256(raw).hexdigest(),fraction=.5,base_mcp_deg=mc,base_pip_deg=pi,rows=rows,
        scope='Static sensitivity only; no path/contact/join/naturalness feasibility claimed',accepted=False)
    (a.out/'RESULT.json').write_text(json.dumps(report,indent=2));print('FOLD_SURVEY_REPORTED',json.dumps(report),flush=True)


if __name__=='__main__':main()
