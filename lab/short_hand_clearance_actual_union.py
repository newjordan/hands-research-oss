"""Reconstruct exact final selected actual-Blender sites before reusing them.

Old actual evidence contributes only where its stored full frame is the SAME
new trajectory at the same original physical time. This is finite-site reuse,
not interpolation, continuous geometry, or another-hand validation.
"""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from blockout.rig.hand import HandRig
from blockout.skin import Skin
from lab.short_hand_clearance_arch import ContactGuardedPath,path_frame,actuate
from lab.short_hand_clearance_merge import equal_frame
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.native_joint_path_trial import publish,sha
from lab.native_joint_path_audit import summarize


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('final_protocol',type=Path)
    p.add_argument('actual_directories',type=Path,nargs='+')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    final=json.loads(args.final_protocol.read_text());base=ROOT/final['directory']
    animation=json.loads((base/'display.anim.json').read_text());view=json.loads((base/'duty_source.anim.json').read_text())
    rigs={s:HandRig(s) for s in 'LR'};path=ContactGuardedPath(rigs['L'],animation['frames'],final['rest_knots'])
    skin=Skin('L',scale=.7284);surface=surface_geometry(skin)[0]
    files=[Path(__file__),args.final_protocol.resolve(),base/'display.anim.json',base/'duty_source.anim.json'];rows=[];excluded=[]
    for directory in args.actual_directories:
        directory=directory.resolve();protocol=json.loads((directory/'PROTOCOL.json').read_text());actual=json.loads((directory/'ACTUAL.json').read_text());emitted=json.loads((directory/'display.anim.json').read_text())
        files.extend([directory/'PROTOCOL.json',directory/'ACTUAL.json',directory/'display.anim.json',directory/'PARITY.json'])
        for relative,digest in actual['input_sha256'].items():
            if sha(ROOT/relative)!=digest:raise ValueError('Actual input mutated: '+relative)
        if protocol['control'] or json.loads((directory/'duty_source.anim.json').read_text())!=view:
            raise ValueError('Original duty/candidate protocol required')
        for r,declared in zip(actual['records'],protocol['records']):
            i,u=declared['segment'],declared['fraction']
            if protocol['global_arches']!=final['global_arches']:
                earliest=min(animation['frames'][g[0]]['t'] for g in protocol['global_arches']+final['global_arches'])
                if r['t']>earliest+1e-12:
                    excluded.append(dict(directory=str(directory.relative_to(ROOT)),t=r['t'],reason='Outside identical prefix support; NOT reused'))
                    continue
            f=path_frame(animation,i,u,rigs,final['arches_mm'][i],minimum_jerk=path,global_arches=final['global_arches'])
            _,action=actuate(animation,f,skin,surface)
            if not equal_frame(f,emitted['frames'][r['frame']]):
                raise ValueError('Actual emitted frame is not the FINAL trajectory at this physical time')
            rows.append(dict(**r,evidence_directory=str(directory.relative_to(ROOT)),independently_reconstructed=True))
    rows.sort(key=lambda r:r['t'])
    if not rows:raise ValueError('No exact final actual sites')
    clear=all(r['selected_sample_clear'] for r in rows)
    report=dict(schema='short-hand-clearance-exact-final-actual-union/v1',status='reported',input_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},
        summary=summarize(rows),records=rows,excluded_sites=excluded,actual_exact_final_selected_sites_clear=clear,
        continuous_time_certified=False,other_hand_and_body_audited=False,exterior_joins_validated=False,
        naturalness_validated=False,performance_accepted=False,rig_promoted=False)
    publish(out,report)
    print(json.dumps(dict(summary=report['summary'],excluded=len(excluded))),flush=True)
    print('FINAL_EXACT_ACTUAL_SELECTED_SITES_PASS; NOT_PERFORMANCE_ACCEPTANCE' if clear else 'FINAL_EXACT_ACTUAL_SELECTED_SITES_FAIL; NOT_PERFORMANCE_ACCEPTANCE',flush=True)
    return clear


if __name__=='__main__':raise SystemExit(0 if main() else 2)
