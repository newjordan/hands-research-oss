"""Evidence/review adapter for the opt-in hinge bracket experiment.

No threshold changes, solver flags, or aggregate scores count as playing. The
existing independent DutySpline audit and Blender audit supply measurements.
Fresh outputs are exclusively published. Animation poses remain diagnostics.
"""
import argparse
import copy
import json
from pathlib import Path
import sys
import os
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.duty_spline import DutySpline
from lab.native_joint_path_trial import publish,sha
from lab.duty_spline_audit import summarize,derivatives

FOLDER=ROOT/'artifacts/realism/actuation_bracket_20261013'
NAMES=('matched_control_v2','right_margin_v2')


def declare():
    old=json.loads((ROOT/'artifacts/realism/surface_contact_20261013/FRESH_AUDIT_PLAN.json').read_text())
    fresh=np.random.default_rng(202610132).uniform(.02,.98,6).tolist()
    fractions=sorted([.137,.431,.893]+old['fractions']+fresh)
    assert len(set(fractions))==15 and all(0<u<1 for u in fractions)
    publish(FOLDER/'INDEPENDENT_SAMPLE_PLAN.json',dict(schema='duty-spline-extra-audit-plan/v1',status='reported',
        fractions=fractions,previous_fractions=[.137,.431,.893]+old['fractions'],fresh_fractions=fresh,
        seed=202610132,declared_before_candidate_emission=True,scope='81 selected right-hand sites: 51 previous and 30 newly declared; not continuous certification'))
    publish(FOLDER/'REVIEW_PROTOCOL.json',dict(status='reported',
        primary='right_margin_v2 versus matched_control_v2, equal warm start, 35 evaluations/pass x 2 and 1/8 collocation',
        hypothesis='Inner-margin signed gaps at command +/- .0004 reduce skin-derived travel error and renderer sensitivity without a tolerance relaxation.',
        independent_gates='Unchanged instrument <= .02mm, both/mixed skin intersections zero, original source duties/releases and travel agreement <= .001.',
        motion='Exact coordinate jerk relative to dense-budget saved path; not clinical comfort. Solver guards are soft: report actual ratios.',
        invariants=['.7284 scale','same source MIDI ledger and key commands','same native times','untouched left hand','unchanged production defaults'],
        promotion_scope='No promotion. Normal-scale native short diagnostic window, fixed rest jets, not connected whole-suite playback.',
        render_sites=[dict(native_index=42,fraction=0.),dict(native_index=42,fraction=.431)],
        sample_plan_sha256=sha(FOLDER/'INDEPENDENT_SAMPLE_PLAN.json'),whole_performance_accepted=False))
    print('PREDECLARED_81_SITES; NOT_PLAYING_ACCEPTANCE')


def poses():
    folders=[ROOT/'artifacts/realism/surface_contact_20261013/dense_budget']+[FOLDER/n for n in NAMES]
    protocol=json.loads((folders[0]/'PROTOCOL.json').read_text())
    source=ROOT/protocol['source'];animation=json.loads(source.read_text())
    if sha(source)!=protocol['source_sha256']:raise ValueError('Frozen source changed')
    path=DutySpline(HandRig(protocol['side']),[animation['frames'][i] for i in protocol['frames']],protocol['controls'],protocol['mode'])
    values=[]
    for f in folders:
        p=json.loads((f/'PROTOCOL.json').read_text())
        for k in ('source_sha256','frames','side','hand_scale','controls','mode'):
            if p[k]!=protocol[k]:raise ValueError('Comparison input changed: '+k)
        values.append(np.asarray(json.loads((f/'PARAMETERS.json').read_text())['parameters']))
    output=copy.deepcopy(animation);output['frames']=[];sites=[]
    for i,u in [(42,0.),(42,.431)]:
        t=float(animation['frames'][i]['t']+u*(animation['frames'][i+1]['t']-animation['frames'][i]['t']))
        for folder,z in zip(folders,values):
            output['frames'].append(path.at(t,z))
            sites.append(dict(display_index=len(sites),native_index=i,fraction=u,time=t,treatment=folder.name,
                parameters= (folder/'PARAMETERS.json').relative_to(ROOT).as_posix(),parameters_sha256=sha(folder/'PARAMETERS.json')))
    output['actuation_bracket_diagnostic']=dict(static_selected_sites=True,rig_promoted=False,
        scope='Actual coefficient reconstructions at unchanged source times/keys; not a continuous video')
    publish(FOLDER/'display.anim.json',output)
    publish(FOLDER/'DISPLAY_MANIFEST.json',dict(status='reported',sites=sites,source_sha256=sha(source),
        normal_hand_scale=.7284,animation_sha256=sha(FOLDER/'display.anim.json'),rig_promoted=False))
    print('MATCHED_BRACKET_POSES_EXPORTED',len(sites))


def summary():
    plan=json.loads((FOLDER/'INDEPENDENT_SAMPLE_PLAN_v2.json').read_text())
    result=dict(schema='skin-actuation-bracket-review/v1',status='reported',measurements={},input_sha256={},
        performance_accepted=False,continuous_time_certified=False,comfort_validated=False,rig_promoted=False)
    for name in NAMES:
        folder=FOLDER/name;p=json.loads((folder/'PROTOCOL.json').read_text());a=json.loads((folder/'INDEPENDENT_AUDIT.json').read_text())
        if sha(folder/'PROTOCOL.json')!=a['protocol_sha256'] or sha(folder/'PARAMETERS.json')!=a['parameters_sha256']:
            raise ValueError('Audit pins differ')
        for filename in ('PROTOCOL.json','PARAMETERS.json','INDEPENDENT_AUDIT.json','RESULT.json'):
            file=folder/filename;result['input_sha256'][file.relative_to(ROOT).as_posix()]=sha(file)
        rows=a['records']['contact_c2']
        expected=sorted([(i,0.) for i in p['frames']]+[(i,u) for i in p['frames'][:-1] for u in plan['fractions']])
        if [(r['native_index'],r['fraction']) for r in rows]!=expected:raise ValueError('Incomplete independent sites')
        if summarize(rows)!=a['summary']['contact_c2']:raise ValueError('Summary disagreement')
        previous=[r for r in rows if r['fraction']==0. or r['fraction'] in plan['previous_fractions']]
        fresh=[r for r in rows if r['fraction'] in plan['fresh_fractions']]
        errors=[abs(h['duty']['incoming_depth']-h['derived_depth']) for r in rows for h in r['holds']]
        # incoming_depth lives inside duty as produced by the pre-existing evaluator.
        result['measurements'][name]=dict(all=summarize(rows),previous=summarize(previous),fresh=summarize(fresh),
            maximum_held_depth_error=max(errors) if errors else None,
            exact_jerk=a['derivatives']['contact_c2'],
            jerk_budget_ratios={k:a['derivatives']['contact_c2'][k]/limit for k,limit in p['jerk_budget']['limits'].items()})
    for name in ('ACTUAL_RIGHT_AUDIT.json','ACTUAL_LEFT_AUDIT.json'):
        file=FOLDER/name
        if file.exists():
            a=json.loads(file.read_text());result[name]=dict(clear=a['clear'],samples=a['samples'],
                maximum_penetration_mm=a['maximum_penetration_mm'],maximum_self_intersections=a['maximum_self_intersections'])
            result['input_sha256'][file.relative_to(ROOT).as_posix()]=sha(file)
    publish(FOLDER/'MEASURED_REVIEW.json',result)
    control=result['measurements']['matched_control_v2']
    candidate=result['measurements']['right_margin_v2']
    actual=json.loads((FOLDER/'ACTUAL_RIGHT_AUDIT.json').read_text())
    control_actual=[r for r in actual['records'] if r['frame'] in (1,4)]
    candidate_actual=[r for r in actual['records'] if r['frame'] in (2,5)]
    ratios=candidate['jerk_budget_ratios']
    motion_no_regression=all(v<=1.000001 for v in ratios.values())
    delta=candidate['all']['sampled_playing_clear']-control['all']['sampled_playing_clear']
    actual_nonregression=sum(r['sampled_action_clear'] for r in candidate_actual)>=sum(r['sampled_action_clear'] for r in control_actual)
    actual_candidate_clear=len(candidate_actual)==2 and all(r['sampled_action_clear'] for r in candidate_actual)
    contact_gain=delta>=8 and actual_nonregression and actual_candidate_clear
    comparison=dict(status='reported',treatments={},
        relative_motion_no_regression=motion_no_regression,
        local_gain=contact_gain and motion_no_regression,
        contact_only_gain=contact_gain,
        criteria='>=8 additional clear sites /81 versus equal-budget control, both actual selected RH sites clear without regression, exact relative jerk budget all <=1.000001',
        clear_site_delta=delta,rig_promoted=False,whole_performance_accepted=False,
        input_sha256={str((FOLDER/'MEASURED_REVIEW.json').relative_to(ROOT)):sha(FOLDER/'MEASURED_REVIEW.json'),
                      str((FOLDER/'ACTUAL_RIGHT_AUDIT.json').relative_to(ROOT)):sha(FOLDER/'ACTUAL_RIGHT_AUDIT.json')})
    for key,m in [('matched_control',control),('inner_bracket',candidate)]:
        comparison['treatments'][key]=dict(summary=m['all'],derivatives=m['exact_jerk'],
            previous=m['previous'],fresh=m['fresh'],maximum_held_depth_error=m['maximum_held_depth_error'],
            jerk_budget_ratios=m['jerk_budget_ratios'])
    publish(FOLDER/'COMPARISON.json',comparison)
    print(json.dumps(result['measurements'],indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['declare','poses','summary']);args=p.parse_args()
    {'declare':declare,'poses':poses,'summary':summary}[args.mode]()
