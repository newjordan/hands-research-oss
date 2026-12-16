"""Check production Blender parity for the frozen sampled rendered-pad pilot."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'lab/references/rendered_pad_20261013'
ART = ROOT / 'artifacts/realism/rendered_pad_20261013'
PYTHON = sys.executable


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(argv, log):
    with log.open('x') as stream:
        stream.write(json.dumps({'argv': argv})+'\n'); stream.flush()
        result = subprocess.run(argv, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                                env={**os.environ, 'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'})
    if result.returncode:
        raise RuntimeError(f'Exit {result.returncode}: {log}')


def one(pair):
    case, mode = pair
    source = ART/case['id']/f'{mode}.pilot.anim.json'
    report = ROOT/f"lab/realism_results/rendered_pad_20261013.{case['id']}.json"
    data = json.loads(report.read_text())
    if data['case'] != case or data['performance_accepted']:
        raise ValueError('Expected matching unaccepted sampled pilot')
    indices = ','.join(map(str,case['frames']))
    parity = source.with_name(f'{mode}.pilot.parity.json')
    prefix = f"{case['id']}_{mode}"
    if parity.exists():
        existing=json.loads(parity.read_text())
        if (existing.get('validation')!='complete' or existing.get('passed') is not True
                or Path(existing['source']).resolve()!=source.resolve()
                or [r['frame'] for r in existing['records']]!=case['frames']):
            raise ValueError('Existing production receipt is incomplete or mismatched; do not replace it')
    else:
        command(['blender','-b','--factory-startup','-t','2','-P','lab/skin_parity.py','--',
                 str(source),str(parity),'--frames',indices,'--levels','2'],REF/f'{prefix}_parity.log')
        command([PYTHON,'lab/skin_parity_check.py',str(parity)],REF/f'{prefix}_parity_check.log')
    measurement=json.loads(parity.read_text())
    if not measurement['passed'] or measurement['validation']!='complete' or measurement['hand_scale']!=.7284:
        raise ValueError('Incomplete normal-sized production parity')
    return dict(case=case['id'],mode=mode,animation=str(source.relative_to(ROOT)),animation_sha256=sha(source),
                report=str(report.relative_to(ROOT)),report_sha256=sha(report),
                parity=str(parity.relative_to(ROOT)),parity_sha256=sha(parity),
                max_error_mm=max(r['maximum_error_mm'] for r in measurement['records']),
                frames=case['frames'],performance_accepted=False)


def main():
    manifest=REF/'experiment_v2.json'; exp=json.loads(manifest.read_text())
    selected=sys.argv[1:] or [c['id'] for c in exp['cases']]
    if not set(selected).issubset({c['id'] for c in exp['cases']}):
        raise ValueError('Unknown frozen case')
    jobs=[(c,m) for c in exp['cases'] if c['id'] in selected for m in exp['treatments']]
    with ThreadPoolExecutor(max_workers=3) as pool:
        records=list(pool.map(one,jobs))
    target=REF/('surface_'+('_'.join(selected))+'.json')
    value=dict(schema='rendered-pad-production-parity/v1',status='reported',records=records,
               experiment_sha256=sha(manifest),performance_accepted=False,rig_promoted=False)
    with target.open('x') as f:
        json.dump(value,f,indent=2); f.write('\n')
    print(json.dumps(records,indent=2))


if __name__=='__main__':
    main()
