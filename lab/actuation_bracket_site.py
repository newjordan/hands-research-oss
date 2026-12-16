"""Publish only explicit reported research/review assets on existing /band site.
Archives the previous manifest, copies assets without replacing conflicting files,
and rebuilds its existing page; live reachability is measured separately.
"""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
from lab.actuation_bracket_review import FOLDER
WEB=ROOT.parent/'results/band_site/web'


def main():
    suffix='_v2' if '--report-v2' in sys.argv else ''
    media_suffix='_v3' if suffix else ''
    mfile=WEB/'manifest.json';old=mfile.read_bytes()
    digest=sha(mfile);history=WEB/'manifest_history';history.mkdir(exist_ok=True)
    archive=history/('pre_bracket_final_'+digest[:16]+'.json')
    if not archive.exists():archive.write_bytes(old)
    manifest=json.loads(old)
    mapping=[(FOLDER/'MATCHED_PANEL.png','rig_bracket_matched_20261013.png'),
        (FOLDER/'COMPARISON.json','rig_bracket_comparison_20261013.json'),
        (FOLDER/'MEASURED_REVIEW.json','rig_bracket_measurements_20261013.json'),
        (ROOT/('lab/references/actuation_bracket_20261013/RESULT'+suffix+'.md'),'rig_bracket_result_20261013'+suffix+'.md')]
    for label in ('suite','chopin'):
        video=FOLDER/(label+'_roughcut'+media_suffix+'.mp4');receipt=FOLDER/(label+'_roughcut_receipt'+media_suffix+'.json')
        if video.exists() and receipt.exists():
            mapping += [(video,'rig_bracket_'+label+'_roughcut_20261013'+suffix+'.mp4'),
                        (receipt,'rig_bracket_'+label+'_receipt_20261013'+suffix+'.json')]
    copied=[]
    for source,name in mapping:
        destination=WEB/'media'/name
        if destination.exists():
            if sha(destination)!=sha(source):raise FileExistsError('Conflicting published content: '+name)
        else:
            temporary=destination.with_suffix(destination.suffix+'.stage')
            temporary.write_bytes(source.read_bytes())
            try:os.link(temporary,destination)
            finally:temporary.unlink()
        copied.append(dict(source=source.relative_to(ROOT).as_posix(),published='media/'+name,sha256=sha(source)))
    comparison=json.loads((FOLDER/'COMPARISON.json').read_text())
    c=comparison['treatments']['matched_control']['summary']
    b=comparison['treatments']['inner_bracket']['summary']
    section=next(s for s in manifest['sections'] if s['id']=='rig-realism')
    prefix='media/rig_bracket_'
    # Replace only this iteration's cards; preserve earlier research and reels.
    section['items']=[i for i in section['items'] if not i.get('src','').startswith(prefix)]
    new=[dict(kind='image',src='media/rig_bracket_matched_20261013.png',wide=True,
        title='New paired experiment: inner skin/key-travel margin',
        note=f'Equal optimizer budgets; independent selected RH clear {c["sampled_playing_clear"]}/81 → {b["sampled_playing_clear"]}/81. '
            f'Relative motion no-regression: {comparison["relative_motion_no_regression"]}. '
            'Normal anatomy, unchanged source timing, key commands and .001 travel gate. '
            '<b class="bad">Not accepted whole-piece playing; left-hand folds, connected path and clinical comfort remain unresolved.</b> '
            f'<a href="media/rig_bracket_result_20261013{suffix}.md">Research + science report</a> · '
            '<a href="media/rig_bracket_measurements_20261013.json">Measurements</a> · '
            '<a href="media/rig_bracket_comparison_20261013.json">Gain decision</a>.')]
    for label,title in [('chopin','Chopin closing excerpt'),('suite','Whole Knights Suite')]:
        if (FOLDER/(label+'_roughcut_receipt'+media_suffix+'.json')).exists():
            new.append(dict(kind='video',wide=True,src='media/rig_bracket_'+label+'_roughcut_20261013'+suffix+'.mp4',
                title=title+' — separate idle-gain review, oversized saved performance',
                note='8 s static idle-hand diagnostic prologue then SAVED performance footage, original tempo/audio timing. '
                    'Triggered by the separate idle-hand repair, NOT the rejected bracket experiment. '
                    '<b>Oversized HAND_SCALE=1 archive; neither bracket nor idle repair is integrated into this performance.</b> Not a newly corrected rendition; '
                    'contact/clipping remain unaccepted. '
                    '<a href="media/rig_bracket_'+label+'_receipt_20261013'+suffix+'.json">Decode and provenance receipt</a>.'))
    if not (FOLDER/'suite_roughcut_receipt.json').exists():
        new.append(dict(kind='note',title='New Chopin roughcut held back',
            note='The paired intervention did not meet the joint contact/motion gain criterion. Existing suite roughs remain below; no corrected performance was fabricated.'))
    # Keep newer coordination/size review at the top when correcting old cards.
    if suffix:
        leading=[i for i in section['items'] if i.get('src','').startswith('media/rig_coordination_') or i.get('title','').startswith('New idle-interior gain:')]
        section['items']=leading+new+[i for i in section['items'] if i not in leading]
    else:
        section['items']=new+section['items']
        section['intro']='Paired inner key-travel-margin experiment and actual skin checks; same normal-size anatomy and frozen source duties. New local research only: whole-performance clearance/naturalness remain unaccepted. Earlier studies and suite cuts retained below.'
    manifest['updated']='2026-10-13 — paired finite-skin actuation-margin evidence'
    temp=mfile.with_suffix('.bracket-stage');temp.write_text(json.dumps(manifest,indent=2)+'\n');os.replace(temp,mfile)
    subprocess.run([sys.executable,str(ROOT.parent/'mv_tools/band_site.py'),str(WEB)],check=True)
    publish(FOLDER/('SITE_PUBLICATION'+suffix+'.json'),dict(status='reported',assets=copied,
        website='results/band_site/web',url='https://toymaker.tail2d8af4.ts.net/band/#rig-realism',
        previous_manifest_sha256=digest,manifest_sha256=sha(mfile),html_sha256=sha(WEB/'index.html'),
        external_reachability_verified=False,rig_promoted=False))
    print('EXPLICIT_RESEARCH_MEDIA_AND_SITE_BUILT')


if __name__=='__main__':main()
