"""Read-only endpoint plots with checked photographic and handbook references."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from lab.native_joint_path_trial import publish,sha


def main():
    out=ROOT/'artifacts/realism/duty_spline_20261013'
    paths=[]
    def read(p):
        paths.append(p);return json.loads(p.read_text())
    left=read(out/'right_total_long_v5/BOUNDARY_CHECK.json')
    right=read(out/'hanon12_total_v5/BOUNDARY_CHECK.json')
    checks=read(ROOT/'lab/references/hand_style_20261012/checked_figures.json')
    photo=next(r for r in checks['records'] if r['key']=='raised_Fig5_6_print7_pdf19')
    for f,key in [('crop','crop_sha256'),('source_page','source_sha256')]:
        p=ROOT/photo[f];paths.append(p)
        if sha(p)!=photo[key]:raise ValueError('Checked handbook photograph changed')
    fig,ax=plt.subplots(2,3,figsize=(16,9),facecolor='#f4f1e9')
    for row,(folder,indices,records,label) in enumerate([
        ('render_right_boundaries',[40,55],left['records'],'SOURCE contact drill'),
        ('render_hanon_boundaries',[30,35],right['records'],'FROZEN Hanon No.12')]):
        for col,(i,r) in enumerate(zip(indices,records)):
            p=out/folder/f'f_{col:05d}.png';paths.append(p)
            ax[row,col].imshow(Image.open(p))
            acts='; '.join(f'{d["role"]} {d["pitch"]}: '+('OK' if d['fulfilled'] else 'FAIL') for d in r['obligations'])
            ax[row,col].set_title(f'{label} | pinned native {i}\n{r["self_intersections"]} self intersections; {r["instrument"]["maximum_penetration_mm"]:.3f} mm\n{acts}',fontsize=10)
    ax[0,2].imshow(Image.open(ROOT/photo['crop']))
    ax[0,2].set_title('Brée 1905: photograph, Figs5–6\nprinted p.7 / PDF19 (qualitative only)',fontsize=11)
    p=out/'references/matthay_pdf123_p107.png';paths.append(p)
    ax[1,2].imshow(Image.open(p))
    ax[1,2].set_title('Matthay 1905: preparing next contact\nprinted p.107 / PDF123, item23 (double-note turns)',fontsize=11)
    for a in ax.flat:a.axis('off')
    fig.suptitle('PREPARATION MUST BE FEASIBLE BEFORE ENTRY / EXIT ARE PINNED',fontsize=17,weight='bold')
    fig.text(.04,.02,'Original SOURCE poses, identical hand-camera settings, .7284 fixed anatomy. No repaired performance shown.\nA C2 interior cannot change a failed fixed boundary. Photos are posed teaching examples, not force/contact/comfort measurements.\nThe new Hanon draw is retained as FAIL; no easier composition substituted. Neither whole-clip nor inter-hand/body clearance is certified.',fontsize=10)
    fig.tight_layout(rect=[0,.09,1,.94]);target=out/'fixed_boundary_reference_panel.png'
    if target.exists():raise FileExistsError(target)
    fig.savefig(target,dpi=130);plt.close(fig)

    fig,ax=plt.subplots(1,3,figsize=(13,5),facecolor='#f4f1e9')
    records=left['records']+right['records'];names=['Drill entry40','Drill exit55','Hanon entry30','Hanon exit35']
    v=[r['self_intersections'] for r in records];ax[0].bar(names,v,color=['#477c72','#ad594a','#ad594a','#ad594a']);ax[0].set_title('Both + mixed diagonal skin intersections');ax[0].set_ylabel('Triangle-pair detections (not injury count)')
    v=[r['instrument']['maximum_penetration_mm'] for r in records];ax[1].bar(names,v,color='#ad594a');ax[1].set_title('Instrument maximum vertex penetration');ax[1].set_ylabel('mm')
    r=records[1];d=next(d for d in r['obligations'] if d['role']=='release');ax[2].bar(['Pinned exit55\nreleased note62','Required\nrelease ceiling'],[d['independent_skin_depth'],.1],color=['#ad594a','#477c72']);ax[2].set_title('Released key cannot remain depressed');ax[2].set_ylabel('Normalized hinge travel');ax[2].set_ylim(0,1)
    for a in ax[:2]:a.tick_params(axis='x',labelsize=8,rotation=18)
    fig.suptitle('Fixed-boundary check: reject before starting the solver',fontsize=16)
    fig.tight_layout();target=out/'fixed_boundary_measurements.png'
    if target.exists():raise FileExistsError(target)
    fig.savefig(target,dpi=130);plt.close(fig)
    publish(out/'BOUNDARY_VISUALS.json',dict(schema='boundary-visuals/v1',status='reported',inputs={p.relative_to(ROOT).as_posix():sha(p) for p in paths},outputs=['fixed_boundary_reference_panel.png','fixed_boundary_measurements.png'],scope='Static SOURCE illustrations; not actual-Blender vertex verification, no comfort claim'))
    print('BOUNDARY_PANELS_CREATED')


if __name__=='__main__':main()
