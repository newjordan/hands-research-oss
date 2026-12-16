"""Improved static-source boundary panel: scale, metric legend, actual checks."""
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
inputs=[]
def read(p):
    inputs.append(p)
    return json.loads(p.read_text())
checks=read(ROOT/'lab/references/hand_style_20261012/checked_figures.json')
photo=next(r for r in checks['records'] if r['key']=='raised_Fig5_6_print7_pdf19')
p=ROOT/photo['crop'];inputs.append(p)
if sha(p)!=photo['crop_sha256']:raise ValueError('Checked photograph changed')
dimension=read(out/'HAND_DIMENSION.json')
fig,ax=plt.subplots(2,3,figsize=(17,10),facecolor='#f4f1e9')
for row,(folder,indices,source,label,audit) in enumerate([
    ('render_right_boundaries',[40,55],out/'right_total_long_v5/BOUNDARY_CHECK.json','Contact-control drill',out/'RIGHT_ACTUAL_AUDIT.json'),
    ('render_hanon_boundaries',[30,35],out/'hanon12_total_v5/BOUNDARY_CHECK.json','Frozen Hanon No.12',out/'HANON_ACTUAL_AUDIT.json')]):
    records=read(source)['records'];actual=read(audit)['records']
    for col,(index,r,ar) in enumerate(zip(indices,records,actual)):
        p=out/folder/f'f_{col:05d}.png';inputs.append(p)
        ax[row,col].imshow(Image.open(p))
        depth=ar['instrument']['maximum_penetration_mm']
        dep=f'{depth:.2f} mm' if depth>=.01 else '<0.01 mm'
        acts='; '.join(f'{d["role"]} MIDI {d["pitch"]}: '+('OK' if d['fulfilled'] else 'FAIL') for d in ar['obligations'])
        ax[row,col].set_title(f'{label} | fixed source pose {index} | t={ar["t"]:.3f}s\n'
            f'Actual skin pair detections: {ar["self_intersections"]}; instrument penetration: {dep}\n{acts}',fontsize=10)
ax[0,2].imshow(Image.open(ROOT/photo['crop']))
ax[0,2].set_title('Brée 1905: posed photographic example, Figs5–6\nprinted p.7 / PDF19; qualitative, not measured contact',fontsize=10)
p=out/'references/matthay_pdf123_p107.png';inputs.append(p)
ax[1,2].imshow(Image.open(p))
ax[1,2].set_title('Matthay 1905: prepare next notes while supported\nprinted p.107 / PDF123, item23: DOUBLE-NOTE TURNS only',fontsize=10)
for a in ax.flat:a.axis('off')
fig.suptitle('STATIC BOUNDARY POSES: A SMOOTHER CANNOT REPAIR WHAT IS FIXED',fontsize=18,weight='bold')
fig.text(.035,.025,
    f'Modeled wrist-to-middle-tip rest chain: {dimension["modeled_wrist_to_middle_tip_chain_cm"]:.2f} cm; scale .7284 unchanged, not a photographic size measurement.\n'
    'Pose index = original exported frame number; t = clip-local time; MIDI60 = C4, 62 = D4, 69 = A4, 72 = C5, 77 = F5.\n'
    'Skin pair counts test both/mixed diagonals of one hand. Penetration is hand-to-INSTRUMENT, a different metric; neither inferred from these renders.\n'
    'OK requires fixed command vs independent skin depth within .001; held depth >=.9 with both-diagonal support; release depth <=.1.\n'
    'Actual Blender checks confirm these SELECTED poses only. Static photographs/renders do not show force, playback, clinical comfort or whole-path clearance.',fontsize=9)
fig.tight_layout(rect=[0,.145,1,.94])
p=out/'fixed_boundary_reference_panel_v2.png'
if p.exists():raise FileExistsError(p)
fig.savefig(p,dpi=130);plt.close(fig)
publish(out/'BOUNDARY_VISUALS_v2.json',dict(status='reported',inputs={p.relative_to(ROOT).as_posix():sha(p) for p in inputs},outputs=['fixed_boundary_reference_panel_v2.png'],scope='Static illustrations beside checked handbook photograph; numeric captions actual Blender selected-pose audit, no continuous clearance inferred.'))
print('CORRECTED_BOUNDARY_PANEL_V2_CREATED')
