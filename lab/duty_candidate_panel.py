"""Matched static side views, not video; metrics refer to selected actual skin."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
from lab.native_joint_path_trial import publish,sha
out=ROOT/'artifacts/realism/duty_spline_20261013'
folder=out/'right_total_short_v5'
actual=json.loads((folder/'ACTUAL_SELECTED_AUDIT.json').read_text())
poses=json.loads((folder/'DISPLAY_SITES.json').read_text())
fig,ax=plt.subplots(2,2,figsize=(13,8),facecolor='#f4f1e9')
paths=[folder/'ACTUAL_SELECTED_AUDIT.json',folder/'DISPLAY_SITES.json']
for i,a in enumerate(ax.flat):
 p=folder/'render_display_poses'/f'f_{i:05d}.png';paths.append(p)
 a.imshow(Image.open(p));r=actual['records'][i];q=poses['sites'][i]
 acts='; '.join(f'{d["role"]} MIDI{d["pitch"]}: '+('OK' if d['fulfilled'] else 'FAIL') for d in r['obligations'])
 a.set_title(('UNCONSTRAINED total C2' if i%2==0 else 'CONTACT-constrained total C2')+
     f' | t={r["t"]:.6f}s\nActual maximum penetration: {r["instrument"]["maximum_penetration_mm"]:.3f} mm; '+acts,fontsize=10)
 a.axis('off')
fig.suptitle('MATCHED NORMAL-SIZED HANDS: LESS PENETRATION IS NOT YET PLAYING',fontsize=17,weight='bold')
fig.text(.035,.022,'Top row: original native time42; bottom: unseen fraction .431 of interval42→43. All four actual samples FAIL playing.\nHand rest chain 17.71 cm, scale .7284; anatomy, incoming keys, ownership and other hand unchanged.\nStatic side-camera renders illustrate selected poses, NOT continuous clearance/comfort or improved whole performance.',fontsize=10)
fig.tight_layout(rect=[0,.1,1,.94]);p=out/'matched_candidate_side_panel.png'
if p.exists():raise FileExistsError(p)
fig.savefig(p,dpi=140);plt.close(fig)
publish(out/'CANDIDATE_VISUALS.json',dict(status='reported',input_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in paths},outputs=['matched_candidate_side_panel.png'],scope='Matched static selected native and off-grid poses; numeric physical-actuation captions independently actual-Blender audited; all selected fail.'))
print('MATCHED_CANDIDATE_PANEL_CREATED')
