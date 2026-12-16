"""Independent winner check for lab axial PIP reblend; immutable source/contact.

Exports posed base mesh for actual Blender. Saved key scenes are separate skin-
derived diagnostics. No accepted playing/anatomical/full-motion claim.
"""
import argparse,copy,hashlib,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import numpy as np
from blockout.skin import Skin
from blockout.mesh_self import quad_self_intersections
from blockout.piano_geometry import scene_from_animation
from blockout.rig.motion import interpolate_complete_frame
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.piano_joint_corrective_check import actions
from lab.piano_joint_axial_reblend import axial_reblend
from lab.piano_joint_sections import section_loops
from lab.piano_random_probe import piano


def corrected(skin,hand,protected,width=.012,center=-.003):
    original=skin.from_frame(hand);out=original.copy()
    for digit in (3,4):out=axial_reblend(skin,hand,out,digit,protected,width,center)
    return out


def measure(job):
    source,out,index,frame_ids,sample=job;anim=json.loads(Path(source).read_bytes())
    skins={s:Skin(s,scale=anim['hand_scale']) for s in 'LR'};sk=skins['R'];(op,faces),distal=surface_geometry(sk)
    contact=np.unique(np.concatenate([x[0] for x in distal.values()]));protected=np.unique(op[contact].indices)
    if sample is None:
        frame=anim['frames'][index];label=f'f{index}';alpha=None
    else:
        alpha=float(sample);position=frame_ids[0]+(frame_ids[1]-frame_ids[0])*alpha
        left=min(int(position),frame_ids[1]-1);fraction=position-left
        frame=interpolate_complete_frame(anim['frames'][left],anim['frames'][left+1],fraction,{s:piano._rig(s) for s in 'LR'});label=f'u{index:02d}'
    hand=frame['hands']['R'];original=sk.from_frame(hand);after=corrected(sk,hand,protected)
    beforev,afterv=op@original,op@after
    if not np.array_equal(beforev[contact],afterv[contact]):raise ValueError('Protected evaluated contact moved')
    ss=quad_self_intersections(afterv,faces)
    tri=np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]],faces[:,[0,1,3]],faces[:,[1,2,3]]])
    achieved=actions(anim,frame,beforev,distal,tri);scene=scene_from_animation(anim,dict(frame,keys=achieved))
    hits=scene.triangle_contacts(afterv,tri,tolerance=1e-5);depth,_=scene.closest(afterv,scene.candidates(afterv))
    sections=[]
    for digit in (3,4):
        bone=f'finger{digit}-2';angles=copy.deepcopy(hand['angles']);angles[bone]['flex']*=.5
        rr,hh,_=sk.sk.fk(hand['root']['rot'],hand['root']['pos'],angles);normal=rr[bone][:,1];axis=rr[bone]@sk.sk.axes[bone]['flex']
        neutral=copy.deepcopy(hand);neutral['angles'][bone]['flex']=0.
        rn,hn,_=sk.sk.fk(neutral['root']['rot'],neutral['root']['pos'],neutral['angles']);vn=op@sk.from_frame(neutral)
        for offset in (-.004,-.002,.000017,.002,.004):
            ref=section_loops(vn,tri[:len(tri)//2],hn[bone]+rn[bone][:,1]*offset,rn[bone][:,1],rn[bone]@sk.sk.axes[bone]['flex'],select_origin=True)
            cut=section_loops(afterv,tri[:len(tri)//2],hh[bone]+normal*offset,normal,axis,select_origin=True)
            sections.append(dict(digit=digit,station_mm=offset*1000,neutral=ref,corrected=cut,
                area_ratio=cut['area_mm2']/ref['area_mm2'] if cut['valid'] and ref['valid'] else None))
    total=sum(len(s.vertex_ids) for s in skins.values());base=np.empty((total,3));base[skins['L'].vertex_ids]=skins['L'].from_frame(frame['hands']['L']);base[sk.vertex_ids]=original;changed=base.copy();changed[sk.vertex_ids]=after
    np.savez_compressed(Path(out,f'BASE_{label}.npz'),original=base,corrected=changed)
    row=dict(label=label,frame=index if sample is None else None,fraction=alpha,score_time=anim['start']+frame['t'],
        self_crossings=ss['unexpected_surface_intersections'],self_clear=ss['surface_intersection_clear'],degenerate=ss['degenerate_triangles'],
        distal_exactly_unchanged=True,achieved_actions_exactly_unchanged=True,achieved_actions=achieved,
        instrument_triangle_pairs=sum(len(x) for _,x in hits),maximum_penetration_mm=float(max(0.,-depth.min())*1000),
        max_displacement_mm=float(np.linalg.norm(afterv-beforev,axis=1).max()*1000),sections=sections)
    Path(out,f'CHECK_{label}.json').write_text(json.dumps(row,indent=2));return row


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--frames',default='12,14,16,17,18,20');p.add_argument('--interval',default='16,18');p.add_argument('--sites',type=int,default=17);p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    if a.sites<2:raise ValueError('At least two temporal sites required')
    a.out.mkdir(parents=True,exist_ok=False);raw=a.source.read_bytes();frame_ids=tuple(map(int,a.interval.split(',')))
    jobs=[(str(a.source.resolve()),str(a.out.resolve()),i,frame_ids,None) for i in map(int,a.frames.split(','))]
    jobs += [(str(a.source.resolve()),str(a.out.resolve()),i,frame_ids,float(u)) for i,u in enumerate(np.linspace(0,1,a.sites))]
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=multiprocessing.get_context('spawn')) as pool:
        rows=list(pool.map(measure,jobs))
    for r in rows:print('AXIAL_WINNER_CHECK',r['label'],r['self_crossings'],r['instrument_triangle_pairs'],[round(x['area_ratio'],3) if x['area_ratio'] else None for x in r['sections']],flush=True)
    if a.source.read_bytes()!=raw:raise ValueError('Source changed')
    result=dict(status='reported',source=str(a.source.resolve()),source_sha256=hashlib.sha256(raw).hexdigest(),width_m=.012,center_m=-.003,rows=rows,promoted=False,naturalness_accepted=False)
    (a.out/'RESULT.json').write_text(json.dumps(result,indent=2))

if __name__=='__main__':main()
