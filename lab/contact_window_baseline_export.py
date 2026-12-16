"""Reconstruct the unchanged hand-path baseline for actual-renderer falsification."""
import argparse
import copy
import json
import os
from pathlib import Path
import sys

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_frame
from lab.contact_feasibility_trial import save,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args();root=args.trial.resolve();out=args.out.resolve()
    manifest=json.loads((root/'manifest.json').read_text())
    source_path=ROOT/manifest['source'];initial_path=ROOT/manifest['initial']
    if sha(source_path)!=manifest['source_sha256'] or sha(initial_path)!=manifest['initial_sha256']:
        raise ValueError('Original baseline source changed')
    initial=json.loads(initial_path.read_text())
    audit=json.loads((root/'baseline_audit.json').read_text())
    rig=HandRig(manifest['side']);frames=[]
    for row in audit['records']:
        index,fraction=row['native_index'],row['fraction']
        frame=copy.deepcopy(initial['frames'][index]) if fraction==0 else interpolate_frame(
            initial['frames'][index],initial['frames'][index+1],fraction,{manifest['side']:rig})
        if abs(row['t']-frame['t'])>1e-10:
            raise ValueError('Original baseline timestamps changed')
        for action in row['actions']:
            frame['keys'][str(action['pitch'])]=action['depth']
        frames.append(frame)
    animation=copy.deepcopy(initial);animation['frames']=sorted(frames,key=lambda f:f['t'])
    animation['fps']=initial['fps']*manifest['substeps']
    animation['contact_window_diagnostic']=dict(identity=audit['identity'],performance_accepted=False,rig_promoted=False)
    out.mkdir(parents=True,exist_ok=False)
    save(out/'diagnostic.anim.json',animation)
    save(out/'manifest.json',dict(**manifest,identity=audit['identity'],
        baseline_input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (root/'manifest.json',root/'baseline_audit.json',Path(__file__))}))
    save(out/'report.json',dict(identity=audit['identity'],baseline_audit=audit,performance_accepted=False,rig_promoted=False))
    print(out/'diagnostic.anim.json')
    for i,f in enumerate(animation['frames']):
        print(i,f['t'])


if __name__=='__main__':
    main()
