"""Labeled static comparisons; never a smoothness/comfort proof."""
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'artifacts/realism/root_contact_20261013'
REF=ROOT/'lab/references/root_contact_20261013'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
font=ImageFont.truetype(FONT,20)
small=ImageFont.truetype(FONT,16)
canvas=Image.new('RGB',(1510,1310),'#161f2b')
draw=ImageDraw.Draw(canvas)
draw.text((20,15),'NORMAL-SIZE ROOT/CONTACT DIAGNOSTIC - BOTH TRAJECTORIES FAIL',font=font,fill='white')
draw.text((20,47),'Scale .7284; unchanged notes/digits. Right: ideal plan key states imposed, NOT proven actuation.',font=small,fill='#ffd788')
draw.text((20,78),'Original failing controller',font=font,fill='white')
draw.text((765,78),'Opt-in actual-skin + bounded wrist translation',font=font,fill='white')
report=json.loads((ART/'transport_v3/report.json').read_text())
records={r['frame']:r for r in report['records']}
inputs=[]
for row,index in enumerate((18,27,33)):
    y=110+row*265
    for col,directory in enumerate(('source_stills','transport_stills')):
        path=ART/directory/f'f_{index:05d}.png'
        image=Image.open(path).convert('RGB');image.thumbnail((720,225))
        canvas.paste(image,(20+col*745,y));inputs.append(path)
    duties=records[index]['duties']
    text='; '.join(f"{d['role']} digit {d['finger']}: {'support' if d['triangle_supported_both'] else 'NO support'}" for d in duties)
    draw.text((20,y+228),f't={index/24:.3f}s; measured right: {text}',font=small,fill='#ffd788')
photo=ROOT/'lab/references/hand_style_20261012/checked_crops/raised_Fig5_6_print7_pdf19_caption_checked.png'
manual=ROOT/'lab/references/contact_priority_20261013/matthay_pdf128.png'
for col,path in enumerate((photo,manual)):
    im=Image.open(path).convert('RGB');im.thumbnail((700,295))
    canvas.paste(im,(20+745*col,960));inputs.append(path)
draw.text((20,920),'Bree/Leschetizky Figs5-6: posed photographs',font=small,fill='white')
draw.text((765,920),'Matthay p112: instructional drawings',font=small,fill='white')
draw.text((20,1270),'References guide duties/alignment, not force/comfort limits. Still images cannot prove smoothness or continuous clearance.',font=small,fill='#ffd788')
output=ART/'root_contact_photographic_comparison.png'
canvas.save(output)
receipt=dict(schema='piano-root-contact-panel/v1',output=str(output.relative_to(ROOT)),
    output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
    inputs={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
    performance_accepted=False,static_only=True)
with (REF/'panel_receipt.json').open('x') as f:json.dump(receipt,f,indent=2)
print(output)
