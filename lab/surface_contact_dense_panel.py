"""Compose actual matched dense-solve poses, not a continuous playing certificate."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from PIL import Image,ImageDraw,ImageFont
from lab.native_joint_path_trial import publish,sha
root=ROOT/'artifacts/realism/surface_contact_20261013'
output=root/'dense_matched_panel_v2.png'
if output.exists():raise FileExistsError(output)
canvas=Image.new('RGB',(1500,740),'#141c27');draw=ImageDraw.Draw(canvas)
f=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
draw.text((20,14),'DENSER SURFACE CONTACT — TWO SELECTED ACTUAL RIGHT-HAND SAMPLES',font=f(23),fill='white')
draw.text((20,52),'Two passing samples shown. Original source, .7284 anatomy, keys/duties/times and camera. Static, NOT a performance.',font=f(17),fill='#b7cbd8')
control=json.loads((root/'ACTUAL_RIGHT_AUDIT.json').read_text());dense=json.loads((root/'ACTUAL_DENSE_AUDIT.json').read_text());inputs=[]
for row,index in enumerate((2,5)):
 for column,(label,folder,audit) in enumerate((('Vertex control','render_front3q',control),('Dense surface + jerk budgets','render_dense',dense))):
  x=20+column*740;y=94+row*275
  p=root/folder/f'f_{index:05d}.png';image=Image.open(p).convert('RGB');image.thumbnail((705,215));canvas.paste(image,(x,y+25))
  record=next(r for r in audit['records'] if r['frame']==index);duty=record['obligations'][0]
  draw.text((x,y),f'{label} | t={record["t"]:.6f}s',font=f(17),fill='white')
  draw.text((x,y+241),f'{"PASS at this sample" if record["sampled_action_clear"] else "FAIL"} | Pen {record["instrument"]["maximum_penetration_mm"]:.6f} mm | MIDI60 {duty["incoming_depth"]:.6f}/{duty["independent_skin_depth"]:.6f}',font=f(16),fill='#8bcba1' if record['sampled_action_clear'] else '#efa38a')
  inputs.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p)))
draw.text((20,659),'Depth legend: command / skin-derived normalized key travel. Unchanged .001 agreement gate; actual level2 skin.',font=f(16),fill='#b7cbd8')
draw.text((20,691),'Still 7/21 FAIL. Joint RMS budget +1.65%, wrist-chart RMS +2.05%. Left/body/continuous motion not solved.',font=f(15),fill='#f0bd7d')
canvas.save(output)
for name in ('ACTUAL_RIGHT_AUDIT.json','ACTUAL_DENSE_AUDIT.json'):
 inputs.append(dict(path=(root/name).relative_to(ROOT).as_posix(),sha256=sha(root/name)))
publish(root/'DENSE_PANEL_v2.json',dict(status='reported',inputs=inputs,output=output.relative_to(ROOT).as_posix(),sha256=sha(output),code_sha256=sha(Path(__file__)),rig_promoted=False))
print('DENSE_MATCHED_ACTUAL_PANEL_CREATED')
