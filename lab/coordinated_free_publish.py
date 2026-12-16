"""Publish measured coordination research; never promote on aggregate gains alone."""
import json,os,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.coordinated_free_trial import OUT
from lab.native_joint_path_trial import publish,sha
from lab.free_thumb_publish import immutable_copy
REPORT=ROOT/'lab/references/coordinated_contact_20261014/RESULT.md'
SCIENCE=REPORT.parent/'SCIENCE.md'

def main():
    audit=json.loads((OUT/'AUDIT.json').read_text());actual=json.loads((OUT/'review/ACTUAL.json').read_text())
    if audit['decisions']['coordinated']['local_gain_without_regression']:
        raise ValueError('Unexpected accepted local gain: explicitly review fresh roughcut decision first')
    contact=json.loads((OUT/'bass_continuation/CONTACT_EVAL.json').read_text())
    actual_contact=json.loads((OUT/'bass_continuation/contact_eval_actual/RECEIPT.json').read_text())
    fresh=json.loads((OUT/'contact_chopin_review/RECEIPT.json').read_text())
    suite=json.loads((OUT/'suite_review_final/RECEIPT.json').read_text())
    if contact['summary']['combined_eligible_clear']!=25 or actual_contact['actual_clear']!=3:
        raise ValueError('Local original-bass sampled contact evidence is incomplete')
    if fresh['full_decode_errors']!=0 or len(suite['records'])!=2 or any(r['full_decode_errors']!=0 for r in suite['records']):
        raise ValueError('Roughcut AV verification is incomplete')
    for receipt in (contact,actual_contact,fresh,suite):
        if any(sha(ROOT/p)!=h for p,h in receipt['input_sha256'].items()):
            raise ValueError('Review evidence inputs changed')
    files=[(REPORT,'rig_coordinated_contact_result_20261014.md'),(SCIENCE,'rig_coordinated_contact_science_20261014.md'),
           (OUT/'FINDINGS.json','rig_coordinated_contact_findings_20261014.json'),
           (OUT/'review/MINI_VIZ.png','rig_coordinated_contact_miniviz_20261014.png'),
           (OUT/'mini_motion/MINI_MOTION.mp4','rig_coordinated_contact_motion_20261014.mp4'),
           (OUT/'review/MEASUREMENTS.png','rig_coordinated_contact_measurements_20261014.png'),
           (REPORT.parent/'PRIMARY_EXCERPTS.json','rig_coordinated_contact_primary_20261014.json'),
           (OUT/'bass_scope/MINI_VIZ.png','rig_original_bass_static_miniviz_20261014.png'),
           (OUT/'bass_continuation/actual/MINI_VIZ.png','rig_original_bass_connected_miniviz_20261014.png'),
           (OUT/'contact_chopin_review/CHOPIN_CONTACT_ROUGHCUT.mp4','rig_chopin_contact_roughcut_20261014.mp4'),
           (OUT/'suite_review_final/CHOPIN_REVIEW.mp4','rig_chopin_contact_review_20261014.mp4'),
           (OUT/'suite_review_final/SUITE_REVIEW.mp4','rig_suite_contact_review_20261014.mp4'),
           (OUT/'contact_replay_viz/MINI_VIZ.png','rig_skin_driven_contact_miniviz_20261014.png')]
    web=ROOT.parent/'results/band_site/web';manifest=web/'manifest.json'
    for src,name in files:immutable_copy(src,web/'media'/name)
    before=sha(manifest);immutable_copy(manifest,web/'manifest_history'/('pre_coordinated_contact_20261014_'+before[:12]+'.json'))
    m=json.loads(manifest.read_text());sec=next(s for s in m['sections'] if s['id']=='rig-realism')
    src=audit['summary']['source'];co=audit['summary']['coordinated'];th=audit['summary']['thumb']
    regress=sum(r['penetration_change_mm']>.001 for r in audit['paired']['coordinated'])
    speed=100*(audit['motion']['coordinated']['order1']['rms']/audit['motion']['source']['order1']['rms']-1)
    jerk=100*(audit['motion']['coordinated']['order3']['rms']/audit['motion']['source']['order3']['rms']-1)
    additions=[dict(kind='video',wide=True,src='media/rig_coordinated_contact_motion_20261014.mp4',
        title='New coordinated thumb–middle mini-viz — matched 4× slow motion',
        note='Fresh .7284 anatomy, fixed 65 mm camera; original suite time 282.5000–283.0833 s. LEFT original / RIGHT serialized C2 joint evaluator. <b>Research mini-viz, silent and 4× slow; NOT a Chopin performance roughcut.</b> Wrist/root and working bass finger unchanged. <a href="media/rig_coordinated_contact_result_20261014.md">Research report</a> · <a href="media/rig_coordinated_contact_findings_20261014.json">Pinned findings</a>.'),
      dict(kind='image',wide=True,src='media/rig_coordinated_contact_miniviz_20261014.png',
        title='Actual Blender: coordinate the obstructing middle finger, not wrist roll',
        note='Same source times and size in all columns: original / thumb-only C2 / coordinated thumb+middle C2. Both/mixed full-skin diagonal audit and two-hand context; static poses are not a continuous clearance proof. <b class="bad">Original bass holds still fail. No production or natural-playing promotion.</b>'),
      dict(kind='image',wide=True,src='media/rig_coordinated_contact_measurements_20261014.png',
        title='57-site serialized replay: joint smoothness is not whole-hand naturalness',
        note=f'Geometry-clear source/thumb/coordinated: {src["geometry_clear"]}/{th["geometry_clear"]}/{co["geometry_clear"]} of57. Coordinated crossings {src["total_self_intersections"]}→{co["total_self_intersections"]}; {regress} paired key-penetration regressions. Same-eight-joint numerical RMS speed {speed:+.1f}%, jerk {jerk:+.1f}%. <b class="bad">No-regression gate fails; no new improved Chopin/suite performance cut justified.</b>'),
      dict(kind='note',title='New science + source-owned actuation obstruction',
        note='56/57 original bass commands are below .899; skin-depth≥.9 plus command agreement≤.001 cannot both hold, independent of the hand pose. Do not optimize fingers against an impossible fixed command. <a href="media/rig_coordinated_contact_science_20261014.md">Read Goebl–Palmer2013 primary analysis and scope limits</a> · <a href="media/rig_coordinated_contact_primary_20261014.json">Exact excerpts/provenance</a>. Joint coordination is measured against the task outcome, not jerk alone. Existing labelled diagnostic and oversized archive roughcuts remain below.')]
    additions=[dict(kind='image',wide=True,src='media/rig_skin_driven_contact_miniviz_20261014.png',
        title='New motion finding: same skin, linear key depths17/25 → skin-driven25/25',
        note='25 matched native/quarter-frame samples of original little-finger bass44. Finger geometry identical; only its key command is inferred from actual distal skin at each time. Linear endpoint-depth blending fails8 samples, corrected replay25/25 sampled left-hand contact+geometry clear. <b>Not a force/CCD/naturalness certificate; source joins/RH still fail.</b>'),
      dict(kind='image',wide=True,src='media/rig_original_bass_connected_miniviz_20261014.png',
        title='New original-bass contact gain — actual entry / midpoint / exit poses',
        note='Fixed wrist/root, calibrated .7284 anatomy; original little finger retains bass44. Native poses pass but linear endpoint key-depth replay fails the displayed midpoint. Followup skin-driven replay repairs that command/skin mismatch; actual receipts linked in research. <b>External joins, right-hand clipping, force and naturalness unaccepted.</b> <a href="media/rig_coordinated_contact_result_20261014.md">Research + limitations</a>.'),
      dict(kind='video',wide=True,src='media/rig_chopin_contact_roughcut_20261014.mp4',
        title='Fresh calibrated Chopin contact roughcut — four seconds, diagnostic',
        note='384 newly rendered96Hz .7284 samples displayed24fps with original source audio280–284s. Skin-driven original-bass repair ONLY at native64–70; unaccepted source joins and right hand explicitly labelled. NOT a fully corrected Chopin performance.'),
      dict(kind='video',wide=True,src='media/rig_chopin_contact_review_20261014.mp4',
        title='Chopin review edit — measured bass gain + calibrated diagnostic + saved performance',
        note='New actual contact-gain prologue and fresh4s calibrated diagnostic, then SAVED controller footage. <b>Archive37.3% oversized; new gain is NOT integrated into archived performance.</b> Original archive timing/audio retained; no whole-piece acceptance.'),
      dict(kind='video',wide=True,src='media/rig_suite_contact_review_20261014.mp4',
        title='Whole-suite review edit — original timing, honest archive-size and scope labels',
        note='Six-second measured still + fresh four-second calibrated Chopin diagnostic before SAVED full-suite controller footage. Archive hands37.3% oversized; clipping/wrist-roll issues remain. <b>Review edit, not a new corrected suite.</b>'),
      dict(kind='image',wide=True,src='media/rig_original_bass_static_miniviz_20261014.png',
        title='One static original bass: actual48 crossings →0 and held-note pass',
        note='Static source/repair comparison, unchanged wrist/root. Actual full left skin + finite support + independent key depth, not merely tip-IK. Right-hand crossings persist; this still alone is not motion acceptance.')]+additions
    if any(i.get('title') in {a['title'] for a in additions} for i in sec['items']):raise ValueError('Publication title already exists')
    sec['items']=additions+sec['items'];sec['intro']='Natural piano-hand research: same-skin original-bass replay improves sampled left-hand contact17/25→25/25 with3/3 actual selected Blender holds. Calibrated mini-viz and fresh4s Chopin diagnostic; labelled saved Chopin/suite archive review. Source joins and right hand still fail; no perfect, natural or whole-playing promotion.'
    m['updated']='2026-10-13 — same-skin contact replay, calibrated Chopin local-gain roughcut and labelled suite review'
    m['status'].insert(0,'Original-bass contact gain, calibrated Chopin diagnostic, matched moving mini-viz and new science published. Full-suite review retains labelled saved archive; no whole-playing promotion.')
    temp=manifest.with_name('.manifest.coordinated-stage');temp.write_text(json.dumps(m,indent=2)+'\n');os.replace(temp,manifest)
    subprocess.run([sys.executable,str(ROOT.parent/'mv_tools/band_site.py'),str(web)],check=True)
    html=(web/'index.html').read_text()
    for src,name in files:
        if sha(web/'media'/name)!=sha(src) or 'media/'+name not in html:raise ValueError('Published asset/link mismatch '+name)
    publish(OUT/'SITE_PUBLICATION.json',dict(status='reported',manifest_before_sha256=before,manifest_sha256=sha(manifest),index_sha256=sha(web/'index.html'),assets=[dict(source=str(src.relative_to(ROOT)),published='media/'+name,sha256=sha(src)) for src,name in files],performance_accepted=False,rig_promoted=False,fresh_calibrated_diagnostic_roughcut=True,new_corrected_full_suite=False,mini_motion_is_research_not_performance=True))
    print('COORDINATED_RESEARCH_SCIENCE_AND_MINIVIZ_PUBLISHED; PLAYING_NOT_ACCEPTED')
if __name__=='__main__':main()
