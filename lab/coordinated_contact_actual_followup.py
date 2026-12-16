"""Actual same-skin off-grid key-depth replay followup at failed midpoints."""
import json,copy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.coordinated_bass_contact_eval import initialize,corrected_frame
from lab.coordinated_free_trial import OUT
from lab.coordinated_bass_motion_trial import FOLDER
from lab.coordinated_free_review import run,PYTHON
from lab.native_joint_path_trial import publish,sha
from lab.free_thumb_transfer import SOURCE

def main():
 result=json.loads((FOLDER/'CONTACT_EVAL.json').read_text());assert result['summary']['combined_eligible_clear']==25
 source=json.loads(SOURCE.read_text());files=[OUT/'bass_scope/accepted_static.frame.json' if i==67 else FOLDER/f'site{i}.frame.json' for i in range(64,71)];frames={i:json.loads(p.read_text()) for i,p in zip(range(64,71),files)};initialize(source,frames)
 a=copy.deepcopy(source);a.pop('qa',None);a['frames']=[]
 for i,u in [(64,.5),(65,.5),(67,.5)]:a['frames'].append(corrected_frame(i,u)[0])
 folder=FOLDER/'contact_eval_actual';folder.mkdir(exist_ok=True);anim=folder/'display.anim.json';publish(anim,a);parity=folder/'PARITY.json';run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1','-P','lab/skin_parity.py','--',str(anim),str(parity),'--frames','0,1,2','--levels','2'],folder/'EXPORT.log');run([PYTHON,'lab/skin_parity_check.py',str(parity)],folder/'PARITY_CHECK.log');code=run([PYTHON,'lab/contact_window_rendered_audit.py',str(folder),'--source',str(SOURCE),'--animation',str(anim),'--parity',str(parity),'--side','L','--release-source-ownership','--out',str(folder/'ACTUAL.json')],folder/'ACTUAL.log',(0,2));run([PYTHON,'lab/surface_contact_context.py',str(folder),'--frames','0,1,2','--parity','PARITY.json','--output','CONTEXT.json'],folder/'CONTEXT.log');r=json.loads((folder/'ACTUAL.json').read_text());publish(folder/'RECEIPT.json',dict(status='reported',actual_audit_exit=code,actual_clear=r['clear'],samples=r['samples'],input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (SOURCE,anim,parity,folder/'ACTUAL.json',folder/'CONTEXT.json',FOLDER/'CONTACT_EVAL.json')},scope='Three failed linear-depth midpoint skins, only source-owned bass44 command now re-evaluated from skin. No source joins/RH/continuous/comfort acceptance.',performance_accepted=False));print('ACTUAL_SAME_SKIN_CONTACT_REPLAY',r['clear'],r['samples'])
if __name__=='__main__':main()
