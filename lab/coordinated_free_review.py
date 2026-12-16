"""Actual Blender mini-viz of independently audited serialized joint paths."""
import argparse,copy,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.coordinated_free_trial import OUT
from lab.coordinated_free_audit import initialize,frame
from lab.free_thumb_transfer import SOURCE
from lab.free_thumb_review import camera,render
from lab.native_joint_path_trial import publish,sha
from PIL import Image,ImageDraw,ImageFont
ENV={**os.environ,'HAND_SCALE':'.7284','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','LP_NUM_THREADS':'2','LIBGL_ALWAYS_SOFTWARE':'1'}
PYTHON=str(ROOT.parent/'mv_tools/.venv/bin/python')

def run(argv,log,allowed=(0,)):
    with log.open('w') as f:r=subprocess.run(argv,cwd=ROOT,env=ENV,stdout=f,stderr=subprocess.STDOUT)
    if r.returncode not in allowed:raise RuntimeError(str(argv)+' exit '+str(r.returncode))
    return r.returncode

def actual():
    source=json.loads(SOURCE.read_text());audit=json.loads((OUT/'AUDIT.json').read_text())
    descriptors={k:json.loads((OUT/k/'PATH.json').read_text()) for k in ('thumb','coordinated')}
    initialize(source,descriptors)
    # Declared before independent geometry; early obstruction, middle, exit-ramp.
    sites=[64.,67.,71.5];mapping=[];a=copy.deepcopy(source);a.pop('qa',None);a['frames']=[]
    for site in sites:
        for kind in ('source','thumb','coordinated'):
            mapping.append(dict(treatment=kind,site=site))
            a['frames'].append(frame(kind,site))
    folder=OUT/'review';folder.mkdir(exist_ok=True)
    animation=folder/'display.anim.json';publish(animation,camera(a,[-.18,.035,.035],.88,65))
    publish(folder/'DISPLAY_MAP.json',mapping)
    parity=folder/'PARITY.json'
    run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1','-P','lab/skin_parity.py','--',str(animation),str(parity),'--frames','0,1,2,3,4,5,6,7,8','--levels','2'],folder/'EXPORT.log')
    run([PYTHON,'lab/skin_parity_check.py',str(parity)],folder/'PARITY_CHECK.log')
    result=folder/'ACTUAL.json'
    code=run([PYTHON,'lab/contact_window_rendered_audit.py',str(folder),'--source',str(SOURCE),'--animation',str(animation),'--parity',str(parity),'--side','L','--release-source-ownership','--out',str(result)],folder/'ACTUAL.log',(0,2))
    run([PYTHON,'lab/surface_contact_context.py',str(folder),'--frames','0,1,2,3,4,5,6,7,8','--parity','PARITY.json','--output','CONTEXT.json'],folder/'CONTEXT.log')
    publish(folder/'ACTUAL_RECEIPT.json',dict(status='reported',audit_exit=code,input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (SOURCE,OUT/'AUDIT.json',animation,parity,result,folder/'CONTEXT.json')},performance_accepted=False,scope='Nine actual full-skin Blender stills and two-hand context; not continuous clearance or naturalness.'))
    render(animation,folder/'renders',list(range(9)),'760x460')
    rows=json.loads(result.read_text())['records']
    p=Image.new('RGB',(2280,1810),'#111b26');d=ImageDraw.Draw(p)
    font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';big=ImageFont.truetype(font,37);mid=ImageFont.truetype(font,25);small=ImageFont.truetype(font,22)
    d.text((24,18),'COORDINATED FREE DIGITS: THUMB + MIDDLE, NOT MORE WRIST ROLL',font=big,fill='white')
    d.text((24,70),'Actual Blender | calibrated .7284 hands | matched 65 mm lens | held little finger / wrist / keys unchanged',font=mid,fill='#b9d0e2')
    for k,text in enumerate(['Original saved replay','Thumb-only C2 ablation','Thumb + middle C2 evaluator']):d.text((k*760+16,114),text,font=mid,fill='white')
    for i,r in enumerate(rows):
        x=i%3*760;y=155+i//3*520;p.paste(Image.open(folder/'renders'/f'f_{i:05d}.png').convert('RGB'),(x,y))
        d.text((x+12,y+462),f"Source {280+r['t']:.4f}s | crossings {r['self_intersections']}",font=small,fill='#ffd09d')
        d.text((x+12,y+490),f"Key penetration {r['instrument']['maximum_penetration_mm']:.3f} mm | bass hold FAIL",font=small,fill='#ffd09d')
    d.text((24,1728),'Joint C2 is evaluated from serialized coefficients, not inferred from a sampled pulse. Dense no-regression decides promotion.',font=small,fill='#b9d0e2')
    d.text((24,1762),'No human comfort or full-performance acceptance. Original bass command/contact defect and source endpoint defects remain.',font=small,fill='#ffd09d')
    image=folder/'MINI_VIZ.png'
    if image.exists():raise FileExistsError(image)
    p.save(image);publish(folder/'VIZ_RECEIPT.json',dict(status='reported',image_sha256=sha(image),actual_sha256=sha(result),camera_sha256=sha(animation),performance_accepted=False))
    # Dense chart: fixed local comparisons expose regressions hidden by maxima.
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,figsize=(13,7),sharex=True);colors={'source':'#a6b5c8','thumb':'#e8a956','coordinated':'#51cfad'}
    for kind in colors:
        rs=[r for r in audit['records'] if r['treatment']==kind]
        x=[280+r['time'] for r in rs]
        axes[0].plot(x,[r['self_intersections'] for r in rs],color=colors[kind],label=kind)
        axes[1].plot(x,[r['instrument']['maximum_penetration_mm'] for r in rs],color=colors[kind],label=kind)
    axes[0].set_ylabel('Full-surface crossings');axes[1].set_ylabel('Instrument penetration (mm)');axes[1].set_xlabel('Original suite source seconds')
    for ax in axes:ax.grid(alpha=.25);ax.legend()
    fig.suptitle('57 paired serialized-evaluator samples: clipping, key clearance and failed original bass contact')
    fig.tight_layout();chart=folder/'DENSE.png';fig.savefig(chart,dpi=150);plt.close(fig)
    print('COORDINATED_ACTUAL_MINIVIZ_READY; PERFORMANCE_NOT_ACCEPTED',flush=True)

if __name__=='__main__':actual()
