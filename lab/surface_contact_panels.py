"""Matched rig/reference panels and frozen measurements, never acceptance."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from PIL import Image,ImageDraw,ImageFont
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lab.native_joint_path_trial import publish,sha

F='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
font=lambda n:ImageFont.truetype(F,n)

def panel(root):
    output=root/'matched_reference_panel_v2.png'
    if output.exists():raise FileExistsError(output)
    canvas=Image.new('RGB',(1600,1200),'#112030');draw=ImageDraw.Draw(canvas)
    draw.text((20,14),'FINITE-SURFACE CONSTRAINT: LOCAL GAIN, UNSEEN REGRESSION',font=font(26),fill='white')
    draw.text((20,51),'Matched .7284 anatomy, original keys/duties/times, same oblique camera. All six actual right-hand sites FAIL.',font=font(18),fill='#ffc476')
    manifest=[]
    treatments=['Warm start','Vertex control','Clipped surface']
    audit=json.loads((root/'ACTUAL_RIGHT_AUDIT.json').read_text())
    for row in range(2):
        for col,label in enumerate(treatments):
            i=row*3+col;source=root/'render_front3q'/f'f_{i:05d}.png'
            x,y=20+col*520,85+row*310
            draw.text((x,y),label+(' | native42, t=1.750000s' if row==0 else ' | +.431, t=1.767958s'),font=font(16),fill='white')
            image=Image.open(source).convert('RGB');image.thumbnail((505,235));canvas.paste(image,(x,y+28))
            r=audit['records'][i];d=r['obligations'][0]
            draw.text((x,y+264),f"Pen {r['instrument']['maximum_penetration_mm']:.6f} mm | MIDI60 depth {d['incoming_depth']:.6f}/{d['independent_skin_depth']:.6f}",font=font(13),fill='#ffb291')
            manifest.append(dict(path=source.relative_to(ROOT).as_posix(),sha256=sha(source),frame=i))
    refs=[('lab/references/hand_style_20261012/checked_crops/raised_Fig5_6_print7_pdf19_caption_checked.png','Bree 1905, Figs5-6, printed p7 / PDF19: held vs moving digit photograph'),('lab/references/contact_priority_20261013/matthay_pdf128.png','Matthay 1905, p112 / PDF128: thumb Figs16/19, clinging-touch Fig17')]
    for col,(file,label) in enumerate(refs):
        x=20+col*790;y=725;source=ROOT/file
        draw.text((x,y),label,font=font(13),fill='#bcd8ef')
        image=Image.open(source).convert('RGB');image.thumbnail((760,360));canvas.paste(image,(x,y+25))
        manifest.append(dict(path=file,sha256=sha(source)))
    draw.text((20,1090),'Depth legend: command / independently skin-derived, normalized key travel. Unchanged agreement gate: |difference| <= .001.',font=font(16),fill='#ffc476')
    draw.text((20,1120),'Historical photo/diagram are qualitative, NOT numeric comfort evidence. Static renders; zero penetration does not imply playing.',font=font(16),fill='white')
    draw.text((20,1155),'No key rewrite or rig promotion. Separate left-hand actual audit: 90 both/mixed self-intersections at all six poses.',font=font(16),fill='#ffc476')
    canvas.save(output)
    publish(root/'REFERENCE_PANEL_v2.json',dict(status='reported',inputs=manifest,output=output.relative_to(ROOT).as_posix(),sha256=sha(output),code_sha256=sha(Path(__file__)),rig_promoted=False))
    print('MATCHED_REFERENCE_PANEL_CREATED')

def measurements(root):
    output=root/'surface_contact_measurements.png'
    if output.exists():raise FileExistsError(output)
    names=['vertex_control','clipped','dense_budget','smooth_rms'];labels=['Vertex control','Clipped','Dense+budgets','Exact joint RMS cost']
    rows=[json.loads((root/n/'SURFACE_AUDIT.json').read_text()) for n in names]
    fig,axes=plt.subplots(2,3,figsize=(15,9));colors=['#d48463','#4a88a3','#78a66b','#ad7ca2']
    fields=[('sampled_playing_clear','Fully valid playing samples','of 21','summary'),('fulfilled_holds','Fulfilled source-owned holds','of 28','summary'),('maximum_penetration_mm','Worst instrument penetration','mm','summary'),('joint_jerk_rms_rad_s3','Exact selected-hand RMS joint jerk','rad/s^3','derivatives'),('joint_jerk_peak_rad_s3','Exact selected-hand peak joint jerk','rad/s^3','derivatives'),('wrist_rotation_chart_jerk_rms_rad_s3','Exact wrist-chart RMS jerk','rad/s^3','derivatives')]
    for ax,(field,title,unit,section) in zip(axes.ravel(),fields):
        values=[r[section]['contact_c2'][field] for r in rows]
        ax.bar(range(4),values,color=colors);ax.set_xticks(range(4),labels,rotation=12,fontsize=9);ax.set_title(title);ax.set_ylabel(unit)
        for i,v in enumerate(values):ax.text(i,v,f'{v:.4f}' if unit=='mm' else f'{v:.1f}',ha='center',va='bottom')
    fig.suptitle('SURFACE CONTACT AND MOTION MUST IMPROVE TOGETHER',fontsize=18)
    fig.text(.5,.015,'6 native + 15 predeclared unseen times; original normal-scale hand, duty ledger and key commands.\nPolynomial jerk is a kinematic metric, not a clinical comfort score. No continuous or whole-path acceptance.',ha='center',fontsize=11)
    fig.tight_layout(rect=(0,.075,1,.94));fig.savefig(output,dpi=130);plt.close(fig)
    publish(root/'MEASUREMENT_PANEL.json',dict(status='reported',inputs={n:dict(path=(root/n/'SURFACE_AUDIT.json').relative_to(ROOT).as_posix(),sha256=sha(root/n/'SURFACE_AUDIT.json')) for n in names},output=output.relative_to(ROOT).as_posix(),sha256=sha(output),code_sha256=sha(Path(__file__)),rig_promoted=False))
    print('FROZEN_SURFACE_CONTACT_MEASUREMENTS_CREATED')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['reference','measurements']);a=p.parse_args()
    root=ROOT/'artifacts/realism/surface_contact_20261013'
    panel(root) if a.mode=='reference' else measurements(root)
