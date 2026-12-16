"""Show three matched technical-exercise instants; no motion/acceptance claim."""
import hashlib
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'artifacts/realism/control_exercises_20261013/R_hold_low_move'
REF=ROOT/'lab/references/control_exercises_20261013'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    a=json.loads((BASE/'planned.anim.json').read_text())
    p=json.loads((BASE/'planned.parity.json').read_text())
    if not p['passed'] or p['validation']!='complete' or a['hand_scale']!=.7284:
        raise ValueError('Normal-sized production geometry parity required')
    canvas=Image.new('RGB',(1596,1040),'#101621');d=ImageDraw.Draw(canvas)
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    big=ImageFont.truetype(font,27);small=ImageFont.truetype(font,20)
    d.text((16,12),'Technical control test: hold C4 with thumb; repeat D4 with index',font=big,fill='white')
    d.text((16,51),'Normal .7284 hand / strict 0.5–3.5 s held gate / assigned thumb and index unchanged',font=small,fill='#bcd7ea')
    inputs={}
    for j,(i,label) in enumerate([(18,'0.750 s: thumb hold only'),(27,'1.125 s: index press'),(33,'1.375 s: index release')]):
        path=BASE/'stills'/f'f_{i:05d}.png';im=Image.open(path).convert('RGB');im.thumbnail((520,300))
        canvas.paste(im,(12+j*532,112));inputs[str(path.relative_to(ROOT))]=sha(path)
        d.text((12+j*532,83),label,font=small,fill='white')
        d.text((12+j*532,419),'Held thumb C4: no finite top support',font=small,fill='#ffcb85')
    d.text((16,461),'FAIL: held thumb depressed 0/71 frames; moving index proxy 25/25 is not skin-contact proof.',font=small,fill='#ffcb85')
    d.text((16,493),'All 6 sampled thumb holds and 3 index presses lack exposed distal-skin support on both diagonals.',font=small,fill='#ffcb85')
    reference=ROOT/'lab/references/hand_style_20261012/checked_crops/raised_Fig5_6_print7_pdf19_caption_checked.png'
    im=Image.open(reference).convert('RGB');im.thumbnail((920,460));canvas.paste(im,(16,546));inputs[str(reference.relative_to(ROOT))]=sha(reference)
    d.text((970,565),'Brée / Leschetizky, 1905, p.7',font=small,fill='white')
    d.text((970,601),'Actual posed photographs, Figs.5–6.',font=small,fill='white')
    d.text((970,635),'Other digits hold while one moves.',font=small,fill='white')
    d.text((970,669),'Not measured force or motion data.',font=small,fill='#bcd7ea')
    d.text((970,703),'Shadows obscure exact contact.',font=small,fill='#bcd7ea')
    d.text((970,756),'Render also hides the thumb:',font=small,fill='#ffcb85')
    d.text((970,790),'appearance is not the acceptance gate.',font=small,fill='#ffcb85')
    d.text((970,840),'Thumb proxy lies 12–13 mm',font=small,fill='white')
    d.text((970,874),'past the front edge at shown holds.',font=small,fill='white')
    d.text((16,1010),'Static sample panel only. No corrected trajectory, comfort, force or continuous-clearance claim.',font=small,fill='#bcd7ea')
    target=BASE/'held_control_photographic_comparison.png'
    if target.exists():raise ValueError('Do not replace a published panel')
    canvas.save(target)
    receipt=dict(schema='piano-control-static-panel/v1',status='reported',panel=str(target.relative_to(ROOT)),
        panel_sha256=sha(target),animation_sha256=sha(BASE/'planned.anim.json'),inputs=inputs,
        production_parity_sha256=sha(BASE/'planned.parity.json'),performance_accepted=False)
    with (REF/'panel_receipt.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
