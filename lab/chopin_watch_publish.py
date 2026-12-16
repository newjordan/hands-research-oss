"""Publish operator-requested watchable roughs, never a performance promotion.

The latest full-length edit is archived-controller footage. Current level-palm
repair is a separate four-second diagnostic, not silently spliced into it.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT.parent/'results/band_site/web'
ART = ROOT/'artifacts/realism'
OUT = ART/'chopin_watch_publish_20261014_v1'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def immutable_copy(source, dest):
    if dest.exists():
        if sha(source) != sha(dest):
            raise ValueError('Immutable destination differs: '+str(dest))
        return
    stage = dest.with_name(dest.name+'.stage')
    with stage.open('xb') as fp:
        fp.write(source.read_bytes())
        fp.flush()
        os.fsync(fp.fileno())
    try:
        os.link(stage, dest)
    finally:
        stage.unlink()


def main():
    OUT.mkdir(exist_ok=False)
    rough_folder = ART/'coordinated_free_20261014/suite_review_final'
    rough = rough_folder/'CHOPIN_REVIEW.mp4'
    rough_receipt = rough_folder/'RECEIPT.json'
    record = next(r for r in json.loads(rough_receipt.read_text())['records'] if r['kind']=='CHOPIN')
    repair_folder = ART/'palm_inward_repair_20261014_v3/review'
    repair = repair_folder/'PALM_ROLL_COMPARISON.mp4'
    repair_receipt = repair_folder/'VIDEO_RECEIPT.json'
    repair_record = json.loads(repair_receipt.read_text())
    if (sha(rough) != record['sha256'] or record['full_decode_errors'] != 0
            or sha(repair) != repair_record['video_sha256'] or repair_record['full_decode_errors'] != 0):
        raise ValueError('Source video differs from decode receipt')
    names = [('rig_chopin_review_20261014_v1.mp4',rough),
             ('rig_chopin_review_20261014_v1_receipt.json',rough_receipt),
             ('rig_palm_level_comparison_20261014_v3.mp4',repair),
             ('rig_palm_level_comparison_20261014_v3_receipt.json',repair_receipt)]
    for name,p in names:
        immutable_copy(p,WEB/'media'/name)
    manifest = WEB/'manifest.json'
    data = json.loads(manifest.read_text())
    history = WEB/'manifest_history'
    history.mkdir(exist_ok=True)
    immutable_copy(manifest,history/('before_chopin_watch_'+sha(manifest)[:16]+'.json'))
    section = dict(id='chopin-watch',title='Watch: Chopin rough cut + latest hand repair',
        intro='Requested viewing copies. The full-length review edit and the latest local correction have different scopes; neither is an accepted performance.',
        items=[dict(kind='video',wide=True,src='media/rig_chopin_review_20261014_v1.mp4',
            title='Chopin — latest full-length review rough cut (3:57, with audio)',
            note='Six-second contact panel, four-second normal-size contact diagnostic, then the retained Chopin performance with its original audio. '
                 '<b class="bad">Main performance is older controller footage with oversized hands and unresolved outward roll/clipping. The latest level-palm repair is NOT integrated into this cut.</b> '
                 'Published for watching, not as a corrected rendition. <a href="media/rig_chopin_review_20261014_v1_receipt.json">Video provenance</a>.'),
               dict(kind='video',wide=True,src='media/rig_palm_level_comparison_20261014_v3.mp4',
            title='Latest hand-motion work — flatter palms, matched before/after (4 seconds, silent)',
            note='Newest rendered comparison of source280–284s: previous8° outward attitude on the left, level-to-small-inward repair on the right. '
                 'Native .7284 hands, same camera and source clock. No outward-roll violations across192 native hand poses. '
                 '<b class="bad">Contact, finger shapes and naturalness remain under repair; this is not a new full-length Chopin performance.</b> '
                 '<a href="media/rig_palm_level_comparison_20261014_v3_receipt.json">Render/decode receipt</a>.')])
    data['sections'] = [section]+[s for s in data['sections'] if s['id']!='chopin-watch']
    data['updated'] = '2026-10-14 — requested Chopin watch page; latest level-palm diagnostic separate from archive rough'
    stage = manifest.with_name('manifest.chopin-watch-stage.json')
    with stage.open('x') as fp:
        json.dump(data,fp,indent=2);fp.write('\n');fp.flush();os.fsync(fp.fileno())
    os.replace(stage,manifest)
    subprocess.run([sys.executable,str(ROOT.parent/'mv_tools/band_site.py'),str(WEB)],check=True)
    receipt = dict(status='reported',site_section='chopin-watch',
        site_url='https://toymaker.tail2d8af4.ts.net/band/#chopin-watch',
        copied_media={name:sha(WEB/'media'/name) for name,_ in names},
        manifest_sha256=sha(manifest),index_sha256=sha(WEB/'index.html'),
        latest_full_length_is_archive=True,level_palm_integrated_into_full_length=False,
        performance_accepted=False)
    (OUT/'RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print('CHOPIN_WATCH_PAGE_PUBLISHED',receipt['site_url'],flush=True)


if __name__=='__main__':
    main()
