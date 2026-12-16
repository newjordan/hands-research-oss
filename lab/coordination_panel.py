"""Present measured pose controls without animating their static timestamps."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
from PIL import Image,ImageDraw,ImageFont
FOLDER=ROOT/'artifacts/realism/coordination_review_20261013'
def main():
    FOLDER.mkdir(exist_ok=True);raw=ROOT/'artifacts/realism/anchored_roll_fold_20261013';solve=ROOT/'artifacts/realism/anchored_roll_fold_solve_20261013';a=json.loads((raw/'ACTUAL_R.json').read_text());b=json.loads((solve/'ACTUAL_R.json').read_text());r=json.loads((solve/'RESULT.json').read_text())
    rows=[(raw,0,'Warm: 11.77 deg roll; original thumb hold',a['records'][0]),(raw,1,'Roll halved; thumb joints locked',a['records'][1]),(raw,2,'Half roll + 4 deg inward; thumb joints locked',a['records'][2]),(raw,3,'Inward turn + arbitrary finger curl',a['records'][3]),(solve,1,'Coordinated low-roll / inward fold solve',b['records'][1])]
    canvas=Image.new('RGB',(1960,2110),'#111923');d=ImageDraw.Draw(canvas);font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
    d.text((22,16),'Operator-guided coordination: lean/turn + fold, NOT a rigid wrist lift',font=font(28),fill='white')
    d.text((22,58),'Five STATIC native42 poses. Same .7284 anatomy, source key depth, camera/lens and material thumb anchor.',font=font(20),fill='#bcd8ee')
    pins={}
    for index,(folder,frame,title,act) in enumerate(rows):
        x=20+(index%2)*970;y=104+(index//2)*620;p=folder/'renders'/f'f_{frame:05d}.png';im=Image.open(p).convert('RGB');im.thumbnail((940,540));canvas.paste(im,(x,y+32));pins[p.relative_to(ROOT).as_posix()]=sha(p)
        d.text((x,y),title,font=font(19),fill='white')
        d.text((x,y+575),f'Actual RH hold {"PASS" if act["sampled_action_clear"] else "FAIL"}; penetration {act["instrument"]["maximum_penetration_mm"]:.6f} mm; self crossings {act["self_intersections"]}',font=font(18),fill='#a3e1ba' if act['sampled_action_clear'] else '#f2adad')
    x,y=1005,1455
    lines=['Measured coordinated pose:',f'Roll 11.77 -> {r["roll_degrees"]:.2f} degrees','Same material thumb point stays fixed analytically.','Thumb joints articulate up to 1.54 deg; not rigidly locked.','Inward turn 4 deg; wrist moves 13.35 mm.','Actual RH: source-held key gate + skin self checks pass.','Actual two-hand: interhand crossings 0; idle L still 88.','','Important: these are NOT five motion frames.','Temporal transfer and source joins are separate gates.','Current curved target still looks bulky / glove-like.','No clinical comfort or perfect-playing claim.']
    for j,line in enumerate(lines):d.text((x,y+j*30),line,font=font(18),fill='#c7dbea')
    d.text((22,2040),'Why not just dial down roll? Lowering the ulnar side with fixed joints drives fingers through neighboring keys.',font=font(20),fill='#f0d1a0')
    d.text((22,2072),'Finite-skin contact must constrain coordinated articulation, original finger identity and real source timing together.',font=font(19),fill='#c7dbea')
    dest=FOLDER/'COORDINATION_PANEL.png';canvas.save(dest)
    publish(FOLDER/'PANEL_RECEIPT.json',dict(status='reported',panel_sha256=sha(dest),inputs={**pins,raw.relative_to(ROOT).as_posix()+'/ACTUAL_R.json':sha(raw/'ACTUAL_R.json'),solve.relative_to(ROOT).as_posix()+'/ACTUAL_R.json':sha(solve/'ACTUAL_R.json'),solve.relative_to(ROOT).as_posix()+'/RESULT.json':sha(solve/'RESULT.json')},scope='Five matched actual static poses, not a motion sequence or naturalness acceptance',rig_promoted=False));print('MATCHED_COORDINATION_STATIC_PANEL_READY')
if __name__=='__main__':main()
