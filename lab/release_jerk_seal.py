"""Replay reported release/jerk research evidence, never performance acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.contact_feasibility_trial import save,sha

ART=ROOT/'artifacts/realism/release_jerk_20261013'
REF=ROOT/'lab/references/release_jerk_20261013'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    inventory={}
    def include(path):
        path=path.resolve()
        relative=str(path.relative_to(ROOT))
        inventory[relative]=sha(path)
        return path
    def read(path):return json.loads(include(path).read_text())
    def validate_inputs(mapping):
        for relative,digest in mapping.items():
            assert sha(include(ROOT/relative))==digest,relative
    expected={'right_release_strict':(6,6),'right_held_only_control_strict':(6,4),
        'left_hold_control_strict':(10,10),'left_hold_jerk15_strict':(4,3),
        'right_release_jerk15_strict':(5,4),
        'mozart21_left_f43_strict':(1,0),'mozart21_right_f42_strict':(1,0)}
    reports,audits={},{}
    for name,(count,clear) in expected.items():
        directory=ART/name
        report=reports[name]=read(directory/'report.json')
        audit=audits[name]=read(directory/'rendered_action_audit.json')
        parity=read(directory/'production.json')
        assert parity['passed'] is True and parity['validation']==audit['validation']=='complete'
        assert len(report['records'])==len(audit['records'])==count
        assert sum(r['accepted'] for r in audit['records'])==clear,(name,clear)
        assert report['protocol']['minimum_depth']==.9 and report['protocol']['proposed_depth']==.95
        assert report['protocol']['iterations']==60 and report['protocol']['passes']==7
        assert not report['performance_accepted'] and not report['rig_promoted']
        assert not audit['performance_accepted'] and not audit['rig_promoted']
        validate_inputs(audit['inputs'])
        source=ROOT/report['source']
        assert sha(include(source))==report['source_sha256']
        src=read(source)
        diagnostic=read(directory/'diagnostic.anim.json')
        assert src['hand_scale']==diagnostic['hand_scale']==.7284
        assert len(src['frames'])==len(diagnostic['frames'])
        for field in ('key_action_ledger','start','speed','fps','keyboard'):
            assert src.get(field)==diagnostic.get(field),(name,field)
        for index in report['attempted_frames']:
            assert src['frames'][index]['t']==diagnostic['frames'][index]['t']
            for field in ('assigned_keys',):
                assert src['frames'][index]['hands'][report['side']][field]==diagnostic['frames'][index]['hands'][report['side']][field]
        assert parity['hand_scale']==.7284 and parity['subdivision_levels']==2
        for r in parity['records']:
            include(Path(r['data_file']))
            assert r['topology_count_matches'] and r['vertex_mapping_bijective'] and r['surface_faces_match']
            assert r['maximum_error_mm']<.002
        for row in audit['records']:
            if row['accepted']:
                assert row['instrument']['instrument_clear'] and row['self_intersections']==0
                assert row['original_release_complete']
                for duty in row['original_duties']:
                    assert duty['actuated'] and duty['independent_skin_depth']>=.9
                for release in row['original_releases']:
                    assert release['released'] and release['independent_skin_depth']<=.1
        # Historic producer hash resolves to frozen code, never overwritten current code.
        for relative,digest in report['code_sha256'].items():
            snap=REF/'source_snapshot'/relative
            assert sha(include(snap))==digest,(name,relative)
    held=audits['right_held_only_control_strict']['records']
    released=audits['right_release_strict']['records']
    for index,lower,upper in [(43,.49,.50),(44,.11,.13)]:
        control=next(r for r in held if r['frame']==index)['original_releases'][0]
        treatment=next(r for r in released if r['frame']==index)['original_releases'][0]
        assert lower<control['independent_skin_depth']<upper and not control['released']
        assert treatment['independent_skin_depth']==0. and treatment['released']
    # Exact matched initialization, not a different easy source/pose seed.
    assert reports['right_release_strict']['source_sha256']==reports['right_held_only_control_strict']['source_sha256']
    for index in [40,41,42]:
        one=read(ART/'right_release_strict'/f'frame{index}.hand.json')
        two=read(ART/'right_held_only_control_strict'/f'frame{index}.hand.json')
        assert one==two
    transition=read(ART/'right_release_strict/transition_audit.json')
    validate_inputs(transition['inputs'])
    assert transition['internal']['samples']==15 and transition['internal']['clear']==6
    assert transition['boundary']['samples']==6 and transition['boundary']['clear']==0
    assert .79<transition['internal']['maximum_instrument_penetration_mm']<.80
    assert not transition['continuous_time_certified'] and not transition['force_or_comfort_validated']
    for name in ['left_hold_control_strict','right_release_strict','right_release_jerk15_strict']:
        motion=read(ART/name/'motion_summary.json')
        validate_inputs(motion['input_sha256'])
        assert not motion['force_or_comfort_validated'] and not motion['performance_accepted']
    left_motion=json.loads((ART/'left_hold_control_strict/motion_summary.json').read_text())
    assert left_motion['candidate']['wrist_jerk_m_s3']['maximum']>7*left_motion['baseline']['wrist_jerk_m_s3']['maximum']
    failure=read(ART/'left_hold_jerk15_strict/frame16.json')
    assert not failure['accepted'] and failure['restoration']['wrist_jerk_m_s3']<1
    assert failure['restoration']['mesh_self']['unexpected_surface_intersections']==84
    failure=read(ART/'right_release_jerk15_strict/frame44.json')
    assert not failure['accepted'] and failure['restoration']['wrist_jerk_m_s3']>15.502
    assert failure['restoration']['mesh_self']['unexpected_surface_intersections']==186
    challenge=read(REF/'challenge21.json')
    assert challenge['candidate_index']==21 and challenge['seed']==20261012
    assert challenge['song']['id']=='mozart_k331_3' and challenge['start']==221.25
    assert challenge['duration_seconds']==3.5 and challenge['hand_scale']==.7284
    validate_inputs(challenge['input_sha256'])
    no_duty=read(ART/'mozart21_left_f42_strict/report.json')
    assert len(no_duty['records'])==1 and not no_duty['records'][0]['accepted']
    assert not no_duty['records'][0]['original_duties']
    assert audits['mozart21_left_f43_strict']['records'][0]['self_intersections']==1651
    assert audits['mozart21_right_f42_strict']['records'][0]['self_intersections']==1110
    for receipt_name in ['right_release_strict/video_receipt.json','plot_receipt.json']:
        receipt=read(ART/receipt_name)
        validate_inputs(receipt['inputs'])
        assert sha(include(ROOT/receipt['output']))==receipt['output_sha256']
        if 'video' in receipt_name:
            assert receipt['fps']==24 and receipt['frames']==list(range(40,46))
            assert not receipt['repeated'] and not receipt['interpolated'] and not receipt['audio']
    tests=include(REF/'library_tests.log').read_text()
    assert 'Ran 9 tests' in tests and '\nOK\n' in tests
    for filename in ['PROTOCOL.md','RESULT.md','API.md','REFERENCE_FINDING.md','VISUAL_REVIEW.md']:
        include(REF/filename)
    for path in sorted((REF/'scans').glob('*.png')):include(path)
    include(ROOT/'lab/references/hand_style_20261012/book.pdf')
    include(ROOT/'lab/references/hand_style_20261012/book_djvu.txt')
    for path in sorted((REF/'current_source_snapshot').rglob('*.py')):include(path)
    result=dict(schema='piano-release-jerk-evidence-seal/v1',status='reported',code_sha256=sha(Path(__file__)),
        inputs=inventory,evidence_replayed=True,
        findings={name:dict(native_samples=count,native_action_clear=clear)for name,(count,clear)in expected.items()},
        release_native_gain=True,left_strict90_native_gain=True,connected_path_accepted=False,
        smoothness_generalization=False,periodic_repertoire_accepted=False,
        force_or_comfort_validated=False,continuous_time_certified=False,performance_accepted=False,rig_promoted=False,
        scope='Replay of native kinematic evidence and failed dense samples; not performance acceptance')
    save(args.out,result)
    print('EVIDENCE_REPLAY_OK')
    print('RIGHT_NATIVE_RELEASE_GAIN; LEFT_NATIVE_STRICT90_GAIN; INTERVAL_PATH_FAILED; MOZART21_FAILED')
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')


if __name__=='__main__':main()
