"""Matched dense whole-skin hold audit of the accepted linear bass reference."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.contact_spline_trial import FOLDER_OUT,SOURCE,seeds,sites,bass_path,paired_evaluate
from lab.native_joint_path_trial import publish,sha
from concurrent.futures import ProcessPoolExecutor
import multiprocessing

STATE=None

def evaluate(task):
    source,restored=STATE
    i,u,t=task
    _,record=paired_evaluate(source,bass_path(source,restored,t),'L')
    print('LINEAR_BASELINE',i,u,record['geometric_and_duty_pass'],flush=True)
    return dict(site=i,fraction=u,t=t,**record)

def main():
    global STATE
    source=json.loads(SOURCE.read_text());STATE=(source,seeds(source))
    tasks=[(i,u,float(source['frames'][i]['t'])+u/24.) for i in sites()
           for u in ((0.,.125,.25,.375,.5,.625,.75,.875) if i<70 else (0.,))]
    with ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('fork')) as pool:
        records=list(pool.map(evaluate,tasks))
    report=dict(status='reported',schema='linear-bass-matched-audit/v1',
        source_sha256=sha(SOURCE),code_sha256=sha(Path(__file__)),sites=len(records),
        geometry_and_duty_passes=sum(r['geometric_and_duty_pass'] for r in records),
        maximum_penetration_mm=max(r['instrument']['maximum_penetration_mm'] for r in records),
        maximum_self_intersections=max(r['self_intersections'] for r in records),
        records=records,performance_accepted=False,continuous_clearance_certified=False)
    publish(FOLDER_OUT/'LINEAR_BASELINE_AUDIT.json',report)
    print('LINEAR_REFERENCE',report['geometry_and_duty_passes'],report['sites'],flush=True)

if __name__=='__main__':main()
