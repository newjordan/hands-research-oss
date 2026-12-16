"""Audit actual Blender endpoint of thumb-only idle rest intervention."""
import json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.actuation_bracket_review import FOLDER
from lab.native_joint_path_trial import publish,sha
PYTHON=str(ROOT.parent/'mv_tools/.venv/bin/python')
ENV={**os.environ,'HAND_SCALE':'.7284','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','LP_NUM_THREADS':'2','LIBGL_ALWAYS_SOFTWARE':'1','MESA_SHADER_CACHE_DISABLE':'true'}

def run(argv,name,allowed=(0,)):
    with (FOLDER/('thumb_'+name+'.log')).open('w') as f:r=subprocess.run(argv,cwd=ROOT,env=ENV,stdout=f,stderr=subprocess.STDOUT)
    if r.returncode not in allowed:raise RuntimeError(name+': '+str(r.returncode))
    return r.returncode

def main():
    folder=FOLDER/'idle_thumb';deadline=time.monotonic()+1800
    while not (folder/'MEASUREMENTS.json').exists():
        if time.monotonic()>deadline:raise TimeoutError('Thumb trial unavailable')
        time.sleep(10)
    parity=folder/'BLENDER.json';animation=folder/'display.anim.json'
    run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1','-P','lab/skin_parity.py','--',str(animation),str(parity),'--frames','0,3','--levels','2'],'parity')
    run([PYTHON,'lab/skin_parity_check.py',str(parity)],'parity_check')
    actual=folder/'ACTUAL_LEFT.json'
    code=run([PYTHON,'lab/contact_window_rendered_audit.py',str(folder),'--source','artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json','--animation',str(animation),'--parity',str(parity),'--side','L','--release-source-ownership','--out',str(actual)],'audit',(0,2))
    a=json.loads(actual.read_text());m=json.loads((folder/'MEASUREMENTS.json').read_text())
    report=dict(status='reported',scope='Thumb-only static calibrated rest; four nonthumb joint vectors unchanged; no connected motion claim',cpu_crossings=[r['maximum_both_mixed_intersections'] for r in m['records']],actual_endpoints=[dict(frame=r['frame'],crossings=r['self_intersections'],penetration_mm=r['instrument']['maximum_penetration_mm']) for r in a['records']],playing_audit_exit=code,rig_promoted=False,input_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in (actual,folder/'MEASUREMENTS.json',parity,Path(__file__))})
    publish(folder/'FOLLOWUP.json',report);print(json.dumps(report),flush=True)

if __name__=='__main__':main()
