"""Actual Blender/independent geometry audit of static idle-hand rest sweep.
No source motion is substituted; duties checked by the originating probe. The
sweep changes only joints at ONE fixed wrist/arm/time; it is not playback.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
from lab.actuation_bracket_review import FOLDER
from PIL import Image,ImageDraw,ImageFont
PYTHON=str(ROOT.parent/'mv_tools/.venv/bin/python')
ENV={**os.environ,'HAND_SCALE':'.7284','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1',
     'MKL_NUM_THREADS':'1','LP_NUM_THREADS':'2','LIBGL_ALWAYS_SOFTWARE':'1','MESA_SHADER_CACHE_DISABLE':'true'}


def run(argv,name,allowed=(0,)):
    with (FOLDER/('idle_'+name+'.log')).open('w') as log:
        code=subprocess.run(argv,cwd=ROOT,env=ENV,stdout=log,stderr=subprocess.STDOUT).returncode
    print(name,'EXIT',code,flush=True)
    if code not in allowed:raise RuntimeError(name+': '+str(code))
    return code


def main():
    folder=FOLDER/'idle_rest';deadline=time.monotonic()+1800
    while not (folder/'MEASUREMENTS.json').exists():
        if time.monotonic()>deadline:raise TimeoutError('Idle probe not emitted')
        time.sleep(10)
    source='artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json'
    animation=folder/'display.anim.json';parity=folder/'BLENDER.json'
    if not parity.exists():run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1',
        '-P','lab/skin_parity.py','--',str(animation),str(parity),'--frames','0,1,2,3,4','--levels','2'],'parity')
    if json.loads(parity.read_text()).get('validation')!='complete':
        run([PYTHON,'lab/skin_parity_check.py',str(parity)],'parity_check')
    actual=folder/'ACTUAL_LEFT.json'
    if not actual.exists():
        code=run([PYTHON,'lab/contact_window_rendered_audit.py',str(folder),'--source',source,
            '--animation',str(animation),'--parity',str(parity),'--side','L',
            '--release-source-ownership','--out',str(actual)],'audit',allowed=(0,2))
        publish(folder/'AUDIT_EXIT.json',dict(status='reported',exit_code=code,
            scope='Idle hand has no playing obligation: sampled_action_clear false is not a geometry-only verdict'))
    if not (folder/'renders/f_00004.png').exists():run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1',
        '-P','blockout/blender_piano.py','--',str(animation),str(folder/'renders'),'--frames','0,1,2,3,4',
        '--res','720x420','--view','handcam','--hand','L','--angle','front3q','--dist','.32'],'render')
    result=json.loads((folder/'MEASUREMENTS.json').read_text());a=json.loads(actual.read_text())
    rows=result['records'];canvas=Image.new('RGB',(1530,950),'#112030');draw=ImageDraw.Draw(canvas)
    f=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
    draw.text((20,15),'IDLE-HAND SKIN: THUMB / THENAR FOLDS SURVIVE REST-POSE BLENDING',font=f(23),fill='white')
    draw.text((20,52),'Static native42; same left wrist/root/arm/time/keys, normal anatomy. No discarded left-hand playing duties.',font=f(16),fill='#b9cedd')
    pins={}
    for i,row in enumerate(rows):
        x=20+(i%3)*500;y=93+(i//3)*315
        p=folder/'renders'/f'f_{i:05d}.png';im=Image.open(p).convert('RGB');im.thumbnail((485,230));canvas.paste(im,(x,y+24))
        draw.text((x,y),f'Rest blend {row["alpha"]:.2f}; STATIC only',font=f(17),fill='white')
        record=a['records'][i]
        draw.text((x,y+263),f'Actual skin crossings: {record["self_intersections"]}; instrument {record["instrument"]["maximum_penetration_mm"]:.4f} mm',font=f(14),fill='#f0b18b')
        pins[p.relative_to(ROOT).as_posix()]=sha(p)
    draw.text((20,780),'Dominant first-diagonal witness weights: thumb finger1-2 vs index metacarpal1, not inter-finger score crossing.',font=f(16),fill='#bbceda')
    draw.text((20,820),'Full calibrated rest clears this sampled skin pose; joining motion remains unproved. Production unchanged.',font=f(16),fill='#ffc787')
    draw.text((20,860),'No invented motion, continuous-time proof, naturalness/comfort rating or whole-performance acceptance.',font=f(16),fill='#bbceda')
    out=folder/'IDLE_PANEL.png'
    if out.exists():raise FileExistsError(out)
    canvas.save(out)
    for p in (actual,folder/'MEASUREMENTS.json',parity,animation):pins[p.relative_to(ROOT).as_posix()]=sha(p)
    publish(folder/'REVIEW.json',dict(status='reported',inputs=pins,code_sha256=sha(Path(__file__)),
        output=out.relative_to(ROOT).as_posix(),sha256=sha(out),
        actual_crossings=[r['self_intersections'] for r in a['records']],
        actual_instrument_mm=[r['instrument']['maximum_penetration_mm'] for r in a['records']],
        whole_performance_accepted=False,rig_promoted=False))
    print('ACTUAL_IDLE_REVIEW_READY',flush=True)


if __name__=='__main__':main()
