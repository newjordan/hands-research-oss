"""Verify union of identical analytic-trajectory pieces, never interpolate them.

Copies with a different broad-arch interval may contribute only before its
support starts. Every admitted emitted frame must independently reconstruct
the FINAL path. This is a finite site union, not a continuous trajectory proof.
"""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.skin import Skin
from lab.short_hand_clearance_arch import ContactGuardedPath,path_frame,actuate
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.native_joint_path_trial import publish,sha
from lab.native_joint_path_audit import summarize


def equal_frame(a,b):
    if type(a)!=type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(equal_frame(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(equal_frame(x,y) for x,y in zip(a,b))
    if isinstance(a,(int,float)) and not isinstance(a,bool):
        return bool(np.isfinite(a) and np.isfinite(b) and abs(a-b)<=1e-11)
    return a==b


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('final_protocol',type=Path,help='Final reference PROTOCOL.json')
    p.add_argument('pieces',type=Path,nargs='+')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();out=args.out.resolve()
    if out.exists():raise FileExistsError(out)
    final=json.loads(args.final_protocol.read_text())
    source_dir=ROOT/final['directory'];animation_path=source_dir/'display.anim.json'
    animation=json.loads(animation_path.read_text());view=json.loads((source_dir/'duty_source.anim.json').read_text())
    rigs={s:HandRig(s) for s in 'LR'};path=ContactGuardedPath(rigs['L'],animation['frames'],final['rest_knots'])
    skin=Skin('L',scale=.7284);surface=surface_geometry(skin)[0]
    inputs=[Path(__file__),args.final_protocol.resolve(),animation_path,source_dir/'duty_source.anim.json']
    unique={};piece_reports=[];times=np.asarray([f['t'] for f in animation['frames']])
    for piece in args.pieces:
        piece=piece.resolve();protocol_path=piece/'PROTOCOL.json';result_path=piece/'RESULT.json';frames_path=piece/'sampled.anim.json'
        inputs.extend([protocol_path,result_path,frames_path]);protocol=json.loads(protocol_path.read_text());result=json.loads(result_path.read_text());emitted=json.loads(frames_path.read_text())
        if result['protocol_sha256']!=sha(protocol_path):raise ValueError('Result does not bind immutable protocol')
        if protocol['directory']!=final['directory'] or json.loads((piece/'duty_source.anim.json').read_text())!=view:
            raise ValueError('All pieces must use exact candidate and original duties')
        if protocol['rest_knots']!=final['rest_knots'] or protocol['arches_mm']!=final['arches_mm'] or not protocol['minimum_jerk'] or protocol['smooth'] is not True or protocol['substeps']!=8:
            raise ValueError('Exact shared-tangent, local-arch and eighth-grid recipe required')
        if len(result['records'])!=len(emitted['frames']):raise ValueError('Row/emitted-frame count mismatch')
        accepted_rows=0
        for row,frame in zip(result['records'],emitted['frames']):
            i,u=row['segment'],row['fraction']
            if protocol.get('global_arches',[])!=final['global_arches']:
                # It is valid to reuse an identical prefix, NEVER a changed
                # branch. Filtering is by declared support, not gate outcome.
                supports=protocol.get('global_arches',[])+final['global_arches']
                earliest=min(times[g[0]] for g in supports)
                if row['t']>earliest+1e-12:continue
            reconstructed=path_frame(animation,i,u,rigs,final['arches_mm'][i],minimum_jerk=path,global_arches=final['global_arches'])
            vertices,command=actuate(animation,reconstructed,skin,surface)
            if not equal_frame(reconstructed,frame) or abs(row['t']-frame['t'])>1e-12:
                raise ValueError(f'Piece not the exact FINAL path: {piece.name} {i}+{u}')
            if not equal_frame(command,row['action']):raise ValueError('Stored key action does not independently reconstruct')
            key=round(float(row['t']),12)
            if key in unique:
                old=unique[key]
                if old['geometry_clear']!=row['geometry_clear'] or old['obligations']!=row['obligations']:
                    raise ValueError('Duplicate site geometry/duty disagreement')
            else:unique[key]=row
            accepted_rows+=1
        piece_reports.append(dict(piece=str(piece.relative_to(ROOT)),samples=len(result['records']),accepted_final_path_rows=accepted_rows,motion=result['motion'],
                                  piece_pass=result['sampled_left_geometry_and_duties_clear']))
    rows=[unique[k] for k in sorted(unique)]
    expected={round(a['t']+(b['t']-a['t'])*float(u),12) for a,b in zip(animation['frames'],animation['frames'][1:]) for u in np.linspace(0,1,9)}
    if not expected.issubset(unique.keys()):raise ValueError('Final native eighth-grid incomplete')
    clear=all(r['geometry_clear'] and r['front_region_contacts_clear'] and all(d['fulfilled'] for d in r['obligations'])
              and r['sampled_arm_reach_clear'] for r in rows) and all(p['piece_pass'] for p in piece_reports)
    report=dict(schema='short-hand-clearance-merged-final-sites/v1',status='reported',input_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},
        independently_reconstructed_final_frames=len(rows),native_eighth_grid_sites=len(expected),summary=summarize(rows),records=rows,pieces=piece_reports,
        finite_sampled_left_pass=clear,continuous_time_certified=False,exterior_joins_validated=False,
        other_hand_and_body_audited=False,naturalness_validated=False,performance_accepted=False,rig_promoted=False)
    publish(out,report)
    print(json.dumps(dict(summary=report['summary'],reconstructed_frames=len(rows),eighth_grid_sites=len(expected))),flush=True)
    print('FINAL_LEFT_FINITE_SAMPLED_PASS; NOT_PERFORMANCE_ACCEPTANCE' if clear else 'FINAL_LEFT_FINITE_SAMPLED_FAIL; NOT_PERFORMANCE_ACCEPTANCE',flush=True)
    return clear


if __name__=='__main__':raise SystemExit(0 if main() else 2)
