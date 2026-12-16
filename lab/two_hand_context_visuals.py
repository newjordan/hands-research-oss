"""Static actual-size rig/reference panel and source-derived measurement schematic."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'artifacts/realism/two_hand_context_20261013'
REF=ROOT/'lab/references/hand_style_20261012'
FONTP=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')

def font(n):return ImageFont.truetype(str(FONTP),n)
def text(d,xy,t,size=23,color='#ecf1f4'):d.text(xy,t,font=font(size),fill=color)
def fit(p,size):
    im=Image.open(p).convert('RGB');im.thumbnail(size,Image.Resampling.LANCZOS);return im

def main():
    actual=json.loads((ART/'abduction_actual_action.json').read_text())
    baseline=json.loads((ART/'measurements.json').read_text())
    sweep=json.loads((ART/'abduction_measurements.json').read_text())
    board=Image.new('RGB',(1800,1550),'#18212b');d=ImageDraw.Draw(board)
    text(d,(28,22),'NORMAL-SIZE RIG | LEFT IDLE-FINGER CLEARANCE, NOT PLAYING ACCEPTANCE',30)
    text(d,(28,70),'Retained Clementi challenge30. Middle abduction +2 degrees; wrist/held thumb exact. Right hand edge visible.',22)
    text(d,(30,117),'CONTROL: ORIGINAL NATIVE POSE',23)
    text(d,(690,117),'ONE-DOF CANDIDATE: SAME CAMERA / SIZE',23)
    text(d,(1340,117),'HANDBOOK PHOTO CROP: FIG.3',21)
    for j,index in enumerate([30,42,54]):
        y=160+j*315
        for folder,x in [('before_left_fixed',25),('after_left_fixed',680)]:
            im=fit(ART/folder/f'f_{index:05d}.png',(635,260));board.paste(im,(x,y))
        control=next(r for r in baseline['actual_native_folds']if r['side']=='L'and r['frame']==index)
        after=next(r for r in actual['records']if r['frame']==index)
        text(d,(30,y+270),f"f{index} | mixed-face crossings {control['unexpected_maximum']}",21)
        text(d,(685,y+270),f"f{index} | crossings {after['self_intersections']} | penetration {after['instrument']['maximum_penetration_mm']:.3f} mm",21)
    source_page=Image.open(REF/'pages/p16-016.png').convert('RGB')
    photo=source_page.crop((90,320,1175,925));photo.thumbnail((430,300),Image.Resampling.LANCZOS)
    board.paste(photo,(1340,160))
    text(d,(1340,458),'Bree, Groundwork (1905)',21)
    text(d,(1340,493),'Print p.4 / PDF p.16 / Fig.3',20)
    text(d,(1340,529),'Still photo: rounded hand.',20)
    text(d,(1340,565),'Prose (not motion capture):',20)
    text(d,(1340,601),'slow wrist movement, fingertips',20)
    text(d,(1340,637),'retain position. Not tested here.',20)
    page=fit(REF/'pages/p16-016.png',(250,350));board.paste(page,(1420,704))
    text(d,(1340,1067),'Full page: context only',19)
    text(d,(28,1121),'THE CLEARANCE REPAIR DOES NOT RESTORE KEY ACTUATION',28,'#ffc7a3')
    text(d,(28,1166),'At f54, the original held left thumb still derives C48 key depth 0.000 (required >=0.900).',23)
    text(d,(28,1202),'Its complete distal-skin vertex y range is -27.770 to -4.196 mm; the key begins at y=0 mm.',23)
    text(d,(28,1242),'This is a finite-key reach failure, not something a lower collision tolerance or a prettier render can cure.',22)
    text(d,(28,1305),'Do not freeze all inactive fingers or reset every joint to rest: the latter introduced up to 8.977 mm penetration.',22)
    text(d,(28,1350),'New frame interpolation reconstructs BOTH hands, exact native endpoints and matched hand/body elbows.',22)
    text(d,(28,1410),'Image zoom is diagnostic only: before/after share identical fixed camera, crop and .7284 hand scale.',22)
    text(d,(28,1450),'Historic handbook task structure is not clinical advice or measured comfort / force ground truth.',22)
    board.save(ART/'idle_clearance_reference_panel_v2.png')
    # Three-camera-independent measurement panels; no pass color for performance.
    fig,axes=plt.subplots(1,3,figsize=(15,4.8),layout='constrained')
    x=np.arange(3);axes[0].bar(x-.17,[next(r for r in baseline['actual_native_folds']if r['side']=='L'and r['frame']==i)['unexpected_maximum']for i in [30,42,54]],.34,label='Native actual Blender')
    axes[0].bar(x+.17,[r['self_intersections']for r in actual['records']],.34,label='+2 deg actual Blender')
    axes[0].set_xticks(x,['f30','f42','f54']);axes[0].set_ylabel('Unexpected triangle crossing pairs (mixed)');axes[0].legend(fontsize=8);axes[0].set_title('LEFT static skin clearance')
    rows=baseline['clementi_interpolation']['records'];xx=np.arange(len(rows))
    axes[1].bar(xx,[r['hands']['L']['legacy_elbow_body_mismatch_mm']for r in rows],label='Legacy selected-hand interpolation')
    axes[1].plot(xx,[r['hands']['L']['complete_elbow_body_mismatch_mm']for r in rows],'o-',label='Complete-frame candidate')
    axes[1].set_xticks(xx,[str(r['interval'][0])for r in rows]);axes[1].set_xlabel('Left midpoint interval index');axes[1].set_ylabel('Hand/body elbow discrepancy (mm)');axes[1].legend(fontsize=7);axes[1].set_title('Both-hand context fixed, not C2')
    raw=json.loads((ART/'relaxation_measurements.json').read_text())['records'];axes[2].bar(np.arange(6),[r['instrument']['maximum_penetration_mm']for r in raw],color='#bc6657')
    axes[2].set_xticks(np.arange(6),[f"{r['side']}{r['frame']}"for r in raw]);axes[2].set_ylabel('Maximum piano penetration (mm)');axes[2].set_title('Rejected unconstrained rest reset')
    fig.suptitle('Fixed normal anatomy; source key holds retained and still failing',fontsize=13)
    fig.savefig(ART/'idle_clearance_measurements.png',dpi=150);plt.close(fig)
    # Engineering schematic of independent problems, explicitly not an anatomical photo.
    fig,ax=plt.subplots(figsize=(12,5.7));ax.axis('off');ax.set(xlim=(0,12),ylim=(0,5.7))
    boxes=[(.3,3.6,'LEFT IDLE INDEX / MIDDLE\nsmall lateral separation\n+2 deg, held digit unchanged','#acd9ce'),
           (4.3,3.6,'RIGHT FOLDED MIDDLE\n90 deg MCP / 100 deg PIP at f42\nwithin-digit / palm skin fold','#efb5a4'),
           (8.3,3.6,'LEFT HELD THUMB\nall distal skin before key front\ny <= -4.196 mm at f54','#ebcc8d')]
    for x,y,t,c in boxes:ax.text(x,y,t,ha='left',va='center',fontsize=11,bbox=dict(boxstyle='round,pad=.65',facecolor=c,edgecolor='none'))
    ax.annotate('Actual skin audits: finger order / folds / complete piano solids',(1,1.85),fontsize=14)
    ax.annotate('Original source duties: held >= .90 depth / released <= .10 / finite exposed support',(1,1.1),fontsize=12)
    ax.annotate('Transport: complete BOTH hands, then jointly solve motion + support + clearance',(1,.35),fontsize=13)
    for x in [1.5,5.5,9.5]:ax.annotate('',(x,2.25),(x,2.95),arrowprops=dict(arrowstyle='->',lw=1.7))
    fig.suptitle('Diagnosis schematic: three different mechanical problems; one generic smoother is insufficient',fontsize=13)
    fig.savefig(ART/'native_failure_schematic.png',dpi=150,bbox_inches='tight');plt.close(fig)
    manifest=dict(status='reported',caption='Matched fixed-camera normal-size statics, not a trajectory',
        sources={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()for p in [Path(__file__),REF/'pages/p16-016.png',ART/'abduction_actual_action.json',ART/'measurements.json',ART/'abduction_measurements.json',ART/'relaxation_measurements.json']},
        handbook_source='https://archive.org/details/cu31924021744275',print_page=4,pdf_page=16,figure=3,
        clinical_comfort_validated=False,performance_accepted=False,rig_promoted=False)
    (ART/'visual_manifest_v2.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(ART/'idle_clearance_reference_panel_v2.png')

if __name__=='__main__':main()
