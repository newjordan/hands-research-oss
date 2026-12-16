"""Fixed-camera rendering of source versus original-held-bass static restoration."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.coordinated_free_trial import OUT
from lab.free_thumb_review import camera,render
from lab.native_joint_path_trial import publish,sha
from PIL import Image,ImageDraw,ImageFont
p=OUT/'bass_scope';a=json.loads((p/'display.anim.json').read_text());cam=p/'camera.anim.json';publish(cam,camera(a,[-.18,.035,.035],.88,65));render(cam,p/'renders',[0,1],'800x480')
r=json.loads((p/'ACTUAL.json').read_text())['records'];image=Image.new('RGB',(1600,670),'#111b26');d=ImageDraw.Draw(image);font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';big=ImageFont.truetype(font,28);small=ImageFont.truetype(font,22)
d.text((18,12),'ORIGINAL BASS: INDEPENDENT ACTUAL-BLENDER STATIC RESTORATION',font=big,fill='white')
for i,label in enumerate(('Source controller','Coordinated clearance + skin-derived bass')):
 x=i*800;d.text((x+15,55),label,font=small,fill='white');image.paste(Image.open(p/'renders'/f'f_{i:05d}.png').convert('RGB'),(x,90));q=r[i];hold=next(v for v in q['obligations'] if v['role']=='held')
 d.text((x+15,575),f"crossings {q['self_intersections']} | penetration {q['instrument']['maximum_penetration_mm']:.3f} mm",font=small,fill='#ffd09d');d.text((x+15,608),f"original bass {'PASS' if hold['fulfilled'] else 'FAIL'} | actual depth {hold['independent_skin_depth']:.6f}",font=small,fill='#ffd09d')
d.text((18,643),'ONE STATIC POSE. Wrist/root unchanged. Actual motion, entry/exit, force and naturalness NOT accepted.',font=small,fill='#ffd09d');out=p/'MINI_VIZ.png';image.save(out);publish(p/'MINI_RECEIPT.json',dict(status='reported',image_sha256=sha(out),input_sha256={str(q.relative_to(ROOT)):sha(q) for q in (cam,p/'ACTUAL.json',p/'CONTEXT.json',Path(__file__))},performance_accepted=False));print('STATIC_BASS_MINI_VIZ_READY')
