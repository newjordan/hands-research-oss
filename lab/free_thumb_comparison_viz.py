"""Compare measured actual reference/rest/path poses with fixed matched framing."""
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.free_thumb_transfer import FOLDER
from lab.native_joint_path_trial import publish,sha
from lab.free_thumb_review import camera,render
from PIL import Image,ImageDraw,ImageFont

def main():
    folder=FOLDER/'comparison_viz';folder.mkdir(exist_ok=True)
    base=json.loads((FOLDER/'rest_display.anim.json').read_text());path=json.loads((FOLDER/'collision_path/display.anim.json').read_text())
    a=copy.deepcopy(base);a['frames']=[]
    for row in range(3):
        a['frames'].extend([base['frames'][row*3],base['frames'][row*3+2],path['frames'][row*2+1]])
    source=folder/'camera.anim.json';publish(source,camera(a,[-.18,.035,.035],.88,65))
    render(source,folder/'renders',list(range(9)),'760x460')
    rest=json.loads((FOLDER/'rest_actual_subdiv/ACTUAL.json').read_text())
    actual=json.loads((FOLDER/'collision_path/actual/ACTUAL.json').read_text())
    rows=[]
    for row in range(3):rows.extend([rest['records'][row*3],rest['records'][row*3+2],actual['records'][row*2+1]])
    W,H=2280,1800;p=Image.new('RGB',(W,H),'#111b26');d=ImageDraw.Draw(p)
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';big=ImageFont.truetype(font,38);mid=ImageFont.truetype(font,25);small=ImageFont.truetype(font,22)
    d.text((24,18),'CHOPIN WORKING HAND: COLLISION-AWARE THUMB vs REST',font=big,fill='white')
    d.text((24,70),'Matched actual Blender poses | .7284 anatomy | fixed 65 mm camera | wrist and working little finger unchanged',font=mid,fill='#b9d0e2')
    for k,text in enumerate(['Original controller','Rejected full-rest transplant','Collision-aware joint path']):d.text((k*760+16,114),text,font=mid,fill='white')
    for i,r in enumerate(rows):
        x=i%3*760;y=155+i//3*520;p.paste(Image.open(folder/'renders'/f'f_{i:05d}.png').convert('RGB'),(x,y))
        d.text((x+12,y+462),f"Source {280+r['t']:.4f}s | crossings {r['self_intersections']}",font=small,fill='#ffd09d')
        d.text((x+12,y+490),f"Key penetration {r['instrument']['maximum_penetration_mm']:.3f} mm | bass hold FAIL",font=small,fill='#ffd09d')
    d.text((24,1728),'Local clipping improvement is NOT piano-playing acceptance. Fixed finger/key defects remain; transition audit reported separately.',font=small,fill='#ffd09d')
    image=folder/'MINI_VIZ.png'
    if image.exists():raise FileExistsError(image)
    p.save(image)
    pins={str(q.relative_to(ROOT)):sha(q) for q in [source,FOLDER/'rest_actual_subdiv/ACTUAL.json',FOLDER/'collision_path/actual/ACTUAL.json',Path(__file__)]}
    publish(folder/'RECEIPT.json',dict(status='reported',image_sha256=sha(image),input_sha256=pins,performance_accepted=False,scope='Nine matched actual stills, not a source-connected motion proof. Framing changed uniformly from first rest panel to keep whole hand visible.'))
    print('COMPARISON_MINI_VIZ_READY')
if __name__=='__main__':main()
