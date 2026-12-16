"""Actual Blender cross-check of original-bass entry/midpoint/exit proposals."""
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_complete_frame
from lab.coordinated_bass_motion_trial import FOLDER
from lab.coordinated_free_trial import OUT
from lab.free_thumb_transfer import SOURCE
from lab.native_joint_path_trial import publish,sha
from lab.coordinated_free_review import run,PYTHON
from lab.free_thumb_review import camera,render
from PIL import Image,ImageDraw,ImageFont

def main():
 audit=json.loads((FOLDER/'PATH_AUDIT.json').read_text());source=json.loads(SOURCE.read_text());a=copy.deepcopy(source);a.pop('qa',None);a['frames']=[];rigs={s:HandRig(s) for s in 'LR'};mapping=[]
 for site in (64.,67.5,70.):
  i=int(site);u=site-i
  get=lambda j:json.loads((OUT/'bass_scope/accepted_static.frame.json' if j==67 else FOLDER/f'site{j}.frame.json').read_text())
  f=get(i) if not u else interpolate_complete_frame(get(i),get(i+1),u,rigs)
  b=source['frames'][i] if not u else interpolate_complete_frame(*source['frames'][i:i+2],u,rigs)
  a['frames'].extend([b,f]);mapping.extend([dict(site=site,kind='source'),dict(site=site,kind='restored')])
 folder=FOLDER/'actual';folder.mkdir(exist_ok=True);animation=folder/'display.anim.json';publish(animation,camera(a,[-.18,.035,.035],.88,65));publish(folder/'DISPLAY_MAP.json',mapping)
 parity=folder/'PARITY.json';run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1','-P','lab/skin_parity.py','--',str(animation),str(parity),'--frames','0,1,2,3,4,5','--levels','2'],folder/'EXPORT.log');run([PYTHON,'lab/skin_parity_check.py',str(parity)],folder/'PARITY_CHECK.log')
 code=run([PYTHON,'lab/contact_window_rendered_audit.py',str(folder),'--source',str(SOURCE),'--animation',str(animation),'--parity',str(parity),'--side','L','--release-source-ownership','--out',str(folder/'ACTUAL.json')],folder/'ACTUAL.log',(0,2));run([PYTHON,'lab/surface_contact_context.py',str(folder),'--frames','0,1,2,3,4,5','--parity','PARITY.json','--output','CONTEXT.json'],folder/'CONTEXT.log');render(animation,folder/'renders',list(range(6)),'760x460')
 rows=json.loads((folder/'ACTUAL.json').read_text())['records'];canvas=Image.new('RGB',(1520,1720),'#111b26');d=ImageDraw.Draw(canvas);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',24);d.text((18,18),'ORIGINAL HELD BASS: SOURCE vs RESTORED ENTRY / MIDPOINT / EXIT',font=font,fill='white')
 for i,r in enumerate(rows):
  x=i%2*760;y=65+i//2*520;canvas.paste(Image.open(folder/'renders'/f'f_{i:05d}.png').convert('RGB'),(x,y));d.text((x+10,y+462),f"site{mapping[i]['site']} | crossings{r['self_intersections']} | bass {'PASS' if r['sampled_action_clear'] else 'FAIL'}",font=font,fill='#a4edc1' if r['sampled_action_clear'] else '#ffc5aa')
 d.text((18,1650),'Actual samples only. Linear joints; external joins, RH, force and naturalness unaccepted.',font=font,fill='#ffc5aa');canvas.save(folder/'MINI_VIZ.png');publish(folder/'RECEIPT.json',dict(status='reported',actual_audit_exit=code,restored_actual_clear=[r['sampled_action_clear'] for r in rows[1::2]],image_sha256=sha(folder/'MINI_VIZ.png'),input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (animation,parity,folder/'ACTUAL.json',folder/'CONTEXT.json',FOLDER/'PATH_AUDIT.json')},performance_accepted=False));print('ACTUAL_BASS_CONNECTED_SAMPLES_REVIEWED')
if __name__=='__main__':main()
