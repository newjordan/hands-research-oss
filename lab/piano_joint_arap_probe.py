"""Frame18 rest-metric corrective probe; every candidate gets exact fold veto."""
import argparse,copy,json
from pathlib import Path
import numpy as np
from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.piano_joint_corrective import BendCollar
from lab.piano_joint_arap import LocalARAP
from lab.piano_joint_sections import section_loops


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('checks',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--frame',type=int,default=18);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    anim=json.loads(a.source.read_bytes());hand=anim['frames'][a.frame]['hands']['R'];sk=Skin('R',scale=anim['hand_scale']);(op,faces),distal=surface_geometry(sk)
    contact=np.unique(np.concatenate([x[0] for x in distal.values()]));protected=np.unique(op[contact].indices)
    with np.load(a.checks/f'BASE_f{a.frame}_n24.npz') as d:initial=d['corrected'][sk.vertex_ids]
    neutral=copy.deepcopy(hand)
    for digit in (3,4):neutral['angles'][f'finger{digit}-2']['flex']=0.
    reference=sk.from_frame(neutral)
    free=np.unique(np.concatenate([BendCollar(sk,digit=d,protected_indices=protected).indices for d in (3,4)]))
    arap=LocalARAP(reference,sk.faces,free);tri=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]);rows=[]
    for anchor in (0.,.03,.3,3.):
        x,history=arap.solve(initial,iterations=60,anchor=anchor);v=op@x
        if not np.array_equal(v[contact],(op@initial)[contact]):raise ValueError('Distal stencil changed')
        ss=quad_self_intersections(v,faces);sections=[]
        for digit in (3,4):
            bone=f'finger{digit}-2';angles=copy.deepcopy(hand['angles']);angles[bone]['flex']*=.5
            rr,hh,_=sk.sk.fk(hand['root']['rot'],hand['root']['pos'],angles);normal=rr[bone][:,1];axis=rr[bone]@sk.sk.axes[bone]['flex']
            for offset in (-.002,.000017,.002):
                sections.append(dict(digit=digit,station_mm=offset*1000,**section_loops(v,tri,hh[bone]+normal*offset,normal,axis,select_origin=True)))
        row=dict(anchor=anchor,crossings=ss['unexpected_surface_intersections'],clear=ss['surface_intersection_clear'],
            degenerate=ss['degenerate_triangles'],distal_exactly_unchanged=True,sections=sections,final_metric=history[-1],
            maximum_change_mm=float(np.linalg.norm(x-initial,axis=1).max()*1000))
        np.savez_compressed(a.out/f'BASE_anchor{anchor}.npz',corrected=x)
        rows.append(row);print('ARAP_PROBE',json.dumps(row),flush=True)
    (a.out/'RESULT.json').write_text(json.dumps(dict(status='reported',frame=a.frame,rows=rows,promoted=False),indent=2))

if __name__=='__main__':main()
