"""Fresh native .7284 Chopin review excerpt; not archive-rescaled footage.
Full original suite score is compiled once, with source holds retained. No
acceptance flags are promoted and no inward-fold pose is substituted as motion.
"""
import json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
from blockout import piano,midi
from lab.native_joint_path_trial import publish,sha
FOLDER=ROOT/'artifacts/realism/chopin_calibrated_excerpt_20261013'
def main():
    FOLDER.mkdir(exist_ok=True);source=ROOT/'examples/piano/knights_suite.mid';notes=midi.read(str(source));start=280.;duration=4.;fps=24
    publish(FOLDER/'PROTOCOL.json',dict(status='reported',source_sha256=sha(source),start_seconds=start,duration_seconds=duration,fps=fps,hand_scale=.7284,score_scope='Full original suite including source held durations; no pedal/sustain substituted for fingers',scope='New 4-second native current-controller review excerpt, not corrected suite or proven naturalness. New static fold NOT integrated.',code_sha256=sha(Path(__file__)),rig_promoted=False))
    t=time.monotonic();score=piano.compile_score(notes,preserve_source_holds=True);plan=piano.prepare_plan(compiled_score=score,fps=fps,start=start,dur=duration,physical_warmup=True);animation=piano.solve_plan(plan)
    animation['review_scope']='Fresh normal-scale Chopin excerpt at original physical source time. Original ownership retained; no source-connected or playing acceptance. Inward-fold/static idle seeds NOT integrated.'
    publish(FOLDER/'excerpt.anim.json',animation);publish(FOLDER/'RESULT.json',dict(status='reported',elapsed_seconds=time.monotonic()-t,animation_sha256=sha(FOLDER/'excerpt.anim.json'),frames=len(animation['frames']),native_qa=animation.get('qa'),performance_accepted=False,rig_promoted=False));print('FRESH_NATIVE_CALIBRATED_CHOPIN_EXCERPT_EMITTED',flush=True)
if __name__=='__main__':main()
