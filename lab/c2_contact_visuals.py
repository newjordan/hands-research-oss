"""Measured, static C2/contact comparison with checked historical photographs.

No motion clip, comfort claim, or continuous-clearance claim is generated.
"""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out = ROOT/'artifacts/realism/c2_contact_20261013'
    ref = ROOT/'lab/references/c2_contact_20261013'
    right_names = [('Linear control','right_linear_v1'),('C2 native','right_c2_native_v2'),
                   ('C2 + projections','right_c2_projected_v2')]
    left_names = [('Linear control','left_linear_v1'),('C2 native','left_c2_native_v2')]
    paths = [out/d/'report.json' for _,d in right_names+left_names]
    reports = {d:json.loads((out/d/'report.json').read_text()) for _,d in right_names+left_names}
    fig, axes = plt.subplots(2,3,figsize=(15,8),layout='constrained')
    for row,names,side in [(0,right_names,'RIGHT, 192-Hz matched clock'),
                           (1,left_names,'LEFT, 96-Hz matched clock')]:
        for label,d in names:
            report = reports[d]; records = report['records']
            t = [r['t'] for r in records]
            axes[row,0].plot(t,[r['instrument']['maximum_penetration_mm'] for r in records],'.-',label=label)
        labels = [label for label,_ in names]
        axes[row,1].bar(labels,[reports[d]['summary']['clear'] for _,d in names],color=['#a95448','#326e97','#43876e'][:len(names)])
        for x,(_,d) in enumerate(names):
            s = reports[d]['summary']; axes[row,1].text(x,s['clear']+.5,f"{s['clear']}/{s['samples']}",ha='center')
        axes[row,2].bar(labels,[reports[d]['motion']['wrist_jerk_maximum'] for _,d in names],color=['#a95448','#326e97','#43876e'][:len(names)])
        axes[row,0].set(title=side+' | skin vs instrument',xlabel='Source-relative real time (s)',ylabel='Vertex penetration (mm)')
        axes[row,0].legend(fontsize=9)
        axes[row,1].set(title='All sampled clearance + hold/release gates',ylabel='Clear samples',ylim=(0,max(reports[d]['summary']['samples'] for _,d in names)+3))
        axes[row,2].set(title='Wrist jerk, matched finite differences',ylabel='m/s^3 (not comfort validation)')
        axes[row,1].tick_params(axis='x',labelsize=9);axes[row,2].tick_params(axis='x',labelsize=9)
    fig.suptitle('TOTAL-PATH C2 IS NOT ENOUGH: contact and left-hand failures retained',fontsize=15)
    fig.savefig(out/'c2_contact_measurements_v2.png',dpi=145);plt.close(fig)
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
    small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
    title = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24)
    canvas=Image.new('RGB',(1460,1110),'#101821'); draw=ImageDraw.Draw(canvas)
    draw.text((22,16),'REFERENCE-INFORMED C2 TRANSPORT / ACTUAL-SKIN DIAGNOSTIC',font=title,fill='white')
    draw.text((22,51),'Normal hands at scale 0.7284. All native times/poses fixed. Matched STATIC images, not a performance clip.',font=f,fill='#ffdba6')
    input_images = []
    for j,(r_idx,l_idx) in enumerate([(10,3),(12,5),(18,7)]):
        y = 86+j*175
        for x,d,i,label in [(20,'right_linear_top',r_idx,'RIGHT LINEAR'),(746,'right_projected_top_v2',r_idx,'RIGHT C2 + PROJECTIONS')]:
            p=out/d/f'f_{i:05d}.png';input_images.append(p)
            image=Image.open(p).convert('RGB');image.thumbnail((690,138));canvas.paste(image,(x,y+27))
            record=reports['right_c2_projected_v2']['records'][i]
            draw.text((x,y),f'{label}: t={record["t"]:.6f} s',font=small,fill='#d4e6fa')
        if j==2:
            audit=json.loads((out/'right_c2_projected_v2/rendered_audit.json').read_text())
            draw.text((746,y+146),f'Actual Blender worst witness: {audit["maximum_penetration_mm"]:.5f} mm penetration. Still FAILED.',font=small,fill='#ffac9d')
    photo=ref/'bree-030.png';input_images.append(photo)
    image=Image.open(photo).convert('RGB');image.thumbnail((370,463));canvas.paste(image,(20,625))
    draw.text((410,637),'PHOTOGRAPHED HANDBOOK: BREE / LESCHETIZKY (1905)',font=f,fill='white')
    lines=['Figs 14-15, printed p.18 / PDF p.30, Cornell scan.',
           '"not thrust forward with a jerk"; follow "evenly and horizontally".',
           'Posed historical photographs motivate a smooth-transport hypothesis.',
           'They provide NO numerical joint trajectory or medical comfort limit.',
           '',
           'LEFT-HAND COUNTEREXAMPLE (same frozen exercise):',
           'Linear: 23/25 sampled clear, all 25 original holds met.',
           'C2 native: 20/25 clear, 23/25 original holds met.',
           'Actual Blender: 0.87884 mm penetration; two holds below 0.9.',
           '',
           'Right C2 + projections: 54/54 holds, 17/17 releases, 25/41 clear.',
           'C2 addresses derivative jumps, NOT contact feasibility or comfort.',
           'No interhand/continuous-collision/force claim. NO RIG PROMOTION.']
    for j,line in enumerate(lines):draw.text((410,674+29*j),line,font=small,fill='#ffceae' if 'NO ' in line or 'COUNTER' in line else '#cfd5df')
    canvas.save(out/'c2_reference_static_panel_v2.png')
    receipt=dict(status='reported',static_only=True,inputs={p.relative_to(ROOT).as_posix():sha(p) for p in paths+input_images},
        outputs={p.relative_to(ROOT).as_posix():sha(p)for p in [out/'c2_contact_measurements_v2.png',out/'c2_reference_static_panel_v2.png']},
        hand_scale=.7284,performance_accepted=False,rig_promoted=False)
    with (out/'visuals_receipt_v2.json').open('x') as stream:json.dump(receipt,stream,indent=2);stream.write('\n')
    print('MEASURED_STATIC_ARTIFACTS_WRITTEN')


if __name__=='__main__':
    main()
