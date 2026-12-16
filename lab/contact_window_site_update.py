"""Add the measured rig showcase to the existing tailnet band site, atomically."""
import argparse
import copy
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1];WORKSPACE=ROOT.parent
sys.path.insert(0,str(ROOT))
from lab.contact_feasibility_trial import save,sha


def publish_immutable(source,destination):
    destination.parent.mkdir(parents=True,exist_ok=True)
    if destination.exists():
        if sha(source)!=sha(destination):raise ValueError(f'Immutable site asset differs: {destination.name}')
        return
    fd,name=tempfile.mkstemp(prefix='.'+destination.name+'-',dir=destination.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(source.read_bytes());stream.flush();os.fsync(stream.fileno())
        os.link(name,destination)
    finally:
        os.unlink(name)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--web',type=Path,default=WORKSPACE/'results/band_site/web')
    args=parser.parse_args();root=args.directory.resolve();web=args.web.resolve()
    if web!=WORKSPACE/'results/band_site/web':raise ValueError('Existing band site only')
    manifest_path=web/'manifest.json';old=json.loads(manifest_path.read_text());new=copy.deepcopy(old)
    report=ROOT/'lab/references/contact_window_20261013/RESULT.md'
    pair=json.loads((root/'priority_matched_motion.json').read_text())
    if not pair['matched_priority'] or pair['changed_producer_inputs']!=['blockout/piano.py']:
        raise ValueError('Actual matched priority pair required')
    motion={r['treatment']:dict(totals=r['totals'],motion=r['motion']) for r in pair['treatments']}
    audit_names=['source_holds_left_release_corrected.json','source_holds_right_release_corrected.json',
        'priority_left_release_corrected.json','priority_right_release_corrected.json']
    audits={}
    for name in audit_names:
        r=json.loads((root/name).read_text())
        audits[name]=dict(samples=r['samples'],clear=r['clear'],maximum_penetration_mm=r['maximum_penetration_mm'],
            maximum_self_intersections=r['maximum_self_intersections'],records=[dict(frame=x['frame'],t=x['t'],
                maximum_penetration_mm=x['instrument']['maximum_penetration_mm'],self_intersections=x['self_intersections'],
                obligations=x['obligations'],sampled_action_clear=x['sampled_action_clear']) for x in r['records']])
    public=root/'showcase/public_results.json'
    summary=dict(schema='piano-rig-system-public-results/v1',status='reported',hand_scale=.7284,
        source='Brahms Op.118 No.2, original MIDI 68.25–71.75 s, 84 native 24fps frames',
        matched_priority=True,motion=motion,complete_hand_release_audits=audits,
        source_gates=dict(source=1677,ordinary_retained=768,strict_retained=1677,same_digit_overlap_conflicts=2),
        limits=['Command assignment is not achieved support.','Complete-hand release inversion is kinematic, not forces.',
            'Selected actual mesh samples, not continuous clearance.','No interhand or comfort acceptance.',
            'Frozen challenge retained; tuning now makes it development, not an unseen generalization proof.'],
        performance_accepted=False,rig_promoted=False)
    payload=json.dumps(summary,indent=2)+'\n'
    if public.exists():
        if public.read_text()!=payload:raise ValueError('Public result name already contains different evidence')
    else:public.write_text(payload)
    base='rig_systems_20261013'
    assets={
        f'{base}_rough.mp4':root/'showcase/piano_rig_systems_rough.mp4',
        f'{base}_poster.jpg':root/'showcase/piano_rig_systems_poster.jpg',
        f'{base}_findings.png':root/'priority_and_release_findings_v2.png',
        f'{base}_bree_fig16.png':ROOT/'lab/references/contact_window_20261013/bree_pdf32.png',
        f'{base}_report.md':report,
        f'{base}_results.json':public,
        f'{base}_video_receipt.json':root/'showcase/showcase_receipt.json',
    }
    for name,source in assets.items():publish_immutable(source,web/'media'/name)
    section=next(s for s in new['sections'] if s['id']=='rig-realism')
    inserted=[dict(kind='video',src=f'media/{base}_rough.mp4',wide=True,
        title='NEW: Piano rig systems — normal-size hands, new rough render (25.5 s)',
        note='New Blender rough, 1280×720 at native 24 fps. Fixed body/arm and overhead views; matched before/after held-key priority; explicit static full-skin release witness; photographed handbook reference and measured diagnostics. The 3.5 s Brahms passage is replayed for comparison at original tempo. Synthetic source-MIDI guide audio is not proof of actual key actuation. <b class="bad">Contact, clipping and jerk still fail; no performance promoted.</b> <a href="media/'+base+'_rough.mp4">Direct video</a> · <a href="media/'+base+'_report.md">Full report</a> · <a href="media/'+base+'_results.json">Measured results</a> · <a href="media/'+base+'_video_receipt.json">Video provenance</a>.'),
        dict(kind='image',src=f'media/{base}_findings.png',wide=True,
            title='Matched ownership / complete-hand release / connecting-path measurements',
            note='Both controls compile full-score source holds before cropping; only the event-priority implementation changes. Correct mature-held assignment improves 393/400 → 400/400, but actual E4 depth remains below the 0.9 duty and right wrist maximum jerk worsens 86.7 → 100.8 m/s³. Dot/line plots, not a finished-performance claim.'),
        dict(kind='table',title='New source ownership is usable — actual playing remains unaccepted',rows=[
            ['Same native passage / same full-score ledger','Previous priority','Held-key-first'],
            ['Correct held digit/key assignment','393 / 400','400 / 400'],
            ['Stored >=0.9 depth + correct held assignment','205 / 400','216 / 400'],
            ['Actual E4 skin depth, native frame 43','0.517','0.643 (held limit 0.9: fail)'],
            ['Ended left C#2 full-hand depth at +83.3 ms','0.332','0.643 (release limit 0.1: worse)'],
            ['Right maximum wrist jerk, m/s³','86.675','100.766 (worse)'],
            ['New actual skin checks: left / right selected frames','—','0 / 3 clear for each hand'],
            ['Endpoint-only trial, native / interior clear samples','6 / 6 native','6 / 15 interiors: failed path']]),
        dict(kind='note',title='Source ownership vs. lawful release; frozen repertoire challenge retained',
            note='The strict scheduler retains 1,677/1,677 source gates (ordinary: 768/1,677) and exposes two same-finger overlaps rather than silently shortening them. A still-held event now outranks the next preparatory strike. After release, the historical owner may lawfully move to the next pitch; the complete hand surface must still let the old key rise. Right E4 releases correctly, while left C#2 is still incidentally depressed despite stored depth zero. Original held/release thresholds and actual triangle/skin audits are unchanged. Frozen seeded Brahms challenge 24 is not redrawn. Quarter-time joint-window search remains experimental, not continuous collision proof.'),
        dict(kind='image',src=f'media/{base}_bree_fig16.png',
            title='Real handbook photograph: Brée / Leschetizky Fig.16 (1905)',
            note='Printed p.20 / PDF p.32, Cornell scan. Thumb holds D while index moves C# ↔ D#: reference for simultaneous held contact and independent finger motion. <a href="https://archive.org/details/cu31924021744275">Primary source</a>. The photo does not determine hidden key depth, force, joint limits or clinical comfort.'),
        dict(kind='note',title='Earlier assembled roughs below are unchanged',
            note='The older full-suite and closing Chopin review cuts remain available below. They are not newly corrected performances and may predate normal-size/actual-contact treatments; retain their own original labels. The new 25.5 s systems showcase above is a diagnostic cut, not a new full-piece rendition.')]
    marker=f'media/{base}_rough.mp4'
    if any(i.get('src')==marker for i in section['items']):
        raise ValueError('This immutable update is already in the manifest; inspect its publication receipt instead')
    prior_items=copy.deepcopy(section['items']);section['items']=inserted+section['items']
    section['intro']='New rough systems showcase: native anatomy/arm control, held-key-first source priority, complete-hand release auditing, handbook reference and actual skin diagnostics. Normal-size hands; frozen repertoire failure retained. Ownership improves, but skin contact, connecting-path clearance and wrist jerk remain unaccepted. Earlier full-suite roughs below are unchanged.'
    new['status'][0]='<b>Rig update 2026-10-13:</b> New 25.5 s normal-hand-size systems showcase and measured results. Matched source ownership 393/400 → 400/400; complete-hand release catches a stored-zero key still 64% depressed. Actual skin and jerk still fail. <a href="#rig-realism">Watch the new rough / read the report</a>.'
    new['updated']='2026-10-13 — new piano rig systems rough, held-key priority and complete-skin release measurements'
    if section['items'][len(inserted):]!=prior_items or old['sections'][1:]!=new['sections'][1:]:
        raise ValueError('Unrelated historical site content must remain unchanged')
    backup=root/'showcase/website_before'
    backup.mkdir(exist_ok=False)
    shutil.copyfile(manifest_path,backup/'manifest.json');shutil.copyfile(web/'index.html',backup/'index.html')
    # Build off the served path; readers never receive a half-written HTML page.
    staging=Path(tempfile.mkdtemp(prefix='.rig-site-',dir=web.parent))
    try:
        (staging/'manifest.json').write_text(json.dumps(new,indent=2)+'\n')
        subprocess.run([sys.executable,str(WORKSPACE/'mv_tools/band_site.py'),str(staging)],check=True)
        html=(staging/'index.html').read_text()
        if marker not in html or '393/400' not in html or '64%' not in html:raise ValueError('Generated site missing new actual results')
        os.replace(staging/'manifest.json',manifest_path)
        os.replace(staging/'index.html',web/'index.html')
    finally:
        shutil.rmtree(staging)
    receipt=dict(schema='piano-rig-site-publication/v1',status='reported',published_at=datetime.now(timezone.utc).isoformat(),
        website='https://toymaker.tail2d8af4.ts.net/band/#rig-realism',
        video='https://toymaker.tail2d8af4.ts.net/band/media/'+base+'_rough.mp4',
        site_paths_sha256={str(p.relative_to(WORKSPACE)):sha(p) for p in [manifest_path,web/'index.html']},
        assets=[dict(source=str(source.relative_to(ROOT)),destination=str((web/'media'/name).relative_to(WORKSPACE)),sha256=sha(source)) for name,source in assets.items()],
        earlier_rig_items_retained=len(prior_items),unrelated_sections_unchanged=True,
        staged_html_publication=True,tailnet_access_required=True,performance_accepted=False,rig_promoted=False)
    save(root/'showcase/website_publication.json',receipt)
    print(receipt['website']);print(receipt['video'])


if __name__=='__main__':main()
