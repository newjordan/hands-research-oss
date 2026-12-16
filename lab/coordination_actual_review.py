"""Actual Blender + unchanged gates for bounded coordination research proposals."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
PYTHON=str(ROOT.parent/'mv_tools/.venv/bin/python')
SOURCE='artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json'
ENV={**os.environ,'HAND_SCALE':'.7284','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','LP_NUM_THREADS':'2','LIBGL_ALWAYS_SOFTWARE':'1','MESA_SHADER_CACHE_DISABLE':'true'}
def main():
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('--side',choices=['L','R'],required=True);p.add_argument('--frames',required=True);args=p.parse_args();folder=args.folder.resolve();folder.relative_to(ROOT)
    deadline=time.monotonic()+3600
    while not (folder/'RESULT.json').exists():
        if time.monotonic()>deadline:raise TimeoutError('Proposal has not emitted result')
        time.sleep(15)
    def run(argv,name,allowed=(0,)):
        with (folder/(name+'.log')).open('w') as f:r=subprocess.run(argv,cwd=ROOT,env=ENV,stdout=f,stderr=subprocess.STDOUT)
        if r.returncode not in allowed:raise RuntimeError(name+' exit '+str(r.returncode))
        print(name,r.returncode,flush=True);return r.returncode
    animation=folder/'display.anim.json';parity=folder/'ACTUAL_PARITY.json';frames=args.frames
    if not parity.exists():run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1','-P','lab/skin_parity.py','--',str(animation),str(parity),'--frames',frames,'--levels','2'],'actual_export')
    if json.loads(parity.read_text()).get('validation')!='complete':run([PYTHON,'lab/skin_parity_check.py',str(parity)],'parity_check')
    actual=folder/('ACTUAL_'+args.side+'.json')
    code=None
    if not actual.exists():code=run([PYTHON,'lab/contact_window_rendered_audit.py',str(folder),'--source',SOURCE,'--animation',str(animation),'--parity',str(parity),'--side',args.side,'--release-source-ownership','--out',str(actual)],'actual_action',(0,2))
    if not (folder/'CONTEXT.json').exists():run([PYTHON,'lab/surface_contact_context.py',str(folder),'--frames',frames,'--parity',parity.name,'--output','CONTEXT.json'],'two_hand_context')
    if not (folder/'renders'/('f_'+f'{int(frames.split(",")[-1]):05d}'+'.png')).exists():run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1','-P','blockout/blender_piano.py','--',str(animation),str(folder/'renders'),'--frames',frames,'--res','960x600','--view','handcam','--hand',args.side,'--angle','front3q','--dist',str(.32*65/30),'--lens','65','--hide','body,case'],'render')
    a=json.loads(actual.read_text());c=json.loads((folder/'CONTEXT.json').read_text())
    publish(folder/'ACTUAL_REVIEW.json',dict(status='reported',actual_playing_audit_exit=code,scope='Declared actual Blender selected samples; no source joins, continuous clearance or naturalness acceptance',records=a['records'],context=c['records'],input_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in (animation,parity,actual,folder/'CONTEXT.json',Path(__file__))},rig_promoted=False,performance_accepted=False))
    print('ACTUAL_COORDINATION_REVIEW_READY',flush=True)
if __name__=='__main__':main()
