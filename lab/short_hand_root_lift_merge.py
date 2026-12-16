"""Merge NON-overlapping root-lift audit shards against exact fitted frames.

A mismatch/stale source is a hard rejection, not a reported clear pose.
"""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.pose_io import require_current_hand_model
from blockout.skin import Skin
from lab.short_hand_root_lift import lifted_frame,polynomial_metrics
from lab.short_hand_clearance_arch import ContactGuardedPath,actuate
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_release_event_trial import rates
from lab.native_joint_path_audit import summarize
from lab.native_joint_path_trial import publish,sha


def merge(fit_file, directories, out):
    if out.exists():raise FileExistsError(out)
    fit=json.loads(fit_file.read_text());source=ROOT/fit['directory']
    a=json.loads((source/'display.anim.json').read_text());view=json.loads((source/'duty_source.anim.json').read_text())
    require_current_hand_model(a);require_current_hand_model(view)
    coefficients=np.asarray(fit['coefficients_m']);rigs={s:HandRig(s) for s in 'LR'}
    path=ContactGuardedPath(rigs['L'],a['frames'],fit['rest_knots'])
    metrics=polynomial_metrics(path,coefficients)
    if metrics!=fit['candidate_metrics']:raise ValueError('Stale analytic metrics')
    skin=Skin('L',scale=.7284);surface=surface_geometry(skin)[0]
    records={};frames={};inputs=[Path(__file__),fit_file]
    for directory in directories:
        result_path=directory/'RESULT.json';shard_fit_path=directory/'FIT.json';animation_path=directory/'display.anim.json'
        result=json.loads(result_path.read_text());shard_fit=json.loads(shard_fit_path.read_text());display=json.loads(animation_path.read_text())
        if result['fit_sha256']!=sha(shard_fit_path):raise ValueError('Changed shard fit')
        if shard_fit!=fit:raise ValueError('Different source/coefficients between shards')
        for relative,digest in fit['input_sha256'].items():
            if sha(ROOT/relative)!=digest:raise ValueError('Changed source: '+relative)
        if result['sampled_left_pass'] is not True:raise ValueError('Rejected shard')
        if len(result['audit_site_indices'])!=len(result['records']) or len(result['records'])!=len(display['frames']):raise ValueError('Shard length mismatch')
        for idx,r,frame in zip(result['audit_site_indices'],result['records'],display['frames']):
            if idx in records:raise ValueError('Repeated costly audit site')
            i,u=fit['envelope_sites'][idx]
            if (r['segment'],r['fraction'])!=(i,u):raise ValueError('Different physical-time site')
            expected=lifted_frame(a,i,u,rigs,path,coefficients)
            _,command=actuate(a,expected,skin,surface)
            if frame!=expected or r['action']!=command or r['t']!=expected['t']:raise ValueError('Stale/relabeled pose or key scene')
            if not r['selected_sample_clear'] or not r['geometry_clear']:raise ValueError('Rejected site')
            if any(not d['fulfilled'] for d in r['obligations']):raise ValueError('Unfulfilled source duty')
            if r['arm_length_error_mm']>=.01:raise ValueError('Arm-length mismatch')
            records[idx]=r;frames[idx]=frame
        inputs.extend([result_path,shard_fit_path,animation_path])
    if sorted(records)!=list(range(len(fit['envelope_sites']))):raise ValueError('Missing finite audit sites')
    rows=[records[i] for i in sorted(records)];all_frames=[frames[i] for i in sorted(frames)]
    clock_rates=[rates(f,g,'L',rigs['L']) for f,g in zip(all_frames,all_frames[1:])]
    if not all(r['clear'] for r in clock_rates) or metrics['wrist_peak_m_s']>.8:raise ValueError('Rate gate failed')
    result=dict(schema='short-hand-root-lift-merged-cpu/v1',status='reported',
        input_sha256={str(p.resolve().relative_to(ROOT)):sha(p) for p in inputs},
        exact_pose_and_key_scene_reconstructed=True,nonoverlapping_sites=True,
        records=rows,summary=summarize(rows),sampled_rates=clock_rates,analytic_metrics=metrics,
        finite_sampled_left_pass=True,actual_blender_audited=False,continuous_time_certified=False,
        external_joins_validated=False,other_hand_body_interhand_audited=False,
        naturalness_validated=False,performance_accepted=False,rig_promoted=False)
    out.mkdir(parents=True,exist_ok=False);publish(out/'MERGED_CPU.json',result)
    display=dict(a);display['frames']=all_frames;display.update(diagnostic_only=True,performance_accepted=False)
    publish(out/'display.anim.json',display)
    print(json.dumps(result['summary']),flush=True)
    print('EXACT_NONOVERLAPPING_71_CPU_SITES_PASS; NOT_PERFORMANCE_ACCEPTANCE')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fit',type=Path,required=True);p.add_argument('--shards',nargs='+',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();merge(args.fit.resolve(),[d.resolve() for d in args.shards],args.out.resolve())


if __name__=='__main__':main()
