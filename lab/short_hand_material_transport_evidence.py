"""Freeze independent Blender sites, then merge exact reconstructed transport evidence.

A candidate is accepted ONLY for the declared local measurements and sample sites.
Continuous clearance, exterior joins, forces and perceptual elegance remain open.
"""
import argparse
import copy
import json
from pathlib import Path
import numpy as np
from lab.short_hand_material_transport import (ROOT, OFFSET, load_context, Skin,
    surface_geometry, base_frame, thumb_offset, locate, delta_at, translate,
    invariants, boundary_certificate, EVIDENCE, sha, publish, actuate)
from lab.native_joint_path_audit import summarize
BASE=ROOT/'artifacts/realism'
FIT=BASE/'short_hand_material_transport_fit_v1/FIT.json'
ACTUAL=BASE/'short_hand_material_transport_actual_v1'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare', action='store_true')
    p.add_argument('--out',type=Path)
    args=p.parse_args()
    if args.prepare == bool(args.out):raise ValueError('Exactly preparation or merge required')
    fit=json.loads(FIT.read_text());pin=dict(fit['input_sha256'])
    pin[str(FIT.relative_to(ROOT))]=sha(FIT)
    pin[str(Path(__file__).relative_to(ROOT))]=sha(Path(__file__))
    for name,digest in pin.items():
        if sha(ROOT/name)!=digest:raise ValueError('Stale fit/input: '+name)
    context=load_context();skin=Skin('L',scale=.7284);surface=surface_geometry(skin)[0]
    control=json.loads(EVIDENCE.read_text());times=context[-1].curve.times;coeff=np.array(fit['coefficients_mm'])
    if fit['times']!=times.tolist() or fit['prior_thumb_offset_deg']!=OFFSET:raise ValueError('Mixed treatment/time')
    def recipe(s):
        b=thumb_offset(context[3]['L'],base_frame(context,*s,skin,surface),np.deg2rad(OFFSET))
        a=translate(b,delta_at(coeff,*s));actuate(context[1],a,skin,surface)
        if not invariants(b,a):raise ValueError('Immutable joints/clock/ownership changed')
        return b,a
    # Original endpoints/native interior and original hold/release boundaries,
    # plus two treatment extrema; no selecting only forgiving geometry.
    selected=[(0,0.),(5,.25),(7,1.)]+[(control['records'][k]['segment'],control['records'][k]['fraction']) for k in (9,23,45)]
    grid=np.linspace(times[0],times[-1],321)
    delta=np.array([delta_at(coeff,*locate(times,t)) for t in grid])
    selected += [locate(times,grid[int(np.linalg.norm(delta,axis=1).argmax())]),
                 locate(times,grid[int(np.linalg.norm(np.diff(delta,n=3,axis=0),axis=1).argmax())+1])]
    selected=sorted(set(selected),key=lambda s:times[s[0]]+s[1]*(times[s[0]+1]-times[s[0]]))
    if len(selected)<7:raise ValueError('At least seven distinct original/extremum sites required')
    if args.prepare:
        if ACTUAL.exists():raise FileExistsError(ACTUAL)
        ACTUAL.mkdir();frames=[recipe(s) for s in selected]
        for name,k in [('before.anim.json',0),('display.anim.json',1)]:
            a=copy.deepcopy(context[1]);a['frames']=[f[k] for f in frames]
            a.update(diagnostic_only=True,performance_accepted=False);publish(ACTUAL/name,a)
        publish(ACTUAL/'duty_source.anim.json',context[2])
        publish(ACTUAL/'PREPARATION.json',dict(status='reported',sites=selected,input_sha256=pin,
            actual_audited=False,rig_promoted=False))
        print('TRANSPORT_ORIGINAL_BOUNDARIES_AND_EXTREMA_EXPORTED; NOT_AUDITED');return True
    if args.out.exists():raise FileExistsError(args.out)
    def read(path):
        pin[str(path.relative_to(ROOT))]=sha(path)
        return json.loads(path.read_text())
    def check_pins(data):
        for name,digest in data['input_sha256'].items():
            if sha(ROOT/name)!=digest:raise ValueError('Stale receipt: '+name)
            pin[name]=digest
    rows=[];reconstructed=0
    for name,lo,hi in [('a',0,24),('b',24,48),('c',48,71)]:
        folder=BASE/f'short_hand_material_transport_cpu_{name}_v1'
        r=read(folder/'RESULT.json');check_pins(r)
        if r['pinned_union_slice']!=f'{lo}:{hi}' or not r['selected_sites_pass']:raise ValueError('CPU shard rejected')
        before,after=[read(folder/f)['frames'] for f in ('before.anim.json','display.anim.json')]
        if read(folder/'duty_source.anim.json')!=context[2]:raise ValueError('Original duties changed')
        target=control['records'][lo:hi]
        if not len(before)==len(after)==len(r['records'])==len(target):raise ValueError('Missing sites')
        for b,a,row,c in zip(before,after,r['records'],target):
            expected=recipe((c['segment'],c['fraction']))
            if (b,a)!=expected or not invariants(b,a):raise ValueError('Exact CPU reconstruction failed')
            if row['site_index']!=len(rows) or (row['segment'],row['fraction'],row['t'])!=(c['segment'],c['fraction'],c['t']):
                raise ValueError('Mixed CPU sample set')
            if not row['selected_sample_clear'] or not row['geometry_clear'] or not row['front_region_contacts_clear'] or row['self_intersections'] or row['instrument']['triangle_intersections'] or not all(d['fulfilled'] for d in row['obligations']):raise ValueError('Unchanged CPU gate failed')
            rows.append(row);reconstructed+=2
    summary=summarize(rows)
    if any(summary[k]!=v for k,v in dict(samples=71,geometry_clear=71,hold_count=10,hold_pass=10,release_count=23,release_pass=23).items()):raise ValueError('Original union geometry/duty counts not preserved')
    prep=read(ACTUAL/'PREPARATION.json');check_pins(prep)
    if prep['sites']!=[list(s) for s in selected]:raise ValueError('Actual selection changed')
    actual_frames=read(ACTUAL/'display.anim.json')['frames']
    if actual_frames!=[recipe(s)[1] for s in selected]:raise ValueError('Exact actual recipe failed')
    actual=read(ACTUAL/'ACTUAL.json');check_pins(actual);parity=read(ACTUAL/'PARITY.json')
    if not actual['actual_left_geometry_and_duties_clear'] or actual['summary']['geometry_clear']!=len(selected):raise ValueError('Actual unchanged gate failed')
    if parity['source_sha256']!=sha(ACTUAL/'display.anim.json') or parity['passed'] is not True or parity['validation']!='complete' or parity['tolerance_mm']!=.01:raise ValueError('Actual complete parity missing/stale')
    motion=read(BASE/'short_hand_material_transport_motion_v1.json');check_pins(motion)
    if not motion['material_jerk_reduced_on_both_grids'] or motion['maximum_arm_length_error_mm']>1e-5:raise ValueError('Motion improvement/arm constraint not satisfied')
    boundary=boundary_certificate(coeff,times)
    if not boundary['first_interval_zero'] or max(boundary['endpoint_value_velocity_acceleration_residuals_mm'])>1e-8 or max(boundary['internal_C2_residuals_mm'].values())>1e-8:raise ValueError('C2 correction not endpoint matched')
    if motion['maximum_root_translation_mm']>np.sqrt(2)*.5+1e-8 or np.any(coeff[:,:,2]):raise ValueError('Correction bound exceeded')
    for name,digest in pin.items():
        if sha(ROOT/name)!=digest:raise ValueError('Evidence changed during merge: '+name)
    result=dict(schema='short-hand-material-transport-evidence/v1',status='reported',input_sha256=pin,
        summary=summary,actual_summary=actual['summary'],records=rows,exact_reconstructed_frames=reconstructed+len(selected),
        maximum_actual_parity_mm=max(r['maximum_error_mm'] for r in parity['records']),
        boundary=boundary,matched_motion={k:{g:r['ratios'] for g,r in m['groups'].items()} for k,m in motion['measurements'].items()},
        maximum_root_translation_mm=motion['maximum_root_translation_mm'],
        geometry_and_original_duties_at_declared_sites_pass=True,material_jerk_reduced_on_two_grids=True,
        continuous_time_certified=False,interhand_body_audited=False,exterior_joins_validated=False,
        naturalness_validated=False,performance_accepted=False,rig_promoted=False)
    args.out.parent.mkdir(parents=True,exist_ok=True);publish(args.out,result)
    print(json.dumps(dict(summary=summary,actual=actual['summary'],motion=result['matched_motion'])),flush=True)
    print('TRANSPORT_71_CPU_SELECTED_ACTUAL_ORIGINAL_DUTIES_TWO_GRID_JERK_REDUCTION_PASS; NOT_PROMOTED')
    return True

if __name__=='__main__':raise SystemExit(0 if main() else 2)
