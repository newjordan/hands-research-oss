"""Neutral-referenced true polygon-loop sections of folded/smoothed PIP skin."""
import argparse,copy,json
from pathlib import Path
import numpy as np
from blockout.skin import Skin
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.piano_joint_sections import section_loops


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('checks',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    anim=json.loads(a.source.read_bytes());skin=Skin('R',scale=anim['hand_scale']);(op,faces),distal=surface_geometry(skin)
    triangles=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]);weights=op@skin.weights;rows=[]
    for frame in (16,17,18):
        hand=anim['frames'][frame]['hands']['R']
        with np.load(a.checks/f'BASE_f{frame}_n24.npz') as d:posed={k:op@d[k][skin.vertex_ids] for k in ('original','corrected')}
        for digit in (3,4):
            bone=f'finger{digit}-2';neutral=copy.deepcopy(hand);neutral['angles'][bone]['flex']=0.
            # Cutting a dominant-bone subset opens the surface at blended skin.
            # Cut the entire hand; select the loop containing the joint origin.
            tri=triangles
            for variant,h,v in [('neutral',neutral,op@skin.from_frame(neutral)),('original',hand,posed['original']),('corrected',hand,posed['corrected'])]:
                rotations,heads,_=skin.sk.fk(h['root']['rot'],h['root']['pos'],h['angles'])
                half=copy.deepcopy(h['angles']);half[bone]['flex']*=.5
                rr,_,_=skin.sk.fk(h['root']['rot'],h['root']['pos'],half)
                normal=rr[bone][:,1];axis=rotations[bone]@skin.sk.axes[bone]['flex']
                for offset in (-.004,-.002,.000017,.002,.004):
                    origin=heads[bone]+normal*offset
                    cut=section_loops(v,tri,origin,normal,axis,select_origin=True)
                    row=dict(frame=frame,digit=digit,variant=variant,station_mm=offset*1000,**cut);rows.append(row)
                    print('NEUTRAL_SECTION',json.dumps(row),flush=True)
    result=dict(status='reported',rows=rows,scope='Pose-derived half-flexion plane, actual single polygon-loop area, no tissue-volume interpretation.')
    (a.out/'RESULT.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':main()
