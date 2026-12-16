"""Static matched reference/contact panel and measured path comparison (no motion claim)."""
import copy
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import pose_vector
from blockout.rig.motion import interpolate_frame
from lab.contact_feasibility_trial import save,sha
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
    p=ROOT/'artifacts/realism/contact_projection_20261013';ref=ROOT/'lab/references/contact_projection_20261013'
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
    titlefont=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24)
    small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
    canvas=Image.new('RGB',(1400,1140),'#101821');draw=ImageDraw.Draw(canvas)
    draw.text((24,15),'ALL DIGITS MAY MOVE: NORMAL-HAND CONTACT PROJECTION',font=titlefont,fill='#eeeeee')
    draw.text((24,52),'Three matched STATIC midpoints; wrist/rotation fixed. Not a connected or comfortable performance.',font=font,fill='#ffdba6')
    for n,(idx,time) in enumerate([(41,1.7291667),(42,1.7708333),(43,1.8125)]):
        y=92+n*221
        for x,folder,label in [(22,'baseline_top','LINEAR PREDICTOR - FAIL'),(706,'projected_top','ALL-DIGIT PROJECTION - SAMPLED CLEAR')]:
            im=Image.open(p/folder/f'f_{n:05d}.png').convert('RGB');im.thumbnail((660,173));canvas.paste(im,(x,y+29))
            draw.text((x,y),f'{label}   t={time:.6f}s',font=font,fill='#ffb899'if folder=='baseline_top'else'#98e5c1')
    photo=Image.open(ref/'raised_Fig5_6_print7_pdf19_caption_checked.png').convert('RGB');photo.thumbnail((488,313));canvas.paste(photo,(22,762))
    draw.text((536,769),'PHOTOGRAPHIC HANDBOOK REFERENCE',font=titlefont,fill='#eeeeee')
    lines=["Bree / Leschetizky (1905), Figs 5-6, printed p.7 / PDF p.19.",
        "Illustrates one finger moving while other fingers retain keys.",
        "Printed p.11 cautions against holding inactive fingers up spasmodically.",
        "Experiment: tiny anatomical corrections, not rigid inactive-joint locks.",
        "Maximum correction: 0.93 degrees; inactive-digit maximum: 0.386 degrees.",
        "Photos guide state/shape hypotheses only: no calibrated angles or forces.",
        "Actual Blender skin confirms 3/3 midpoint samples clear; no comfort proof.",
        "Connected quadratic path still fails 3/15 interior samples.",
        "Both hands shown; ONLY right hand was repaired/audited in this panel."]
    for j,line in enumerate(lines):draw.text((536,810+j*29),line,font=small,fill='#ccccdd')
    out=p/'projection_reference_panel.png';canvas.save(out)
    files=[ref/'raised_Fig5_6_print7_pdf19_caption_checked.png',ref/'bree_inactive-023.png']+[p/d/f'f_{i:05d}.png'for d in ['baseline_top','projected_top']for i in range(3)]
    save(p/'reference_panel_receipt.json',dict(status='reported',output=out.relative_to(ROOT).as_posix(),sha256=sha(out),
        inputs={f.relative_to(ROOT).as_posix():sha(f)for f in files},static_comparison=True,
        left_hand_repaired=False,performance_accepted=False,rig_promoted=False))
    # Matched 96-Hz quarter grid only. Dense linear-only sample rate is not used
    # for the derivative comparison: derivative values depend on sample rate.
    reports={n:json.loads((p/d/'report.json').read_text())for n,d in
        [('Linear','path_linear_v1'),('Quadratic','path_quadratic_v2'),('C2 correction','path_sextic_v2')]}
    fig,axes=plt.subplots(2,2,figsize=(13,8));fig.patch.set_facecolor('white')
    for name,d in reports.items():
        rows=[r for r in d['records']if abs(r['fraction']*4-round(r['fraction']*4))<1e-10]
        t=np.array([r['t']for r in rows]);pen=[r['instrument']['maximum_penetration_mm']for r in rows]
        tri=[r['instrument']['triangle_intersections']for r in rows]
        axes[0,0].plot(t,pen,'o-',label=name);axes[0,1].plot(t,tri,'o-',label=name)
    axes[0,0].set(title='Instrument vertex penetration (mm)',xlabel='Real source-relative time (s)',ylabel='mm')
    axes[0,1].set(title='Instrument triangle intersections (both diagonals)',xlabel='Real source-relative time (s)',ylabel='count')
    names=list(reports);clear=[reports[n]['quarter_sites']['clear']for n in names]
    axes[1,0].bar(names,clear,color=['#a8453d','#408c78','#586cc5']);axes[1,0].set(ylim=(0,16),title='Interior sampled-action clear (same 15 sites)',ylabel='clear / 15')
    for i,v in enumerate(clear):axes[1,0].text(i,v+.3,f'{v}/15',ha='center')
    rig=HandRig('R');metrics={}
    for name,directory in [('Linear','path_linear_v1'),('Quadratic','path_quadratic_v2'),('C2 correction','path_sextic_v2')]:
        an=json.loads((p/directory/'diagnostic.anim.json').read_text());fs=an['frames'][::2]if name=='Linear'else an['frames']
        dt=np.diff([f['t']for f in fs]);assert np.allclose(dt,1/96,rtol=0,atol=1e-12)
        q=np.array([pose_vector(rig,f['hands']['R'])for f in fs]);metrics[name]={}
        for field,cols in [('joint',slice(6,None)),('wrist',slice(0,3))]:
            for order,label in [(1,'speed'),(2,'acceleration'),(3,'jerk')]:
                v=np.diff(q[:,cols],n=order,axis=0)/(1/96)**order
                magnitude=np.linalg.norm(v,axis=1)if field=='wrist'else abs(v)
                metrics[name][f'{field}_{label}_maximum']=float(np.max(magnitude))
    axes[1,1].bar(names,[metrics[n]['joint_jerk_maximum']for n in names],color=['#a8453d','#408c78','#586cc5'])
    axes[1,1].set(title='Joint jerk, matched 96-Hz finite differences',ylabel='rad/s^3 (NOT comfort calibration)')
    for ax in axes.flat:ax.grid(alpha=.2,axis='y')
    axes[0,0].legend();axes[0,1].legend()
    fig.suptitle('Small finger corrections improve contact; neither endpoint-preserving curve solves the path',fontsize=15)
    fig.tight_layout(rect=(0,.07,1,.96));fig.text(.05,.02,'Normal scale .7284 | Original times/owners/gates | Corrections do not smooth inherited wrist velocity jumps | RIG NOT PROMOTED',fontsize=10)
    plot=p/'projection_path_comparison.png';fig.savefig(plot,dpi=120);plt.close(fig)
    initial=json.loads((ROOT/'artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json').read_text());j=[]
    for i in range(41,44):
        k=json.loads((p/f'midpoints_v1/pair{i}.frame.json').read_text());base=interpolate_frame(initial['frames'][i],initial['frames'][i+1],.5,{'R':rig})
        delta=pose_vector(rig,k['hands']['R'])[6:]-pose_vector(rig,base['hands']['R'])[6:]
        j.append(dict(pair=i,root_exact=k['hands']['R']['root']==base['hands']['R']['root'],
            joint_correction_max_rad=float(max(abs(delta))),inactive_correction_max_rad=float(max(abs(delta[8:])))))
    save(p/'matched_96hz_metrics.json',dict(status='reported',sample_hz=96,metrics=metrics,knot_checks=j,
        plot_sha256=sha(plot),comfort_validated=False,performance_accepted=False,rig_promoted=False))
    save(p/'plot_receipt.json',dict(status='reported',output=str(plot.relative_to(ROOT)),sha256=sha(plot),
        input_sha256={str(p/d/'report.json'):sha(p/d/'report.json')for d in ['path_linear_v1','path_quadratic_v2','path_sextic_v2']}))
    print(out);print(plot)
if __name__=='__main__':main()
