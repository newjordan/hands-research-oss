"""Independent complete-surface material-station section audit for axial skinning.

Cross sections follow a predeclared rest axial centerline transported by the
candidate's declared proximal/distal reblend profile. Each plane normal is the
finite-difference centerline tangent, not the daughter bone axis cutting the
proximal phalanx obliquely. Neutral areas come from actual closed mesh loops.
"""
import argparse,json
from pathlib import Path
import numpy as np
from blockout.skin import Skin
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.piano_joint_axial_reblend import axial_reblend
from lab.piano_joint_sections import section_loops


def station_frame(skin,hand,digit,station,width,center):
    transforms=skin.transforms(hand['root']['rot'],hand['root']['pos'],hand['angles'],hand['elbow'])
    proximal=skin.bone_index[f'finger{digit}-1'];distal=skin.bone_index[f'finger{digit}-2']
    bind=skin.bind[distal].copy()
    # local coordinates for a point on the daughter bone's rest centerline
    def point(s):
        # Bind points are unscaled; Skin.transforms already embeds hand_scale.
        world=bind[:3,3]+bind[:3,1]*(s/skin.sk.scale)
        local=[]
        for index in (proximal,distal):
            b=skin.bind[index]
            local.append((world-b[:3,3])@b[:3,:3])
        t=np.clip(.5+.5*(s-center)/width,0.,1.);w=t*t*(3-2*t)
        values=[m[:3,:3]@q+m[:3,3] for m,q in zip(transforms[[proximal,distal]],local)]
        return (1-w)*values[0]+w*values[1]
    origin=point(station);tangent=point(station+1e-6)-point(station-1e-6);tangent/=np.linalg.norm(tangent)
    axis=transforms[distal,:3,0];axis=axis-tangent*np.dot(axis,tangent);axis/=np.linalg.norm(axis)
    stretch=float(np.linalg.norm(point(station+1e-6)-point(station-1e-6))/2e-6)
    return origin,tangent,axis,stretch


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('checks',type=Path);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);source=json.loads(a.source.read_bytes());checks=json.loads((a.checks/'RESULT.json').read_bytes())
    skin=Skin('R',scale=source['hand_scale']);(op,faces),distal=surface_geometry(skin)
    tri=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]);rows=[];weights=op@skin.weights
    for frame_id in (16,17,18,20):
        hand=source['frames'][frame_id]['hands']['R'];neutral=json.loads(json.dumps(hand));neutral['angles']={}
        reference=op@skin.from_frame(neutral)
        with np.load(a.checks/f'BASE_f{frame_id}.npz') as data:vertices=op@data['corrected'][skin.vertex_ids]
        for digit in (3,4):
            region=weights[:,[i for i,n in enumerate(skin.names) if n.startswith(f'finger{digit}-')]].sum(1)>.99
            for station in np.linspace(-.006,.006,13)+.000017:
                args=(digit,float(station),checks['width_m'],checks['center_m'])
                origin,normal,axis,stretch=station_frame(skin,hand,*args);o0,n0,a0,_=station_frame(skin,neutral,*args)
                rest=section_loops(reference,tri,o0,n0,a0,select_origin=True,vertex_region=region);cut=section_loops(vertices,tri,origin,normal,axis,select_origin=True,vertex_region=region)
                ratio=cut['area_mm2']/rest['area_mm2'] if cut['valid'] and rest['valid'] else None
                row=dict(frame=frame_id,digit=digit,station_mm=float(station*1000),reference=rest,candidate=cut,axial_centerline_stretch=stretch,area_ratio=ratio,stretch_adjusted_ratio=ratio*stretch if ratio is not None else None)
                rows.append(row)
    report=dict(status='reported',rows=rows,scope='Material-centerline sections of the complete skin; finite stations, no tissue-volume or anatomical approval.',promoted=False)
    (a.out/'RESULT.json').write_text(json.dumps(report,indent=2))
    for i in (16,17,18,20):
        for d in (3,4):
            selected=[r for r in rows if r['frame']==i and r['digit']==d]
            print('MATERIAL_SECTIONS',i,d,'valid',sum(r['area_ratio'] is not None for r in selected),'area',[round(r['area_ratio'],3) if r['area_ratio'] else None for r in selected],'adjusted',[round(r['stretch_adjusted_ratio'],3) if r['stretch_adjusted_ratio'] else None for r in selected])

if __name__=='__main__':main()
