"""Compose a fixed-pose comparison from immutable Blender/audit evidence."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from PIL import Image, ImageDraw, ImageFont
from lab.native_joint_path_trial import publish, sha
from lab.actuation_bracket_review import FOLDER as REPORT_ROOT
F='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
font=lambda n: ImageFont.truetype(F,n)

def main():
    a=json.loads((REPORT_ROOT/'COMPARISON.json').read_text())
    actual=json.loads((REPORT_ROOT/'ACTUAL_RIGHT_AUDIT.json').read_text())
    labels=['Frozen warm start','Matched continued solve','Inner depth bracket']
    canvas=Image.new('RGB',(1560,990),'#101e2b');draw=ImageDraw.Draw(canvas)
    draw.text((20,15),'PIANO HANDS: CONTACT MARGIN, NOT A PERFECT PERFORMANCE',font=font(24),fill='white')
    draw.text((20,50),'Same source keys / timing / normal .7284 anatomy / level2 skin / camera. Selected RH poses only.',font=font(17),fill='#b7cbda')
    pins=[]
    for row in range(2):
        for col,label in enumerate(labels):
            i=row*3+col;x=20+col*515;y=90+row*290
            p=REPORT_ROOT/'renders'/f'f_{i:05d}.png'
            im=Image.open(p).convert('RGB');im.thumbnail((500,220));canvas.paste(im,(x,y+25))
            draw.text((x,y),label+(' | native 42' if row==0 else ' | +.431'),font=font(17),fill='white')
            record=actual['records'][i]
            clear=record['sampled_action_clear']
            errors=[abs(d['incoming_depth']-d['independent_skin_depth']) for d in record['obligations'] if d['role']=='held']
            draw.text((x,y+249),f'Actual RH: {"PASS" if clear else "FAIL"}; max depth error {max(errors,default=0):.6f}',font=font(15),fill='#95d8ad' if clear else '#f3a894')
            pins.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p)))
    y=686
    for name,label in [('matched_control','Continued control'),('inner_bracket','Inner bracket')]:
        r=a['treatments'][name];s=r['summary'];d=r['derivatives']
        text=(f'{label}: sampled clear {s["sampled_playing_clear"]}/{s["samples"]}; held {s["fulfilled_holds"]}/{s["holds"]}; '
              f'joint RMS jerk {d["joint_jerk_rms_rad_s3"]:.1f}; max penetration {s["maximum_penetration_mm"]:.5f} mm')
        draw.text((20,y),text,font=font(18),fill='#b7cbda');y+=35
    draw.text((20,817),f'Relative motion guard: {a["relative_motion_no_regression"]}; local gain decision: {a["local_gain"]}',font=font(18),fill='#ffcc87')
    draw.text((20,859),'Independent audit: 81 right-hand sites; unchanged .001 normalized depth tolerance; BOTH/MIXED skin.',font=font(17),fill='white')
    draw.text((20,898),'Left hand, whole-body, connected joins, positive skin separation and continuous-time clearance remain unaccepted.',font=font(16),fill='#f0b28e')
    draw.text((20,934),'Static diagnosis. Jerk is an engineering comparison, not a clinical comfort or naturalness score.',font=font(16),fill='#a7bdce')
    out=REPORT_ROOT/'MATCHED_PANEL.png'
    if out.exists(): raise FileExistsError(out)
    canvas.save(out)
    publish(REPORT_ROOT/'PANEL_RECEIPT.json',dict(status='reported',inputs=pins,output=out.relative_to(ROOT).as_posix(),sha256=sha(out),code_sha256=sha(Path(__file__)),rig_promoted=False))
    print('MATCHED_ACTUAL_PANEL_CREATED',out,flush=True)

if __name__=='__main__': main()
