"""Matched same-skin linear-depth vs skin-driven-key measured mini-viz."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lab.coordinated_bass_motion_trial import FOLDER
from lab.coordinated_free_trial import OUT
from lab.native_joint_path_trial import publish,sha

def main():
 linear=json.loads((FOLDER/'PATH_AUDIT.json').read_text());contact=json.loads((FOLDER/'CONTACT_EVAL.json').read_text());l=sorted(linear['records'],key=lambda x:x['site']);c=sorted(contact['records'],key=lambda x:x['site']);assert [x['site'] for x in l]==[x['site'] for x in c];time=[280+r['site']/24 for r in l]
 plt.style.use('dark_background');fig,axes=plt.subplots(3,1,figsize=(14,10),sharex=True);colors=['#ffba85','#8aedc7']
 for kind,rows,color in [('Linear endpoint key depths',l,colors[0]),('Skin-derived key44 replay',c,colors[1])]:
  axes[0].plot(time,[1000*abs(r['obligations'][0]['command_depth']-r['obligations'][0]['independent_skin_depth']) for r in rows],'.-',label=kind,color=color)
  axes[1].plot(time,[r['instrument']['maximum_penetration_mm']*1000 for r in rows],'.-',label=kind,color=color)
  axes[2].step(time,[int(r['sampled_action_clear']) for r in rows],where='mid',label=kind,color=color)
 axes[0].axhline(1,color='white',linestyle=':',label='unchanged .001 normalized-depth agreement limit');axes[0].set_ylabel('Depth disagreement ×1000');axes[1].set_ylabel('Key penetration (µm)');axes[2].set_ylabel('Left held note + geometry clear');axes[2].set_xlabel('Original suite time (s)');axes[2].set_yticks([0,1]);axes[2].set_yticklabels(['FAIL','PASS'])
 for ax in axes:ax.grid(alpha=.2);ax.legend(loc='upper right',fontsize=9)
 fig.suptitle('SAME MOVING SKIN: LINEAR KEY BLENDING IS NOT CONTACT-PRESERVING\n25 paired samples | linear17/25 → skin-driven25/25 | same .7284 hand, wrist, fingers, notes and source time',fontsize=16)
 fig.text(.04,.015,'Research result, not perfect playing: external joins/RH remain failed; linear joints are not C2. Independent actual midpoint receipts retained.',fontsize=10,color='#ffba85');fig.tight_layout(rect=(.02,.05,.98,.92));out=OUT/'contact_replay_viz';out.mkdir(exist_ok=True);image=out/'MINI_VIZ.png';assert not image.exists();fig.savefig(image,dpi=130);plt.close(fig);publish(out/'RECEIPT.json',dict(status='reported',image_sha256=sha(image),input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (FOLDER/'PATH_AUDIT.json',FOLDER/'CONTACT_EVAL.json',Path(__file__))},performance_accepted=False,scope='Paired measured same-skin command-depth and contact plot; no natural/continuous clearance acceptance'));print('SAME_SKIN_CONTACT_MEASUREMENT_MINI_VIZ_READY')
if __name__=='__main__':main()
