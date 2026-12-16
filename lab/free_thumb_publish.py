"""Publish measured transfer failure and mini-viz without performance promotion."""
import json,os,shutil,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
from lab.free_thumb_transfer import FOLDER
REPORT=ROOT/'lab/references/free_thumb_transfer_20261014/RESULT.md'

def immutable_copy(source,target):
    target.parent.mkdir(exist_ok=True,parents=True)
    if target.exists():
        if sha(target)!=sha(source):raise ValueError('Published media name already differs '+str(target))
        return
    tmp=target.with_name('.'+target.name+'.stage')
    try:
        with tmp.open('xb') as f:f.write(source.read_bytes());f.flush();os.fsync(f.fileno())
        os.link(tmp,target)
    finally:
        if tmp.exists():tmp.unlink()

def main():
    out=FOLDER/'collision_path';audit=json.loads((out/'AUDIT.json').read_text())
    if audit['local_gain_without_regression']:raise ValueError('Publisher expects measured rejected candidate; update explicit editorial decision')
    native=json.loads((out/'NATIVE_INVARIANTS.json').read_text())
    actual=json.loads((out/'actual/ACTUAL.json').read_text())
    rest=json.loads((FOLDER/'rest_actual_subdiv/ACTUAL.json').read_text())
    evidence=dict(status='reported',schema='working-hand-transfer-findings/v1',summary=audit['summary'],
        geometric_no_regression=audit['geometric_no_regression'],duties_no_regression=audit['duties_no_regression'],
        local_gain_without_regression=audit['local_gain_without_regression'],
        crossing_reduction_percent=100*(1-audit['summary']['candidate']['total_self_intersections']/audit['summary']['source']['total_self_intersections']),
        worsening_key_sites=[p for p in audit['paired'] if p['penetration_change_mm']>.001],
        geometry_clear_sites=[r['site'] for r in audit['records'] if r['treatment']=='candidate' and r['geometry_clear']],
        numerical_replay_motion=audit['motion'],native_invariants=native,
        actual_reference_crossings=[r['self_intersections'] for r in actual['records'][::2]],
        actual_candidate_crossings=[r['self_intersections'] for r in actual['records'][1::2]],
        actual_instrument_mm=[r['instrument']['maximum_penetration_mm'] for r in actual['records']],
        rejected_rest_actual_crossings=[r['self_intersections'] for r in rest['records']],
        fixed_geometry=json.loads((out/'FIXED_GEOMETRY.json').read_text()),
        fixed_vertex_bone_weights=json.loads((out/'FIXED_WITNESS_BONES.json').read_text()),
        publication_decision='Mini-viz and report only. No new improved Chopin/full-suite performance roughcut because geometry and replay-motion no-regression fail. Existing diagnostic/archival roughs retained.',
        rig_promoted=False,performance_accepted=False,
        source_sha256=sha(ROOT/'artifacts/realism/chopin_calibrated_excerpt_20261013/excerpt.anim.json'),
        measured_replay_sha256=sha(out/'candidate.anim.json'),audit_sha256=sha(out/'AUDIT.json'))
    compact=FOLDER/'FINDINGS.json';publish(compact,evidence)
    web=ROOT.parent/'results/band_site/web';media=web/'media';manifest=web/'manifest.json'
    files=[(REPORT,'rig_working_thumb_result_20261014.md'),(compact,'rig_working_thumb_findings_20261014.json'),
        (FOLDER/'comparison_viz/MINI_VIZ.png','rig_working_thumb_miniviz_20261014.png'),
        (FOLDER/'comparison_viz/DENSE_MEASUREMENT.png','rig_working_thumb_dense_20261014.png'),
        (REPORT.parent/'PRIMARY_EXCERPTS.json','rig_working_thumb_primary_20261014.json')]
    for source,name in files:immutable_copy(source,media/name)
    before=sha(manifest);immutable_copy(manifest,web/'manifest_history'/f'pre_working_thumb_20261014_{before[:12]}.json')
    m=json.loads(manifest.read_text());s=next(x for x in m['sections'] if x['id']=='rig-realism')
    additions=[dict(kind='image',wide=True,src='media/rig_working_thumb_miniviz_20261014.png',
        title='New Chopin working-hand transfer — actual clipping gain, failed promotion',
        note='Same calibrated .7284 anatomy, fixed 65 mm camera and source times. Wrist/root and working little finger unchanged. Actual Blender reference crossings [0,48,78] → [0,0,4]; middle selected pose clear. <b class="bad">Bass hold still fails; rest transplant creates key penetration. Not natural-playing acceptance.</b> <a href="media/rig_working_thumb_result_20261014.md">Research + science</a> · <a href="media/rig_working_thumb_findings_20261014.json">Pinned measured findings</a>.'),
        dict(kind='image',wide=True,src='media/rig_working_thumb_dense_20261014.png',
        title='57-site native replay: 85.6% fewer crossings, but new key collisions',
        note='Crossing sum 1,826 → 263; geometry-clear 0/57 → 8/57. <b class="bad">16 sites gain penetration (up to .532 mm); held bass 0/57 in both. Numerical replay RMS speed +11.0%, jerk +43.9%.</b> Global maximum penetration is unchanged and conceals local regressions. Smooth analytical pulse does not make native piecewise-linear playback C2. <b>No new improved Chopin/suite roughcut justified.</b>'),
        dict(kind='note',title='Science and scope obstruction: the free thumb cannot repair a fixed middle finger',
        note='At source282.6667s, key49 penetration1.238mm is a middle-finger skin vertex with zero thumb influence and zero candidate movement. Jointly repair middle-finger clearance, original little-finger actuation and emitted trajectory next. <a href="media/rig_working_thumb_primary_20261014.json">Read/pinned Furuya–Flanders–Soechting2011 primary excerpts</a>: task-dependent coordination; right-hand single-note study does not validate our left-hand held-bass pose. Existing diagnostic and oversized archival review videos remain below.')]
    for item in additions:
        if any(i.get('title')==item['title'] for i in s['items']):raise ValueError('Duplicate publication title')
    s['items']=additions+s['items']
    s['intro']='Natural hand playing research: new working-hand transfer exposes independent middle-finger key collision, failed bass actuation and native-replay smoothness. Local clipping gain is real, but not promoted. Calibrated-size mini-viz and primary science above; existing diagnostic and oversized archive videos labelled below.'
    m['updated']='2026-10-13 — calibrated working-hand transfer, dense replay counterexample and science'
    m['status'].insert(0,'New Chopin hand research: actual local clipping gain, dense geometry/motion rejection. Mini-viz + science published; no improved-playing or full-suite promotion.')
    temp=manifest.with_name('.manifest.working-thumb-stage')
    temp.write_text(json.dumps(m,indent=2)+'\n');os.replace(temp,manifest)
    subprocess.run([sys.executable,str(ROOT.parent/'mv_tools/band_site.py'),str(web)],check=True)
    # Verify this publisher's exact explicit assets and rendered links only.
    html=(web/'index.html').read_text()
    for source,name in files:
        if sha(media/name)!=sha(source):raise ValueError('Published copy mismatch')
        if 'media/'+name not in html:raise ValueError('Published link absent '+name)
    log=FOLDER/'HAND_CONSTRAINTS_VERIFIER.log'
    if '\nOK\n' not in log.read_text() or 'Ran 8 tests' not in log.read_text():raise ValueError('Existing hand-constraints verifier receipt absent')
    publish(FOLDER/'SITE_PUBLICATION.json',dict(status='reported',manifest_before_sha256=before,
        manifest_sha256=sha(manifest),index_sha256=sha(web/'index.html'),
        assets=[dict(source=str(src.relative_to(ROOT)),published='media/'+name,sha256=sha(src)) for src,name in files],
        source_tests=dict(command="HAND_SCALE=.7284 ../mv_tools/.venv/bin/python -m unittest discover -s tests -p test_hand_constraints.py -v",result='8 tests OK; not playing acceptance',log_sha256=sha(log)),
        production_controller_changed=False,rig_promoted=False,performance_accepted=False,
        no_new_performance_roughcut=True))
    with (ROOT/'lab/NOTEBOOK.md').open('a') as f:f.write('\n\n## 2026-10-13 — Working-hand transfer, fixed middle-finger obstruction and replay mismatch\n\nNew calibrated Chopin passage: thumb free while original little finger holds44.\nRest transfer fails: full-rest crossings126→52 but pen1.238→2.528mm;0/5 playing.\nCollision-aware shared thumb offset, actual Blender crossings[0,48,78]→[0,0,4].\n57-site independent saved-native replay: crossings1826→263, clear0→8, but16 key\nregressions up to.531878mm; hold0/57 both, release13/13 both. Native96-frame\ninvariants retain wrist/root/RH/body/active fingers/keys/ledger/clock/scale.\nAt native64, fixed middle fingertip vertex1107/key49 depth1.238344mm has zero\nthumb influence and unchanged position: no thumb-only articulation can repair it.\nSampled quintic perturbation is NOT C2 native replay; numerical RMS speed+11.03%\nand jerk+43.86%. Primary Furuya2011 abstract/methods pinned; right-hand single-note\n(no chord) study cannot validate this left-hand held-bass pose or numeric guards.\nNew matched mini-viz + dense chart + report published. No new improved Chopin\nroughcut: geometry/motion no-regression fails. Actual audits intentionally exit2.\nExisting hand_constraints8OK after library edits, not playing acceptance.\nSee lab/references/free_thumb_transfer_20261014/RESULT.md. Next joint middle/\nlittle/thumb source-duty solve with actual C2 emitted evaluator and inward turn.\n')
    print('WORKING_THUMB_RESEARCH_AND_MINIVIZ_PUBLISHED; PERFORMANCE_NOT_ACCEPTED')
if __name__=='__main__':main()
