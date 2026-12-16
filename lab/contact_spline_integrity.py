"""Write an immutable source/run integrity receipt for the local bass experiment."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.contact_spline_trial import FOLDER_OUT,SOURCE,sites,OUT,FOLDER
from lab.native_joint_path_trial import publish,sha

def main():
    protocol=json.loads((FOLDER_OUT/'PROTOCOL.json').read_text())
    pins={SOURCE:protocol['source_sha256']}
    for i in sites():
        file=OUT/'bass_scope/accepted_static.frame.json' if i==67 else FOLDER/f'site{i}.frame.json'
        pins[file]=protocol['seed_sha256'][str(i)]
    rows=[dict(path=str(p.relative_to(ROOT)),expected=h,actual=sha(p),unchanged=sha(p)==h) for p,h in pins.items()]
    if not all(r['unchanged'] for r in rows):raise ValueError('Original source/accepted seeds changed during trial')
    artifacts=sorted(p for p in FOLDER_OUT.rglob('*') if p.is_file() and p.suffix in ('.json','.png','.mp4'))
    result=dict(status='reported',schema='contact-total-source-integrity/v1',inputs=rows,
        artifacts=[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in artifacts],
        current_code={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'blockout/rig/contact_spline.py',ROOT/'lab/contact_spline_trial.py',ROOT/'lab/contact_spline_compare.py',ROOT/'lab/contact_spline_review.py']},
        source_original_clock_anatomy_retained=True,performance_accepted=False,default_changed=False)
    publish(FOLDER_OUT/'SOURCE_INTEGRITY.json',result)
    print('ORIGINAL_INPUTS_UNCHANGED',flush=True)

if __name__=='__main__':main()
