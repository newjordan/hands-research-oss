"""Resume-safe immutable evidence pipeline; optimization itself runs separately.
Waits for complete outputs, then invokes unchanged independent surface/action and
Blender geometry audit entrypoints. Failed playing audits are retained as results,
not made green by discarding their exit code. No production-controller changes.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
FOLDER=ROOT/'artifacts/realism/actuation_bracket_20261013'
PYTHON=str(ROOT.parent/'mv_tools/.venv/bin/python')
ENV={**os.environ,'HAND_SCALE':'.7284','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1',
     'MKL_NUM_THREADS':'1','LP_NUM_THREADS':'2','LIBGL_ALWAYS_SOFTWARE':'1','MESA_SHADER_CACHE_DISABLE':'true'}
SOURCE='artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json'


def run(argv,name,allowed=(0,)):
    with (FOLDER/f'{name}.log').open('w') as log:
        result=subprocess.run(argv,cwd=ROOT,env=ENV,stdout=log,stderr=subprocess.STDOUT)
    print(name,'EXIT',result.returncode,flush=True)
    if result.returncode not in allowed:raise RuntimeError(name+': '+str(result.returncode))
    return result.returncode


def main():
    names=['matched_control_v2','right_margin_v2']
    deadline=time.monotonic()+10800
    if (FOLDER/'PIPELINE_FINISHED.json').exists():
        print('ALREADY_MEASURED');return
    while not all((FOLDER/n/'RESULT.json').exists() for n in names):
        if time.monotonic()>deadline:raise TimeoutError('Trial outputs not emitted in 2h')
        time.sleep(20)
    for n in names:
        result=json.loads((FOLDER/n/'RESULT.json').read_text())
        if not result.get('candidate_emitted'):
            raise RuntimeError(n+' kinematic emission refused; no rendering or playing claims')
    # Different result names, never overwrite existing publications.
    children=[]
    for n in names:
        out=FOLDER/n/'INDEPENDENT_AUDIT.json'
        if out.exists():continue
        log=(FOLDER/(n+'_independent.log')).open('w')
        args=[PYTHON,'lab/duty_spline_audit.py',str(FOLDER/n),'--output',out.name,
              '--workers','4','--sample-plan',str(FOLDER/'INDEPENDENT_SAMPLE_PLAN_v2.json')]
        children.append((n,subprocess.Popen(args,cwd=ROOT,env=ENV,stdout=log,stderr=subprocess.STDOUT),log))
    for name,child,log in children:
        code=child.wait();log.close();print(name,'INDEPENDENT_EXIT',code,flush=True)
        if code:raise RuntimeError(name+' audit stopped')
    if not (FOLDER/'display.anim.json').exists():run([PYTHON,'lab/actuation_bracket_review.py','poses'],'display_export')
    if not (FOLDER/'blender_display.json').exists():
        run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1',
             '-P','lab/skin_parity.py','--',str(FOLDER/'display.anim.json'),str(FOLDER/'blender_display.json'),
             '--frames','0,1,2,3,4,5','--levels','2'],'blender_parity_export')
    parity=json.loads((FOLDER/'blender_display.json').read_text())
    if parity.get('validation')!='complete':
        run([PYTHON,'lab/skin_parity_check.py',str(FOLDER/'blender_display.json')],'blender_parity_check')
    exits={}
    for side in ('R','L'):
        out=FOLDER/('ACTUAL_RIGHT_AUDIT.json' if side=='R' else 'ACTUAL_LEFT_AUDIT.json')
        if not out.exists():
            exits[side]=run([PYTHON,'lab/contact_window_rendered_audit.py',str(FOLDER),'--source',SOURCE,
                '--animation',str(FOLDER/'display.anim.json'),'--parity',str(FOLDER/'blender_display.json'),
                '--side',side,'--release-source-ownership','--out',str(out)],'actual_'+side,allowed=(0,2))
    if not (FOLDER/'actual_context.json').exists():
        run([PYTHON,'lab/surface_contact_context.py',str(FOLDER),'--parity','blender_display.json',
             '--output','actual_context.json'],'actual_context')
    if not (FOLDER/'renders/f_00005.png').exists():
        run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1',
            '-P','blockout/blender_piano.py','--',str(FOLDER/'display.anim.json'),str(FOLDER/'renders'),
            '--frames','0,1,2,3,4,5','--res','720x420','--view','handcam','--hand','R',
            '--angle','front3q','--dist','.32'],'matched_render')
    for n in names:
        output=FOLDER/(n+'_BRACKET_DIAGNOSTIC.json')
        if not output.exists():run([PYTHON,'lab/actuation_bracket_diagnostic.py',str(FOLDER/n),str(output)],n+'_bracket_diagnostic')
    if not (FOLDER/'MEASURED_REVIEW.json').exists():
        run([PYTHON,'lab/actuation_bracket_review.py','summary'],'measured_summary')
    if not (FOLDER/'MATCHED_PANEL.png').exists():run([PYTHON,'lab/actuation_bracket_panel.py'],'matched_panel')
    if not (FOLDER/'ROUGH_CUT_DECISION.json').exists() and not (FOLDER/'suite_roughcut_receipt.json').exists():
        run([PYTHON,'lab/actuation_bracket_roughcut.py'],'conditional_roughcut')
    from lab.native_joint_path_trial import publish,sha
    if not (FOLDER/'MEASUREMENT_PIPELINE_READY.json').exists():
        publish(FOLDER/'MEASUREMENT_PIPELINE_READY.json',dict(status='reported',code_sha256=sha(Path(__file__)),
            actual_audit_exit_codes=exits,playing_accepted=False,rig_promoted=False))
    print('MEASUREMENTS_READY; NOT_WHOLE_PERFORMANCE_ACCEPTANCE',exits,flush=True)


if __name__=='__main__':main()
